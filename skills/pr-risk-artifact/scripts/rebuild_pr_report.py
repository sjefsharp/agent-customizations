import argparse
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"


def run_script(script, args):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, text=True)


def require(result, label):
    if result.returncode != 0:
        print(f"error: {label} failed ({result.returncode})", file=sys.stderr)
        if result.stdout:
            print(result.stdout, file=sys.stderr)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        raise SystemExit(result.returncode or 1)


def now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--body", required=True)
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--context")
    parser.add_argument("--risk")
    parser.add_argument("--criteria")
    parser.add_argument("--diagram")
    parser.add_argument("--pr", type=int)
    parser.add_argument("--repo")
    parser.add_argument("--now")
    parser.add_argument("--workdir", default=".")
    parser.add_argument("--current-head-sha")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--skip-collect", action="store_true")
    parser.add_argument("--skip-risk", action="store_true")
    args = parser.parse_args()

    workdir = Path(args.workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    now = args.now or now_utc()
    with tempfile.TemporaryDirectory(prefix="pr-risk-rebuild-") as tmp:
        tmp_path = Path(tmp)
        context_path = Path(args.context) if args.context else tmp_path / "context.json"
        if not args.skip_collect:
            if args.context:
                pass
            elif args.repo and args.pr:
                result = run_script(
                    "collect_pr_context.py",
                    ["--repo", args.repo, "--pr", str(args.pr), "--git-dir", str(workdir),
                     "--out", str(context_path), "--now", now],
                )
                require(result, "collect_pr_context.py")
            else:
                print("error: provide --context or --repo with --pr", file=sys.stderr)
                return 2
        risk_path = Path(args.risk) if args.risk else tmp_path / "risk.json"
        if not args.skip_risk:
            if not context_path.exists():
                print("error: context file not found", file=sys.stderr)
                return 2
            result = run_script("risk_model.py", ["--context", str(context_path), "--out", str(risk_path), "--now", now])
            require(result, "risk_model.py")
        risk = json.loads(risk_path.read_text(encoding="utf-8"))
        criteria_path = Path(args.criteria) if args.criteria else None
        if criteria_path is None:
            body_path = Path(args.body)
            if not body_path.exists():
                print("error: provide --criteria or an existing PR body", file=sys.stderr)
                return 2
            from pr_body import extract_manifest
            manifest = extract_manifest(body_path.read_text(encoding="utf-8"))
            criteria_path = tmp_path / "criteria.json"
            criteria_path.write_text(json.dumps({"criteria": manifest.get("acceptance_criteria", [])}), encoding="utf-8")
        diagram_path = Path(args.diagram) if args.diagram else tmp_path / "diagram.json"
        if args.diagram:
            pass
        else:
            diagram = risk.get("diagram") or {}
            if not diagram.get("nodes"):
                print("error: provide --diagram or a risk with a diagram", file=sys.stderr)
                return 2
            diagram_path.write_text(json.dumps(diagram), encoding="utf-8")
        head = (risk.get("pr") or {}).get("head_sha")
        current = args.current_head_sha or head
        body_out = Path(args.body)
        artifact_out = Path(args.artifact)
        if args.check_only:
            body_out = tmp_path / "pr-body.md"
            artifact_out = tmp_path / "pr-artifact.html"
        result = run_script("pr_body.py", ["create", "--risk", str(risk_path), "--criteria", str(criteria_path),
                                   "--out", str(body_out), "--now", now,
                                   "--artifact", str(Path(args.artifact))])
        require(result, "pr_body.py create")
        result = run_script("pr_body.py", ["test", str(body_out), "--run-checks", "--workdir", str(workdir), "--now", now])
        require(result, "pr_body.py test")
        from pr_body import extract_manifest
        updated_manifest = extract_manifest(body_out.read_text(encoding="utf-8"))
        criteria_path.write_text(
            json.dumps({"criteria": updated_manifest.get("acceptance_criteria", [])}),
            encoding="utf-8",
        )
        result = run_script("pr_artifact.py", ["create", "--risk", str(risk_path), "--diagram", str(diagram_path),
                                       "--out", str(artifact_out), "--now", now,
                                       "--criteria", str(criteria_path),
                                       "--head-sha", head or "", "--current-head-sha", current or ""])
        require(result, "pr_artifact.py create")
        result = run_script("pr_artifact.py", ["test", str(artifact_out), "--head-sha", current or "", "--require-fresh"])
        require(result, "pr_artifact.py test")
        print(f"rebuild ok: body={args.body} artifact={args.artifact} head={head} current={current}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
