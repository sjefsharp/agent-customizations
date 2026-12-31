import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

VALIDATOR = (Path(__file__).resolve().parents[1]
             / "skills/skill-quality-assurance/scripts/validate_skill_md.py")
BLOCKING = {"BLOCKER", "MAJOR"}
DRAFT_RULES = {"S01", "S02", "S03"}


def findings(root, rules=None):
    result = subprocess.run(
        [sys.executable, "-B", str(VALIDATOR), "--skill", str(root), "--format", "json", "--fail-on", "major"],
        text=True, capture_output=True, timeout=30,
    )
    report = json.loads(result.stdout)
    if "error" in report:
        raise ValueError(f"{root.name}: skill quality validator could not complete: {report['error']}")
    if result.returncode not in {0, 1, 2, 3} or "results" not in report:
        raise ValueError(f"{root.name}: skill quality validator could not complete")
    return [
        f"{root.name}/{item['location']}: {item['rule']} {item['evidence'][:200]}"
        for item in report["results"]
        if item["severity"] in BLOCKING and item["status"] in {"fail", "error"}
        and (rules is None or item["rule"] in rules)
    ]


def check_draft(name, content):
    with TemporaryDirectory() as folder:
        root = Path(folder) / name
        root.mkdir()
        (root / "SKILL.md").write_text(content, encoding="utf-8")
        issues = findings(root, DRAFT_RULES)
    if issues:
        raise ValueError("Skill draft failed quality checks:\n" + "\n".join(issues))


def added_skill_paths(repo, base, *, include_untracked=False):
    if not re.fullmatch(r"[a-f0-9]{40}", base):
        raise ValueError("Skill audit requires a full Git base revision.")
    files = subprocess.check_output(
        ["git", "-C", str(repo), "diff", "--no-renames", "--diff-filter=A", "--name-only", "-z",
         "--end-of-options", base, "--", "skills"],
        text=True, timeout=10,
    )
    if include_untracked:
        files += subprocess.check_output(
            ["git", "-C", str(repo), "ls-files", "--others", "--exclude-standard", "-z", "--", "skills"],
            text=True, timeout=10,
        )
    return sorted({Path(name).parent for name in files.split("\0") if Path(name).name == "SKILL.md"})


def check_packages(repo, paths):
    for path in paths:
        root = repo / path
        if root.resolve() != root or not root.is_relative_to(repo / "skills") or (root / "SKILL.md").is_symlink():
            yield f"{path}: skill package must resolve inside the worktree skills directory"
            continue
        yield from findings(root)


def main():
    parser = argparse.ArgumentParser(description="Check newly added skill packages in the current Git checkout.")
    parser.add_argument("--base", required=True)
    args = parser.parse_args()
    repo = Path.cwd().resolve()
    issues = list(check_packages(repo, added_skill_paths(repo, args.base)))
    if issues:
        print("\n".join(issues), file=sys.stderr)
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
