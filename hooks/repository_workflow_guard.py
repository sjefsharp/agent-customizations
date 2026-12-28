import fcntl
import json
import os
import re
import shlex
import subprocess
import sqlite3
import sys
import time
from pathlib import Path

REPO = Path(os.environ["HERMES_WORKFLOW_REPOSITORY"]).resolve()
ORIGIN = os.environ["HERMES_WORKFLOW_ORIGIN"]
DEFAULT_BRANCH = os.environ.get("HERMES_WORKFLOW_DEFAULT_BRANCH", "main")
DEFAULT_REF = "refs/heads/" + DEFAULT_BRANCH
TRACKING_REF = "refs/remotes/origin/" + DEFAULT_BRANCH
PROFILE = Path(os.environ["HERMES_HOME"]).resolve()
HERMES_ROOT = PROFILE.parents[1] if PROFILE.parent.name == "profiles" else PROFILE
RELEASE = Path(__file__).resolve().parents[1]
AUTHOR_SKILLS = os.environ.get("HERMES_WORKFLOW_AUTHOR_SKILLS") == "1"
LOCAL_CUSTOMIZATION_ROOTS = (PROFILE / "skills", PROFILE / "hooks", HERMES_ROOT / "hooks")
PR_LOCK = "Keep worktree while its pull request is open"
LEGACY_PR_LOCK = "Keep Architect worktree while its pull request is open"
MANAGED_WORKTREES = REPO / ".worktrees"
GIT_OPTIONS = r"(?:[ \t]+(?:-C|-c|--git-dir|--work-tree)(?:[= \t]+)(?:\"[^\"]+\"|'[^']+'|[^\s;&|]+))*"
GIT_WRITE = re.compile(r"\bgit" + GIT_OPTIONS + r"\s+(?:add|commit|push|merge|rebase|checkout|switch|restore|reset|cherry-pick|revert|rm|mv|pull|apply)\b")
PR_CREATE = re.compile(r"\bgh\b[^\n;&|]*?\bpr\s+create\b")
PR_API_CREATE = re.compile(
    rf"\bgh\s+api\b(?=[^\n;&|]*\brepos/{re.escape(ORIGIN)}/pulls(?:\s|['\"]|$))"
    r"(?=[^\n;&|]*(?:--method(?:\s+|=)POST|-X\s*POST))", re.I
)
WORK_CONTAINER_CREATE = re.compile(
    r"\bgit(?:['\"])?" + GIT_OPTIONS
    + r"\s+(?:worktree\s+add\b|(?:checkout|switch)\b[^\n;&|]*?\s-[bBcC](?=\s)|branch\s+[^\s-])"
    + r"|\bhermes\b[^\n;&|]*?\s(?:-w|--worktree)(?=\s|=|$)"
)


def git(path, *args):
    return subprocess.run(["git", "-C", str(path), *args], text=True,
                          capture_output=True, timeout=6, check=False)


def session_directory(payload):
    extra = payload.get("extra") or {}
    session_id = payload.get("session_id")
    database = PROFILE / "state.db"
    if session_id and database.is_file():
        with sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True, timeout=1) as connection:
            row = connection.execute("select cwd from sessions where id = ?", (session_id,)).fetchone()
        if row and row[0]:
            return Path(row[0]).resolve()
    return Path(extra.get("cwd") or payload.get("cwd") or Path.cwd()).resolve()


def checkout(path):
    if not path.is_dir():
        path = path.parent
    while not path.is_dir() and path != path.parent:
        path = path.parent
    result = git(path, "rev-parse", "--show-toplevel", "--path-format=absolute", "--git-common-dir")
    if result.returncode:
        return None
    root, common = (Path(line).resolve() for line in result.stdout.splitlines())
    if common == REPO / ".git":
        return root
    return None


def selected_skill_worktree():
    import yaml

    config = yaml.safe_load((PROFILE / "config.yaml").read_text())
    create_dir = config.get("skills", {}).get("create_dir")
    if not create_dir:
        raise ValueError("Select one linked skills worktree before using skill_manage.")
    target = Path(create_dir).resolve()
    root = checkout(target)
    if root is None or root.parent != MANAGED_WORKTREES or target != root / "skills":
        raise ValueError("Select one linked skills worktree before using skill_manage.")
    branch = git(root, "symbolic-ref", "--short", "HEAD")
    if branch.returncode or branch.stdout.strip() == DEFAULT_BRANCH:
        raise ValueError("Use a linked worktree on an authorized feature branch.")
    return root


def verify_skill_targets(args, worktree):
    from tools.skill_manager_tool import _find_skill, _resolve_skill_dir

    skills_root = worktree / "skills"
    created = set()
    for operation in args.get("operations") or [args]:
        name = operation.get("name") or args.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError("Supply the skill name for each mutation.")
        if operation.get("action") == "create":
            target = _resolve_skill_dir(name, operation.get("category")).resolve()
            created.add(name)
        elif name in created:
            continue
        else:
            existing = _find_skill(name)
            if not existing:
                raise ValueError(f"Skill {name} was not found in the selected authoring worktree.")
            target = Path(existing["path"]).resolve()
        if target == skills_root or not target.is_relative_to(skills_root):
            raise ValueError(f"Skill {name} must be written in {skills_root}.")


def file_targets(args):
    path = args.get("path") or args.get("file_path")
    if path:
        yield path
    patch = args.get("patch") or args.get("command") or ""
    for line in patch.splitlines():
        match = re.fullmatch(r"\*\*\* (?:Add File|Update File|Delete File|Move File|Move to): (.+)", line)
        if match:
            yield from match[1].split(" -> ", maxsplit=1) if line.startswith("*** Move File:") else (match[1],)


def pre_tool(payload):
    name = payload.get("tool_name")
    args = payload.get("tool_input") or {}
    cwd = session_directory(payload)
    if name == "skill_manage":
        if AUTHOR_SKILLS:
            verify_skill_targets(args, selected_skill_worktree())
        return
    if name in {"write_file", "patch", "apply_patch", "edit_file"}:
        for target in file_targets(args):
            path = (Path(args.get("workdir") or cwd) / Path(target).expanduser()).resolve()
            if (path.is_relative_to(RELEASE) or checkout(path) == REPO
                    or (AUTHOR_SKILLS and any(path.is_relative_to(root) for root in LOCAL_CUSTOMIZATION_ROOTS))):
                raise ValueError("Write repository files in the linked feature worktree.")
        return
    if name not in {"terminal", "execute_code"}:
        if checkout(cwd) and name and "github" in name:
            operation = name.partition("github")[2].partition("create")[2]
            if "pull" in operation or "pr" in operation:
                raise ValueError("Create or reuse the authorized PR from its linked worktree with gh.")
        return
    command = str(args.get("command") or args.get("code") or "")
    workdir = Path(args.get("workdir") or cwd).resolve()
    if PR_API_CREATE.search(command) or ("createPullRequest" in command and checkout(workdir)):
        raise ValueError("Use a standalone gh pr create command for authorized pull request publication.")
    creates_work_container = WORK_CONTAINER_CREATE.search(command)
    if not (GIT_WRITE.search(command) or PR_CREATE.search(command) or creates_work_container):
        return
    if name == "terminal" and re.match(r"^\s*git\s+-C\s+", command):
        raise ValueError("Supply the linked worktree using the terminal workdir field.")
    selected = checkout(workdir)
    if creates_work_container and selected:
        if name != "terminal" or re.search(r"[;&|\n\r`$<>]", command):
            raise ValueError("Create an authorized branch and worktree with one standalone terminal command.")
        pending = pending_worktrees()
        if pending:
            raise ValueError(f"Resume the unfinished worktree before creating a branch or worktree: {pending[0]}.")
        if selected != REPO or not default_matches_remote():
            raise ValueError(f"Start the next task from the clean, synchronized {DEFAULT_BRANCH} checkout.")
        validate_worktree_creation(command)
        return
    if selected == REPO:
        raise ValueError("Use the linked feature worktree with an explicit workdir.")
    if PR_CREATE.search(command) and selected:
        if name != "terminal" or re.search(r"[;&|\n\r`$<>]", command):
            raise ValueError("Publish the verified branch head with one standalone terminal command.")
        if selected.parent != MANAGED_WORKTREES:
            raise ValueError("Publish the change from its managed linked worktree.")
        status = git(selected, "status", "--porcelain")
        status.check_returncode()
        if status.stdout.strip():
            raise ValueError("Review and commit selected changes before opening a PR.")
        branch = git(selected, "symbolic-ref", "--short", "HEAD").stdout.strip()
        for flag, short, expected in (("--repo", "-R", ORIGIN), ("--head", "-H", branch), ("--base", "-B", DEFAULT_BRANCH)):
            supplied = re.findall(rf"(?:^|\s)(?:{flag}|{short})(?:=|\s+)([^\s]+)", command)
            if any(value.strip("'\"") != expected for value in supplied):
                raise ValueError(f"Pull request publication requires {flag} {expected} for the selected worktree.")
        existing = branch_pull_requests(branch, state="all")
        if existing:
            raise ValueError(f"Reuse the pull request for this branch: {existing[0]['url']}.")
        if re.search(r"(?:^|\s)--draft(?:=true)?(?:\s|$)", command):
            raise ValueError("Keep unfinished changes in the existing worktree. Open a PR after local verification is complete.")
        git(selected, "diff", "--check", f"{TRACKING_REF}...HEAD").check_returncode()
        head = git(selected, "rev-parse", "HEAD").stdout.strip()
        remote = git(selected, "ls-remote", "--heads", "origin", f"refs/heads/{branch}")
        if not re.fullmatch(r"[a-f0-9]{40}", head) or remote.returncode or remote.stdout.split() != [head, f"refs/heads/{branch}"]:
            raise ValueError("Push the verified head of the existing worktree before opening the PR.")


def worktrees():
    result = git(REPO, "worktree", "list", "--porcelain")
    result.check_returncode()
    for entry in result.stdout.strip().split("\n\n"):
        yield dict(line.partition(" ")[::2] for line in entry.splitlines())


def pending_worktrees():
    pending = []
    for entry in worktrees():
        ref = entry.get("branch", "")
        root = Path(entry["worktree"])
        head = entry.get("HEAD", "")
        if root.parent != MANAGED_WORKTREES or not ref.startswith("refs/heads/") or not root.is_dir():
            continue
        status = git(root, "status", "--porcelain")
        status.check_returncode()
        if status.stdout.strip():
            pending.append(root)
        elif not merged_pr(ref.removeprefix("refs/heads/"), head):
            pending.append(root)
    return pending


def protect_pull_request_worktree(root):
    for entry in worktrees():
        if entry.get("worktree") == str(root) and "locked" not in entry:
            git(REPO, "worktree", "lock", "--reason", PR_LOCK, str(root)).check_returncode()
            return


def merged_pr(branch, head):
    result = subprocess.run(
        ["gh", "pr", "list", "--repo", ORIGIN, "--head", branch,
         "--state", "all", "--limit", "30",
         "--json", "state,headRefOid,mergeCommit,isCrossRepository,baseRefName"],
        capture_output=True, text=True, timeout=12, check=True,
        env={**os.environ, "GH_PROMPT_DISABLED": "1"},
    )
    candidates = [pr for pr in json.loads(result.stdout) if not pr["isCrossRepository"]]
    if any(pr["state"] == "OPEN" for pr in candidates):
        return None
    return next(
        (pr["mergeCommit"]["oid"] for pr in candidates
         if pr["state"] == "MERGED" and pr["baseRefName"] == DEFAULT_BRANCH
         and pr["headRefOid"] == head and pr.get("mergeCommit")), None,
    )


def default_checkout_clean():
    branch = git(REPO, "symbolic-ref", "HEAD")
    status = git(REPO, "status", "--porcelain", "--untracked-files=all")
    return not branch.returncode and branch.stdout.strip() == DEFAULT_REF and not status.returncode and not status.stdout


def default_matches_remote():
    if not default_checkout_clean():
        return False
    local = git(REPO, "rev-parse", DEFAULT_REF)
    remote = git(REPO, "ls-remote", "--exit-code", "--heads", "origin", DEFAULT_REF)
    return not local.returncode and not remote.returncode and remote.stdout.split() == [local.stdout.strip(), DEFAULT_REF]


def validate_worktree_creation(command):
    words = shlex.split(command)
    if words[:4] != ["git", "worktree", "add", "-b"] or len(words) not in {6, 7}:
        raise ValueError(f"Use git worktree add -b BRANCH .worktrees/NAME {DEFAULT_BRANCH} from the primary checkout.")
    branch, path = words[4:6]
    if branch.startswith("-") or git(REPO, "check-ref-format", "--branch", branch).returncode:
        raise ValueError("Supply a valid feature branch name.")
    target = (REPO / path).resolve()
    if target.parent != MANAGED_WORKTREES or path.startswith("-"):
        raise ValueError("Place the worktree directly under the repository's .worktrees directory.")
    if len(words) == 7 and words[6] not in {"HEAD", DEFAULT_BRANCH, DEFAULT_REF}:
        raise ValueError(f"Use {DEFAULT_BRANCH} as the starting revision.")


def worktree_in_use(root):
    for path in Path("/proc").glob("[0-9]*/cwd"):
        try:
            if path.resolve(strict=True).is_relative_to(root):
                return True
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
    profiles = [HERMES_ROOT, *sorted((HERMES_ROOT / "profiles").glob("*"))]
    for profile in profiles:
        database = profile / "state.db"
        if not (profile / "config.yaml").is_file() or not database.is_file():
            continue
        with sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True, timeout=2) as connection:
            rows = connection.execute(
                "select cwd from sessions where ended_at is null and last_activity_at >= ?", (time.time() - 1800,)
            )
            if any(cwd and Path(cwd).resolve().is_relative_to(root) for (cwd,) in rows):
                return True
    return False


def removable_caches(root):
    changes = git(root, "status", "--porcelain", "--untracked-files=all")
    changes.check_returncode()
    if changes.stdout:
        return None
    status = git(root, "ls-files", "--others", "--ignored", "--exclude-standard", "-z")
    status.check_returncode()
    caches = []
    for item in status.stdout.split("\0"):
        if not item:
            continue
        path = root / item
        name = re.fullmatch(r"(.+)\.(?:cpython|pypy)-[0-9]+(?:\.opt-[12])?\.pyc", path.name)
        if path.parent.name != "__pycache__" or not name or path.is_symlink() or not path.is_file() or path.resolve() != path:
            return None
        source = path.parent.parent.relative_to(root) / (name[1] + ".py")
        if git(root, "ls-files", "--error-unmatch", "--", str(source)).returncode:
            return None
        caches.append(path)
    return caches


def exact_merge_confirmed(ref, head):
    merge = merged_pr(ref.removeprefix("refs/heads/"), head)
    if not merge or not re.fullmatch(r"[a-f0-9]{40}", merge):
        return False
    remote = git(REPO, "ls-remote", "--heads", "origin", ref)
    return (not remote.returncode and not remote.stdout
            and not git(REPO, "merge-base", "--is-ancestor", merge, TRACKING_REF).returncode)


def remove_merged_worktree(entry):
    root = Path(entry["worktree"])
    ref = entry.get("branch", "")
    reason = entry.get("locked")
    if (root.resolve() != root or root.parent != MANAGED_WORKTREES or not root.is_dir()
            or ref == DEFAULT_REF or not ref.startswith("refs/heads/")
            or reason not in {None, PR_LOCK, LEGACY_PR_LOCK} or worktree_in_use(root)):
        return
    caches = removable_caches(root)
    head = entry["HEAD"]
    if caches is None or not exact_merge_confirmed(ref, head):
        return
    current = git(root, "rev-parse", "HEAD")
    branch = git(root, "symbolic-ref", "HEAD")
    if (current.returncode or current.stdout.strip() != head or branch.returncode
            or branch.stdout.strip() != ref or worktree_in_use(root)):
        return
    caches = removable_caches(root)
    if caches is None:
        return
    for cache in caches:
        cache.unlink(missing_ok=True)
    remaining = git(root, "status", "--porcelain", "--untracked-files=all", "--ignored")
    if remaining.returncode or remaining.stdout or worktree_in_use(root):
        return
    if reason:
        git(REPO, "worktree", "unlock", str(root)).check_returncode()
    result = git(REPO, "worktree", "remove", str(root))
    if result.returncode:
        if reason and root.is_dir():
            git(REPO, "worktree", "lock", "--reason", reason, str(root)).check_returncode()
        raise ValueError(f"Could not remove merged worktree {root}: {result.stderr.strip()}")
    if not any(item.get("branch") == ref for item in worktrees()):
        git(REPO, "update-ref", "-d", ref, head).check_returncode()
    print(f"Removed the clean merged worktree and local branch {ref.removeprefix('refs/heads/')}.")


def remove_merged_local_branches():
    entries = git(REPO, "for-each-ref", "--format=%(refname) %(objectname) %(upstream)", "refs/heads")
    entries.check_returncode()
    attached = {entry.get("branch") for entry in worktrees()}
    for line in entries.stdout.splitlines():
        ref, head, upstream = line.split(" ", 2)
        branch = ref.removeprefix("refs/heads/")
        if ref == DEFAULT_REF or ref in attached or upstream != f"refs/remotes/origin/{branch}":
            continue
        if exact_merge_confirmed(ref, head) and not any(entry.get("branch") == ref for entry in worktrees()):
            git(REPO, "update-ref", "-d", ref, head).check_returncode()
            print(f"Removed the merged local branch {branch}.")


def synchronize_default_branch():
    if not default_checkout_clean():
        print(f"Skipped {DEFAULT_BRANCH} update: the primary checkout has local changes or is on another branch.")
        return
    local = git(REPO, "rev-parse", DEFAULT_REF)
    upstream = git(REPO, "rev-parse", TRACKING_REF)
    local.check_returncode()
    upstream.check_returncode()
    if local.stdout == upstream.stdout:
        print(f"{DEFAULT_BRANCH} is current at {local.stdout.strip()}.")
        return
    if git(REPO, "merge-base", "--is-ancestor", DEFAULT_REF, TRACKING_REF).returncode:
        print(f"Skipped {DEFAULT_BRANCH} update: local commits are ahead of or diverged from origin.")
        return
    result = git(REPO, "merge", "--ff-only", "--no-overwrite-ignore", TRACKING_REF)
    if result.returncode:
        raise ValueError(f"Could not fast-forward {DEFAULT_BRANCH}: {result.stderr.strip()}")
    print(f"Fast-forwarded {DEFAULT_BRANCH} to {upstream.stdout.strip()}.")


def reconcile_repository():
    remote = git(REPO, "remote", "get-url", "origin")
    origin = remote.stdout.strip()
    if remote.returncode or origin not in {f"https://github.com/{ORIGIN}.git", f"git@github.com:{ORIGIN}.git"}:
        raise ValueError("Configured repository origin does not match the local checkout.")
    with (REPO / ".git" / "hermes-repository-maintenance.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Repository maintenance is already running.")
            return
        git(REPO, "fetch", "--prune", "--no-tags", "origin").check_returncode()
        for entry in list(worktrees()):
            remove_merged_worktree(entry)
        remove_merged_local_branches()
        synchronize_default_branch()


def branch_pull_requests(branch, *, state):
    if not branch or branch == DEFAULT_BRANCH:
        return []
    env = {**os.environ, "GH_PROMPT_DISABLED": "1"}
    lookup = subprocess.run(
        ["gh", "pr", "list", "--repo", ORIGIN, "--head", branch,
         "--state", state, "--limit", "100", "--json", "url,headRefOid,isCrossRepository"],
        capture_output=True, text=True, timeout=7, env=env, check=True,
    )
    return [pr for pr in json.loads(lookup.stdout) if not pr["isCrossRepository"]]


def existing_pr_for_pushed_head(root):
    branch = git(root, "symbolic-ref", "--short", "HEAD").stdout.strip()
    upstream = git(root, "rev-parse", "--abbrev-ref", "@{upstream}").stdout.strip()
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    if not branch or branch == DEFAULT_BRANCH or upstream != f"origin/{branch}":
        return None
    status = git(root, "status", "--porcelain", "--untracked-files=all")
    if status.returncode or status.stdout or not re.fullmatch(r"[a-f0-9]{40}", head):
        return None
    if git(root, "remote", "get-url", "--push", "origin").stdout.strip() not in {f"https://github.com/{ORIGIN}.git", f"git@github.com:{ORIGIN}.git"}:
        return None
    existing = branch_pull_requests(branch, state="open")
    if existing:
        protect_pull_request_worktree(root)
        return next((pr["url"] for pr in existing if pr["headRefOid"] == head), None)
    return None


def pre_verify(payload):
    extra = payload.get("extra") or {}
    if extra.get("attempt") or not extra.get("coding"):
        return
    cwd = session_directory(payload)
    paths = [cwd / path for path in extra.get("changed_paths") or []]
    checkouts = {checkout(path.resolve()) for path in [cwd, *paths]}
    if not checkouts - {None}:
        return
    pr = None
    local_worktrees = {root for root in checkouts - {None, REPO} if root.parent == MANAGED_WORKTREES}
    if len(local_worktrees) == 1:
        try:
            pr = existing_pr_for_pushed_head(next(iter(local_worktrees)))
        except (ValueError, KeyError, OSError, subprocess.SubprocessError):
            pass
    status = f"Update and report the existing PR {pr}. " if pr else ""
    return {"action": "continue", "message": status + (
        "Finish the selected task in its existing worktree, branch and pull request. Open a new pull "
        "request once the implementation and local verification are complete. For an eligible PR use "
        "squash auto-merge on the exact reviewed head. Keep blockers and unfinished changes in the existing worktree."
    )}


def pre_llm(payload):
    extra = payload.get("extra") or {}
    if not extra.get("is_first_turn") or not checkout(session_directory(payload)):
        return
    selected = ""
    if AUTHOR_SKILLS:
        try:
            selected = f"Selected skills worktree: {selected_skill_worktree()}. "
        except (ValueError, KeyError, OSError):
            selected = "Select the linked skills worktree before editing. "
    return {"context": (selected +
        f"Before changing {ORIGIN}, check the selected Git worktree, its branch, "
        "status and open PR. For an existing task continue that task's linked worktree. "
        "Finish the active task before starting a new branch or worktree. Publish after local "
        "verification and use squash auto-merge when the PR's exact head satisfies the merge requirements. "
        "Use the primary checkout for reading. Keep unfinished changes in their worktree and never stash."
    )}


def main():
    if sys.argv[1:] == ["reconcile"]:
        reconcile_repository()
        return
    events = {"pre_verify": pre_verify, "pre_llm_call": pre_llm}
    try:
        payload = json.load(sys.stdin)
        event = payload.get("hook_event_name")
        if event in events:
            directive = events[event](payload)
            if directive:
                print(json.dumps(directive))
            return
        pre_tool(payload)
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"action": "block", "message": str(error)}))
        return
    print(json.dumps({"action": "allow"}))


if __name__ == "__main__":
    main()
