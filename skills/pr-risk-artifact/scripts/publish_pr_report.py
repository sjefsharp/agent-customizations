import argparse
import json
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import pr_artifact


def gh(args, env):
    return subprocess.run(["gh", *args], capture_output=True, text=True, env=env)


def publish_command(pr, url, body, artifact, name, repo):
    artifact_cmd = ["gh", "pr-artifact", "publish", url, "--name", name, str(artifact)]
    body_cmd = ["gh", "pr", "edit", str(pr), "--body-file", str(body)]
    if repo:
        body_cmd.extend(["--repo", repo])
    return artifact_cmd, body_cmd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pr", required=True)
    parser.add_argument("--body", required=True)
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--name", default="pr-risk-artifact")
    parser.add_argument("--repo")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--confirm-publish", action="store_true")
    parser.add_argument("--force-stale", action="store_true")
    args = parser.parse_args()

    env = None
    auth = gh(["auth", "status"], env)
    if auth.returncode != 0:
        print("error: gh is not authenticated; run 'gh auth login' first", file=sys.stderr)
        return 2
    extensions = gh(["extension", "list"], env)
    if "gh-pr-artifact" not in extensions.stdout:
        print("error: gh-pr-artifact extension is not installed; run 'gh extension install github/gh-pr-artifact'", file=sys.stderr)
        return 2
    view_args = ["pr", "view", args.pr, "--json", "number,url,headRefOid"]
    if args.repo:
        view_args.extend(["--repo", args.repo])
    view = gh(view_args, env)
    if view.returncode != 0:
        print("error: unable to read the pull request with gh", file=sys.stderr)
        print(view.stderr, file=sys.stderr)
        return 2
    try:
        data = json.loads(view.stdout)
        number = data["number"]
        url = data["url"]
        current = data["headRefOid"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        print(f"error: unexpected gh output: {exc}", file=sys.stderr)
        return 2
    try:
        manifest = pr_artifact.extract_manifest(Path(args.artifact).read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: unreadable PR artifact manifest: {exc}", file=sys.stderr)
        return 2
    bound = manifest["risk"]["freshness"].get("head_sha")
    if bound != current and not args.force_stale:
        print(
            f"error: artifact is stale (manifest {bound or 'unknown'} != current {current}); "
            "rerun rebuild_pr_report.py before publishing",
            file=sys.stderr,
        )
        return 1
    artifact_cmd, body_cmd = publish_command(args.pr, url, args.body, args.artifact, args.name, args.repo)
    if args.dry_run:
        print(" ".join(artifact_cmd))
        print(" ".join(body_cmd))
        print("dry run: no changes published")
        return 0
    if not args.confirm_publish:
        print("error: refusing to publish without --confirm-publish", file=sys.stderr)
        return 2
    print(f"publishing artifact bound to {bound or 'unknown'} (current {current})")
    artifact_result = subprocess.run(artifact_cmd, capture_output=True, text=True)
    if artifact_result.stdout:
        print(artifact_result.stdout, end="")
    if artifact_result.stderr:
        print(artifact_result.stderr, end="", file=sys.stderr)
    if artifact_result.returncode != 0:
        print("error: artifact publication failed; the PR body was not updated", file=sys.stderr)
        return 1
    body_result = subprocess.run(body_cmd, capture_output=True, text=True)
    if body_result.stdout:
        print(body_result.stdout, end="")
    if body_result.stderr:
        print(body_result.stderr, end="", file=sys.stderr)
    if body_result.returncode != 0:
        print("error: artifact published but the PR body update failed", file=sys.stderr)
        return 1
    print(f"published artifact {args.name} and updated PR {number}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
