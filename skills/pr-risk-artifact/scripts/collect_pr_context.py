import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DOMAIN_RULES = [
    (("payment", "billing", "checkout", "webhook"), "payments"),
    (("auth", "login", "session", "permission"), "auth"),
    (("migration", "schema", "sql", "model"), "data_model"),
    (("api", "routes", "handlers", "graphql"), "public_api"),
    (("terraform", "k8s", "deployment", "infra", "helm"), "infra"),
    (("package", "requirements", "lock", "dependencies"), "dependencies"),
    (("components", "pages", "styles", "ui"), "ui"),
    (("config", "settings", "env"), "config"),
]

FLAG_RULES = [
    ("data_migration", (("migration", "schema", "sql"),)),
    ("public_api_change", (("api", "routes", "handlers", "graphql"),)),
    ("security_sensitive", (("auth", "security", "crypto", "session", "permission"),)),
    ("infrastructure_change", (("terraform", "k8s", "deployment", "helm", "infra"),)),
]


def run_git(git_dir, *args):
    return subprocess.run(["git", "-C", str(git_dir), *args], capture_output=True, text=True)


def git_output(git_dir, *args):
    result = run_git(git_dir, *args)
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_diff(git_dir, base, head):
    result = run_git(git_dir, "diff", "--numstat", f"{base}...{head}")
    if result.returncode != 0:
        return None
    files_changed = 0
    additions = 0
    deletions = 0
    binary_files = 0
    changed_files = []
    for line in result.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        added, deleted, path = parts[0], parts[1], "\t".join(parts[2:])
        changed_files.append(path)
        files_changed += 1
        if added == "-" or deleted == "-":
            binary_files += 1
        else:
            additions += int(added)
            deletions += int(deleted)
    rename_result = run_git(git_dir, "diff", "--name-status", f"{base}...{head}")
    renames = 0
    if rename_result.returncode == 0:
        for line in rename_result.stdout.splitlines():
            if line.startswith("R"):
                renames += 1
    return {
        "files_changed": files_changed,
        "additions": additions,
        "deletions": deletions,
        "renames": renames,
        "binary_files": binary_files,
        "changed_files": sorted(set(changed_files)),
    }


def resolve_base(git_dir, preferred):
    if git_output(git_dir, "rev-parse", "--verify", preferred):
        return preferred, None
    for candidate in ("origin/main", "main", "HEAD~1"):
        if git_output(git_dir, "rev-parse", "--verify", candidate):
            return candidate, f"base {preferred} not found; used {candidate}"
    return None, "no base ref found"


def infer_domains(paths):
    domains = set()
    for path in paths:
        lowered = path.lower()
        for needles, domain in DOMAIN_RULES:
            if any(needle in lowered for needle in needles):
                domains.add(domain)
                break
    return sorted(domains)


def infer_flags(paths):
    flags = {name: False for name, _ in FLAG_RULES}
    for path in paths:
        lowered = path.lower()
        for name, needle_groups in FLAG_RULES:
            if any(any(needle in lowered for needle in group) for group in needle_groups):
                flags[name] = True
    return flags


def gh_json(*args):
    result = subprocess.run(["gh", *args], capture_output=True, text=True)
    if result.returncode != 0:
        return None, result.stderr.strip() or result.stdout.strip()
    try:
        return json.loads(result.stdout), ""
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON from gh: {exc}"


def enrich_with_gh(repo, pr, git_dir, base, head):
    pull_request = {
        "number": pr,
        "url": None,
        "title": None,
        "base": None,
        "head": None,
        "head_sha": None,
        "base_sha": None,
    }
    ci = {"conclusion": None, "total": 0, "passed": 0, "failed": 0}
    warnings = []
    if not repo or pr is None:
        return pull_request, ci, ["gh enrichment skipped: --repo and --pr are required"]
    view, error = gh_json("pr", "view", str(pr), "--repo", repo, "--json",
                          "number,url,title,baseRefName,headRefName,headRefOid,baseRefOid")
    if view is None:
        warnings.append(f"gh pr view failed: {error}")
    else:
        pull_request.update({
            "number": view.get("number"),
            "url": view.get("url"),
            "title": view.get("title"),
            "base": view.get("baseRefName"),
            "head": view.get("headRefName"),
            "head_sha": view.get("headRefOid"),
            "base_sha": view.get("baseRefOid"),
        })
    checks, error = gh_json("pr", "checks", str(pr), "--repo", repo, "--json", "name,status,conclusion")
    if checks is None:
        warnings.append(f"gh pr checks failed: {error}")
    else:
        conclusions = [check.get("conclusion") for check in checks if check.get("conclusion")]
        ci["total"] = len(checks)
        ci["passed"] = sum(1 for check in checks if check.get("conclusion") == "success")
        ci["failed"] = sum(1 for check in checks if check.get("conclusion") == "failure")
        if "failure" in conclusions:
            ci["conclusion"] = "failure"
        elif any(conclusion in ("pending", "queued", "in_progress") for conclusion in conclusions):
            ci["conclusion"] = "pending"
        elif checks:
            ci["conclusion"] = "success"
    if pull_request["head_sha"] is None:
        pull_request["head_sha"] = git_output(git_dir, "rev-parse", head) or None
    if pull_request["base_sha"] is None:
        pull_request["base_sha"] = git_output(git_dir, "rev-parse", base) or None
    return pull_request, ci, warnings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo")
    parser.add_argument("--pr", type=int)
    parser.add_argument("--git-dir", default=".")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--out", required=True)
    parser.add_argument("--no-gh", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--coverage-delta", type=float)
    parser.add_argument("--reversibility", choices=["high", "medium", "low"])
    parser.add_argument("--data-migration", action=argparse.BooleanOptionalAction)
    parser.add_argument("--public-api-change", action=argparse.BooleanOptionalAction)
    parser.add_argument("--security-sensitive", action=argparse.BooleanOptionalAction)
    parser.add_argument("--infrastructure-change", action=argparse.BooleanOptionalAction)
    args = parser.parse_args()

    git_dir = Path(args.git_dir)
    if not git_dir.is_dir():
        print(f"error: git dir not found: {git_dir}", file=sys.stderr)
        return 2
    head_sha = git_output(git_dir, "rev-parse", args.head)
    if not head_sha:
        print(f"error: cannot resolve head {args.head}", file=sys.stderr)
        return 2
    base, base_warning = resolve_base(git_dir, args.base)
    if base is None:
        print(f"error: {base_warning}", file=sys.stderr)
        return 2
    diff = parse_diff(git_dir, base, args.head)
    if diff is None:
        print(f"error: cannot diff {base}...{args.head}", file=sys.stderr)
        return 2

    pull_request = {
        "number": args.pr,
        "url": None,
        "title": None,
        "base": base,
        "head": args.head,
        "head_sha": head_sha,
        "base_sha": git_output(git_dir, "rev-parse", base) or None,
    }
    ci = {"conclusion": None, "total": 0, "passed": 0, "failed": 0}
    warnings = []
    if base_warning:
        warnings.append(base_warning)
    if args.no_gh:
        warnings.append("gh enrichment disabled with --no-gh")
    elif args.repo and args.pr:
        pull_request, ci, gh_warnings = enrich_with_gh(args.repo, args.pr, git_dir, base, args.head)
        warnings.extend(gh_warnings)
    else:
        warnings.append("gh enrichment skipped: --repo and --pr are required")

    flags = infer_flags(diff["changed_files"])
    if args.data_migration is not None:
        flags["data_migration"] = args.data_migration
    if args.public_api_change is not None:
        flags["public_api_change"] = args.public_api_change
    if args.security_sensitive is not None:
        flags["security_sensitive"] = args.security_sensitive
    if args.infrastructure_change is not None:
        flags["infrastructure_change"] = args.infrastructure_change

    signals = {
        "ci_conclusion": ci["conclusion"],
        "ci_total": ci["total"],
        "ci_passed": ci["passed"],
        "ci_failed": ci["failed"],
        "test_coverage_delta": args.coverage_delta,
        "affected_domains": infer_domains(diff["changed_files"]),
        "security_sensitive": flags["security_sensitive"],
        "data_migration": flags["data_migration"],
        "public_api_change": flags["public_api_change"],
        "infrastructure_change": flags["infrastructure_change"],
        "reversibility": args.reversibility,
        "unknown_signals": sum(1 for value in (args.coverage_delta, ci["conclusion"], args.reversibility) if value is None),
    }
    if not signals["affected_domains"]:
        warnings.append("no domains inferred from changed paths")
    if signals["test_coverage_delta"] is None:
        warnings.append("test coverage delta not provided; treated as unknown")
    if signals["ci_conclusion"] is None:
        warnings.append("CI conclusion unavailable; treated as unknown")

    context = {
        "schema_version": "pr-context/1",
        "generated_at": now_utc(),
        "generator": "collect_pr_context.py/1",
        "repository": args.repo,
        "pull_request": pull_request,
        "diff": diff,
        "signals": signals,
        "source": {"git": True, "gh": bool(args.repo and args.pr and not args.no_gh)},
        "warnings": warnings,
    }
    if args.strict and not (args.repo and args.pr and not args.no_gh and ci["conclusion"] is not None):
        print("error: strict mode requires successful gh enrichment with a CI conclusion", file=sys.stderr)
        return 2
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(context, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
