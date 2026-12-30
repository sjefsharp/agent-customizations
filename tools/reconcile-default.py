import argparse
import fcntl
import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

EXPECTED_ORIGINS = {
    "https://github.com/sjefsharp/agent-customizations.git",
    "git@github.com:sjefsharp/agent-customizations.git",
}


class BlockedUpdate(Exception):
    pass


def git(repository, *arguments, check=True):
    return subprocess.run(
        ["git", "-C", str(repository), *arguments],
        capture_output=True, text=True, timeout=30, check=check,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )


def remote_default(repository, allowed_origins):
    urls = git(repository, "remote", "get-url", "--all", "origin").stdout.splitlines()
    if len(urls) != 1 or urls[0] not in allowed_origins:
        raise BlockedUpdate("Origin does not identify the expected repository.")
    advertised = git(repository, "ls-remote", "--symref", "--exit-code", "origin", "HEAD").stdout
    reference = re.search(r"^ref: (refs/heads/\S+)\tHEAD$", advertised, re.MULTILINE)
    revision = re.search(r"^([a-f0-9]{40})\tHEAD$", advertised, re.MULTILINE)
    if not reference or not revision:
        raise BlockedUpdate("Could not identify the default branch and its commit.")
    return reference[1], revision[1]


def verify_checkout(repository, reference, revision):
    branch = git(repository, "symbolic-ref", "--quiet", "HEAD", check=False)
    if branch.returncode or branch.stdout.strip() != reference:
        raise BlockedUpdate("The primary checkout is not on the remote default branch.")
    if git(repository, "status", "--porcelain", "--untracked-files=all").stdout:
        raise BlockedUpdate("The primary checkout contains local changes.")
    if git(repository, "rev-parse", "--verify", "HEAD").stdout.strip() != revision:
        raise BlockedUpdate("The primary checkout changed during reconciliation.")


def write_event(path, event):
    encoded = json.dumps(event, sort_keys=True) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == encoded:
        return
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def reconcile(repository, event_path, allowed_origins=EXPECTED_ORIGINS):
    git_dir = repository / ".git"
    if not git_dir.is_dir() or git_dir.is_symlink():
        raise BlockedUpdate("Select the primary Git checkout.")
    with (git_dir / "hermes-shared-checkout.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return

        event = {"status": "blocked", "previous": None, "target": None, "branch": None}
        try:
            event["previous"] = git(repository, "rev-parse", "--verify", "HEAD").stdout.strip()
            reference, event["target"] = remote_default(repository, allowed_origins)
            event["branch"] = reference.removeprefix("refs/heads/")
            target = event["target"]
            verify_checkout(repository, reference, event["previous"])
            tracking_ref = f"refs/remotes/origin/{event['branch']}"
            tracked = git(repository, "rev-parse", "--verify", tracking_ref, check=False)
            if tracked.stdout.strip() != target:
                git(repository, "fetch", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head",
                    "origin", f"{target}:{tracking_ref}")
            previous_event = json.loads(event_path.read_text(encoding="utf-8")) if event_path.exists() else {}
            if event["previous"] == target:
                if previous_event.get("status") == "updating" and previous_event.get("target") == target:
                    write_event(event_path, {**previous_event, "status": "updated"})
                elif previous_event.get("status") != "updated" or previous_event.get("target") != target:
                    write_event(event_path, {**event, "status": "current"})
                return
            if git(repository, "merge-base", "--is-ancestor", event["previous"], target, check=False).returncode:
                raise BlockedUpdate("Local history is ahead of or has diverged from the default branch.")
            verify_checkout(repository, reference, event["previous"])
            write_event(event_path, {**event, "status": "updating"})
            git(repository, "merge", "--ff-only", "--no-overwrite-ignore", "--no-autostash", target)
            verify_checkout(repository, reference, target)
            write_event(event_path, {**event, "status": "updated"})
        except BlockedUpdate as error:
            write_event(event_path, {**event, "reason": str(error)})
        except subprocess.CalledProcessError as error:
            write_event(event_path, {**event, "reason": f"Git {error.cmd[3]} failed (exit {error.returncode})."})
        except subprocess.TimeoutExpired as error:
            write_event(event_path, {**event, "reason": f"Git {error.cmd[3]} timed out."})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", required=True, type=Path)
    parser.add_argument("--status-file", required=True, type=Path)
    args = parser.parse_args()
    repository = args.repository.resolve()
    event_path = args.status_file.resolve()
    if event_path.is_relative_to(repository):
        parser.error("Select a status file outside the primary checkout.")
    try:
        reconcile(repository, event_path)
    except BlockedUpdate as error:
        write_event(event_path, {"status": "blocked", "reason": str(error), "previous": None,
                                 "target": None, "branch": None})
    if event_path.exists():
        return int(json.loads(event_path.read_text(encoding="utf-8"))["status"] == "blocked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
