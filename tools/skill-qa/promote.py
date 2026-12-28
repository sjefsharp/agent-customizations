import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

VERSION = '1.0.0'
SCHEMA = 'sqa-promote/1'


def _run(checker: Path, skill: Path, policy: Path, rev: Optional[str], manifest: Path) -> Tuple[Optional[Dict[str, Any]], int]:
    cmd = [sys.executable, str(checker), '--skill', str(skill), '--policy', str(policy), '--format', 'json', '--manifest', str(manifest)]
    if rev:
        cmd += ['--expect-revision', rev]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return None, 124
    try:
        return json.loads(p.stdout), p.returncode
    except ValueError:
        return None, p.returncode


def _refuse(verdict: Path, reason: str, report: Optional[Dict[str, Any]], code: int) -> int:
    payload = {
        'schema_version': SCHEMA,
        'promoter_version': VERSION,
        'status': 'refused',
        'reason': reason,
        'checker_exit_code': code,
        'published_unchanged': True,
        'verdict': report,
    }
    verdict.parent.mkdir(parents=True, exist_ok=True)
    verdict.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'refused', 'reason': reason, 'checker_exit_code': code}))
    return 1


def main(argv: Optional[list] = None) -> int:
    ap = argparse.ArgumentParser(description='Controlled promotion with exact-revision validation')
    ap.add_argument('--candidate', required=True)
    ap.add_argument('--expect-revision', required=True)
    ap.add_argument('--published', required=True)
    ap.add_argument('--verdict', required=True)
    ap.add_argument('--checker', default=str(Path(__file__).with_name('check.py')))
    ap.add_argument('--policy', default=str(Path(__file__).with_name('policy.yaml')))
    args = ap.parse_args(argv)

    candidate = Path(args.candidate).resolve()
    published = Path(args.published).resolve()
    verdict = Path(args.verdict).resolve()
    checker = Path(args.checker).resolve()
    policy = Path(args.policy).resolve()

    if not candidate.is_dir() or not (candidate / 'SKILL.md').exists():
        return _refuse(verdict, 'candidate is not a skill package', None, 2)
    if not checker.exists() or not policy.exists():
        return _refuse(verdict, 'trusted checker or policy missing', None, 2)

    if verdict.exists():
        try:
            old = json.loads(verdict.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            old = {}
        if old.get('status') == 'published' and old.get('candidate_revision') != args.expect_revision:
            return _refuse(verdict, 'stale verdict for a different revision', old, 1)

    with tempfile.TemporaryDirectory() as td:
        manifest = Path(td) / 'candidate.manifest.json'
        report, code = _run(checker, candidate, policy, args.expect_revision, manifest)
        if report is None:
            return _refuse(verdict, 'checker produced malformed JSON or could not run', None, code)
        if report.get('exit_code') != 0:
            return _refuse(verdict, 'candidate failed validation', report, code)

        staging_root = Path(td) / 'published'
        staging_skill = staging_root / candidate.name
        shutil.copytree(candidate, staging_skill)
        staged_manifest = Path(td) / 'staged.manifest.json'
        staged_report, staged_code = _run(checker, staging_skill, policy, None, staged_manifest)
        if staged_report is None or staged_report.get('exit_code') != 0:
            return _refuse(verdict, 'staged copy did not revalidate', staged_report, staged_code)
        if staged_report.get('manifest_sha256') != report.get('manifest_sha256'):
            return _refuse(verdict, 'staged manifest differs from validated manifest', staged_report, code)

        target = published / candidate.name
        backup = published / (candidate.name + '.prev')
        if backup.exists():
            shutil.rmtree(backup)
        moved_old = False
        try:
            if target.exists():
                shutil.move(str(target), str(backup))
                moved_old = True
            shutil.move(str(staging_skill), str(target))
        except OSError as exc:
            if moved_old and backup.exists():
                shutil.move(str(backup), str(target))
            return _refuse(verdict, f'publication swap failed: {exc}', None, 2)

        verdict_payload = {
            'schema_version': SCHEMA,
            'promoter_version': VERSION,
            'status': 'published',
            'candidate_revision': args.expect_revision,
            'candidate_manifest_sha256': report.get('manifest_sha256'),
            'published_manifest_sha256': staged_report.get('manifest_sha256'),
            'checker_version': report.get('checker_version'),
            'policy_version': report.get('policy_version'),
            'schema_version': report.get('schema_version'),
            'summary': report.get('summary'),
            'published_at': None,
        }
        verdict.write_text(json.dumps(verdict_payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        print(json.dumps({'status': 'published', 'revision': args.expect_revision,
                         'manifest_sha256': report.get('manifest_sha256')}))
        return 0


if __name__ == '__main__':
    raise SystemExit(main())