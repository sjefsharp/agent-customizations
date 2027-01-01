import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from uuid import uuid4


REPOSITORY = "sjefsharp/agent-customizations"
BASE_REF = "refs/hermes/skill-publication/base"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def run(cwd, *args, check=True):
    return subprocess.run(
        args, cwd=cwd, capture_output=True, text=True, timeout=25, check=check,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GH_PROMPT_DISABLED": "1"},
    )


def repo_git(cwd, *args, check=True):
    return run(cwd, "git", *args, check=check)


def skill_path(value):
    path = Path(value)
    if path.parts[:1] != ("skills",) or len(path.parts) < 2 or any(not SLUG.fullmatch(part) for part in path.parts[1:]):
        raise ValueError(f"Invalid skill package: {value}")
    return path


def created_packages(event):
    if event.get("tool_name") != "skill_manage":
        return []
    extra = event.get("extra") or {}
    result = extra.get("result") or {}
    if isinstance(result, str):
        result = json.loads(result)
    if not result.get("success") or result.get("staged"):
        return []
    args = event.get("tool_input") or {}
    return [skill_path(Path("skills") / (op.get("category") or "") / (op.get("name") or args.get("name") or ""))
            for op in (args.get("operations") or [args]) if op.get("action") == "create"]


def edited_packages(event, intake):
    if event.get("tool_name") not in {"write_file", "patch"}:
        return []
    extra = event.get("extra") or {}
    result = extra.get("result") or {}
    if isinstance(result, str):
        result = json.loads(result)
    if extra.get("status") != "ok" or result.get("error"):
        return []
    changed = result.get("files_modified") or [result.get("resolved_path") or (event.get("tool_input") or {}).get("path")]
    packages = set()
    for value in filter(None, changed):
        path = Path(value)
        if not path.is_absolute() or not path.is_relative_to(intake / "skills"):
            continue
        for parent in path.parents:
            if parent == intake / "skills":
                break
            if (parent / "SKILL.md").is_file():
                packages.add(skill_path(parent.relative_to(intake)))
                break
    return sorted(packages)


def package_files(package):
    if package.resolve() != package or not (package / "SKILL.md").is_file():
        raise ValueError(f"Missing or redirected skill package: {package}")
    files = set()
    for path in package.rglob("*"):
        relative = path.relative_to(package)
        if path.is_symlink() or any(part.startswith(".") for part in relative.parts):
            raise ValueError(f"Cannot publish {path}")
        if path.is_file():
            files.add(relative)
        elif not path.is_dir():
            raise ValueError(f"Cannot publish {path}")
    return files


def verify_origin(repository):
    allowed = {f"https://github.com/{REPOSITORY}.git", f"git@github.com:{REPOSITORY}.git"}
    for options in (("--all",), ("--push", "--all")):
        urls = repo_git(repository, "remote", "get-url", *options, "origin").stdout.splitlines()
        if len(urls) != 1 or urls[0] not in allowed:
            raise ValueError("Origin must point to the GitHub customization repository.")


def get_worktree(repository, package, base):
    name = f"publish-{package.name}"
    branch = f"hermes/{name}"
    worktree = repository / ".worktrees" / name
    if not worktree.exists():
        ref = repo_git(repository, "show-ref", "--verify", "--quiet", f"refs/heads/{branch}", check=False)
        args = [str(worktree), branch] if ref.returncode == 0 else ["-b", branch, str(worktree), base]
        repo_git(repository, "worktree", "add", *args)
    root = repo_git(worktree, "rev-parse", "--show-toplevel").stdout.strip()
    common = repo_git(worktree, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()
    current_branch = repo_git(worktree, "branch", "--show-current").stdout.strip()
    if root != str(worktree) or Path(common) != repository / ".git" or current_branch != branch:
        raise ValueError(f"Unexpected worktree or branch for {package}")
    return worktree, branch


def existing_pr(worktree, branch):
    rows = json.loads(run(worktree, "gh", "pr", "list", "--repo", REPOSITORY, "--head", branch,
                          "--base", "main", "--state", "open", "--json", "url,isDraft").stdout)
    return next(iter(rows), None)


def publish(repository, intake, package):
    source = intake / package
    files = package_files(source)
    verify_origin(repository)
    repo_git(repository, "fetch", "--no-tags", "origin", f"+refs/heads/main:{BASE_REF}")
    base = repo_git(repository, "rev-parse", "--verify", BASE_REF).stdout.strip()
    listing = repo_git(repository, "ls-tree", "-r", "-z", "--name-only", base, "--", str(package)).stdout
    if listing:
        published = {Path(value).relative_to(package) for value in listing.split("\0") if value}
        if published == files and all(
            subprocess.check_output(["git", "show", f"{base}:{package / name}"], cwd=repository, timeout=25)
            == (source / name).read_bytes() for name in files
        ):
            return None
        raise ValueError(f"{package} is already on main. Continue its edits in its own task worktree.")
    worktree, branch = get_worktree(repository, package, base)
    branch_paths = repo_git(worktree, "diff", "--name-only", "--no-renames", "-z", f"{base}...HEAD").stdout
    if any(not Path(value).is_relative_to(package) for value in branch_paths.split("\0") if value):
        raise ValueError(f"{branch} contains commits for a different task.")
    pr = existing_pr(worktree, branch)
    if pr and not pr["isDraft"]:
        raise ValueError(f"{package} already has a PR in review. Its saved changes remain in the intake.")
    changed = repo_git(worktree, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all").stdout
    if any(not Path(row[3:]).is_relative_to(package) for row in changed.split("\0") if row):
        raise ValueError(f"{worktree} contains edits belonging to another task.")
    destination = worktree / package
    if destination.exists() and package_files(destination) - files:
        raise ValueError(f"The update of {package} removes files. Review it in the task worktree.")
    for relative in sorted(files):
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative, target)
    sys.path.insert(0, str(repository / "hooks"))
    from skill_creation_quality import check_packages
    issues = list(check_packages(worktree, [package]))
    if issues:
        raise ValueError("Skill validation failed:\n" + "\n".join(issues))
    repo_git(worktree, "add", "--", str(package))
    run(worktree, sys.executable, "-B", str(repository / "hooks/check_code_comments.py"), "--root", str(worktree))
    changed = repo_git(worktree, "diff", "--cached", "--quiet", check=False)
    if changed.returncode == 1:
        repo_git(worktree, "commit", "-m", f"Add or update {package.name} skill")
    elif changed.returncode:
        changed.check_returncode()
    ref = f"refs/heads/{branch}"
    head = repo_git(worktree, "rev-parse", "HEAD").stdout.strip()
    remote = repo_git(worktree, "ls-remote", "--heads", "origin", ref).stdout.split()
    if not remote or remote[0] != head:
        repo_git(worktree, "push", "origin", f"HEAD:{ref}")
    if pr:
        return pr["url"]
    return run(worktree, "gh", "pr", "create", "--repo", REPOSITORY, "--base", "main", "--head", branch,
               "--draft", "--title", f"Add {package.name} skill", "--body",
               "Hermes created this skill. Its package validation and source-comment check passed locally. This pull request contains the single skill package.").stdout.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", type=Path, default=Path.home() / "Projects/agent-customizations")
    parser.add_argument("--package", action="append", default=[])
    args = parser.parse_args()
    event = {} if args.package else json.load(sys.stdin)
    intake = Path.home() / ".hermes/shared/skill-intake"
    packages = [skill_path(value) for value in args.package] or created_packages(event) or edited_packages(event, intake)
    queue = Path.home() / ".hermes/shared/skill-publication"
    if not packages and (event.get("hook_event_name") != "post_llm_call" or not queue.exists()):
        return 0
    queue.mkdir(mode=0o700, parents=True, exist_ok=True)
    for package in packages:
        receipt = queue / uuid4().hex
        receipt.write_text(str(package), encoding="utf-8")
        receipt.rename(receipt.with_suffix(".pending"))
    failed = False
    with (queue / "publish.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        for receipt in sorted(queue.glob("*.pending")):
            try:
                url = publish(args.repository.resolve(), intake, skill_path(receipt.read_text(encoding="utf-8")))
                if url:
                    print(url)
                receipt.unlink()
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                print(f"Hermes skill publication failed: {getattr(error, 'stderr', '') or error}", file=sys.stderr)
                failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
