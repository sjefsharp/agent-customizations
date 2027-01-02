import argparse
import re
import subprocess
import sys
import tomllib
from pathlib import Path


POLICY = Path(__file__).with_name("branch-policy.toml")
HEAD_PREFIX = "refs/heads/"
OID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def pushed_branches(updates):
    for line in updates:
        fields = line.split()
        if len(fields) != 4 or not OID.fullmatch(fields[1]) or not OID.fullmatch(fields[3]):
            raise ValueError("Invalid Git pre-push update")
        _, local_oid, destination, _ = fields
        if destination.startswith(HEAD_PREFIX) and local_oid.strip("0"):
            yield destination.removeprefix(HEAD_PREFIX)


def check(name):
    if not name or any(character.isspace() for character in name):
        raise ValueError("Branch name must be a non-empty Git ref name without whitespace")
    with POLICY.open("rb") as policy_file:
        policy = tomllib.load(policy_file)
    adjacent = Path(sys.executable).with_name("commit-check")
    executable = str(adjacent) if adjacent.is_file() else "commit-check"
    command = [
        executable, "--branch", "--conventional-branch", "true",
        "--require-description-grammar", "true",
        "--allow-branch-types", ",".join(policy["branch"]["types"]),
    ]
    return subprocess.run(command, input=name + "\n", text=True, timeout=15).returncode


def main():
    parser = argparse.ArgumentParser(description="Check branch names or Git pre-push updates")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--branch")
    group.add_argument("--pre-push", action="store_true")
    args = parser.parse_args()
    try:
        names = list(pushed_branches(sys.stdin)) if args.pre_push else [args.branch]
        return max((check(name) for name in dict.fromkeys(names)), default=0)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Branch policy could not run: {error}. Install the pinned quality dependencies.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
