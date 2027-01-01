import argparse
import fcntl
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


REPOSITORY = "sjefsharp/agent-customizations"
BRANCH = "hermes/skill-drafts"
BASE_REF = "refs/hermes/skill-publication/base"
ORIGIN_URLS = {f"https://github.com/{REPOSITORY}.git", f"git@github.com:{REPOSITORY}.git"}


def command(worktree, *args, check=True):
    return subprocess.run(
        args, cwd=worktree, capture_output=True, text=True, timeout=120, check=check,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GH_PROMPT_DISABLED": "1"},
    )


def repo_git(worktree, *args, check=True):
    return command(worktree, "git", *args, check=check)


def paths(result):
    return [Path(value) for value in result.stdout.split("\0") if value]


def changed_skill_paths(worktree):
    status = repo_git(worktree, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
    changed = [Path(row[3:]) for row in status.stdout.split("\0") if row]
    require_skill_paths(changed)
    return changed


def require_skill_paths(changed):
    if any(not path.is_relative_to("skills") or any(part.startswith(".") for part in path.parts)
           for path in changed):
        raise ValueError("The skill worktree contains changes outside publishable skill paths.")


def verify_worktree(repository, worktree):
    if repo_git(worktree, "rev-parse", "--show-toplevel").stdout.strip() != str(worktree):
        raise ValueError("The dedicated skill worktree is missing.")
    if Path(repo_git(worktree, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()) != repository / ".git":
        raise ValueError("The skill worktree does not belong to the customization repository.")
    if repo_git(worktree, "branch", "--show-current").stdout.strip() != BRANCH:
        raise ValueError(f"The skill worktree must be on {BRANCH}.")
    for options in (("--all",), ("--push", "--all")):
        urls = repo_git(worktree, "remote", "get-url", *options, "origin").stdout.splitlines()
        if len(urls) != 1 or urls[0] not in ORIGIN_URLS:
            raise ValueError("Origin must point to the GitHub customization repository.")


def validate_index(repository, worktree):
    changed = paths(repo_git(worktree, "diff", "--cached", "--name-only", "--no-renames", "-z"))
    if not changed:
        return
    require_skill_paths(changed)
    sys.path.insert(0, str(repository / "hooks"))
    from skill_creation_quality import check_packages

    with TemporaryDirectory(prefix="skill-publication-") as temporary:
        snapshot = Path(temporary)
        repo_git(worktree, "checkout-index", "--all", f"--prefix={snapshot}/")
        packages = set()
        for path in changed:
            for parent in path.parents:
                if parent == Path("skills"):
                    raise ValueError(f"{path} is outside a skill package.")
                manifest = snapshot / parent / "SKILL.md"
                if manifest.is_file():
                    packages.add(parent)
                    break
                old_manifest = repo_git(worktree, "cat-file", "-e", f"HEAD:{parent}/SKILL.md", check=False)
                if old_manifest.returncode == 0 and not (snapshot / parent).exists():
                    break
        for package in packages:
            if any(path.is_symlink() for path in (snapshot / package).rglob("*")):
                raise ValueError(f"{package} contains a symbolic link.")
        problems = list(check_packages(snapshot, sorted(packages)))
        if problems:
            raise ValueError("Skill validation failed:\n" + "\n".join(problems))
    command(worktree, sys.executable, "-B", str(repository / "hooks/check_code_comments.py"), "--root", str(worktree))


def commit_skills(repository, worktree):
    if not changed_skill_paths(worktree):
        return
    repo_git(worktree, "add", "-A", "--", "skills")
    tree = repo_git(worktree, "write-tree").stdout.strip()
    validate_index(repository, worktree)
    if repo_git(worktree, "write-tree").stdout.strip() != tree:
        raise ValueError("The Git index changed during validation. Retry publication.")
    if repo_git(worktree, "diff", "--cached", "--quiet", check=False).returncode == 1:
        repo_git(worktree, "commit", "-m", "Save Hermes skill changes")


def publish(worktree):
    repo_git(worktree, "fetch", "--no-tags", "origin", f"+refs/heads/main:{BASE_REF}")
    base = repo_git(worktree, "rev-parse", "--verify", BASE_REF).stdout.strip()
    if not changed_skill_paths(worktree):
        if repo_git(worktree, "merge-base", "--is-ancestor", base, "HEAD", check=False).returncode == 1:
            preview = repo_git(worktree, "merge-tree", "--write-tree", "HEAD", base, check=False)
            if preview.returncode == 0:
                repo_git(worktree, "merge", "--no-edit", "--no-autostash", "--no-overwrite-ignore", base)
            elif preview.returncode == 1:
                print("The draft skill branch has conflicts with main. Its changes remain publishable for review.")
            else:
                preview.check_returncode()
    if not paths(repo_git(worktree, "diff", "--name-only", "-z", f"{base}...HEAD", "--", "skills")):
        return
    ref = f"refs/heads/{BRANCH}"
    head = repo_git(worktree, "rev-parse", "HEAD").stdout.strip()
    remote = repo_git(worktree, "ls-remote", "--heads", "origin", ref).stdout.split()
    if not remote or remote[0] != head:
        repo_git(worktree, "push", "origin", f"HEAD:{ref}")
    pull_requests = json.loads(command(
        worktree, "gh", "pr", "list", "--repo", REPOSITORY, "--head", BRANCH, "--base", "main",
        "--state", "all", "--limit", "20", "--json", "state,headRefOid,url",
    ).stdout)
    for item in pull_requests:
        if item["state"] == "OPEN":
            if not remote or remote[0] != head:
                print(f"Published {head} to {item['url']}")
            return
    if any(item["state"] == "CLOSED" and item["headRefOid"] == head for item in pull_requests):
        return
    result = command(
        worktree, "gh", "pr", "create", "--repo", REPOSITORY, "--base", "main", "--head", BRANCH,
        "--draft", "--title", "Review automatically saved Hermes skills", "--body",
        "Hermes saved these skill changes in the shared skill worktree. The scheduled publication job validated the packages and source policy before pushing this branch. Review the changes and CI results before merging.",
    )
    print(result.stdout.strip())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", type=Path, default=Path.home() / "Projects/agent-customizations")
    args = parser.parse_args()
    repository = args.repository.resolve()
    worktree = repository / ".worktrees/skill-drafts"
    try:
        verify_worktree(repository, worktree)
        with (repository / ".git/hermes-skill-publication.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return 0
            commit_skills(repository, worktree)
            publish(worktree)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        detail = getattr(error, "stderr", "") or str(error)
        print(f"Hermes skill publication failed: {detail.strip()}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
