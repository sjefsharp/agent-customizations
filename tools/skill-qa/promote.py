import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

VERSION = '1.1.0'
SCHEMA = 'sqa-promote/2'
MAX_MANIFEST_FILES = 200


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


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _checker_module(path: Path):
    spec = importlib.util.spec_from_file_location('sqa_check_lib', str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _manifest_entries(manifest_path: Path) -> Tuple[List[Dict[str, str]], bool]:
    try:
        data = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return [], False
    return data.get('files') or [], bool(data.get('truncated'))


def _policy_ids(policy_path: Path) -> List[str]:
    try:
        import yaml
        data = yaml.safe_load(policy_path.read_text(encoding='utf-8')) or {}
        rules = data.get('rules') or []
        if isinstance(rules, dict):
            return list(rules.keys())
        return [str(r) for r in rules]
    except Exception:
        return []


def _report_complete(report: Any, required: List[str]) -> Tuple[bool, str]:
    if not isinstance(report, dict):
        return False, 'malformed checker result (not an object)'
    if report.get('exit_code') != 0:
        return False, f'checker exit code {report.get("exit_code")}'
    if report.get('manifest_truncated'):
        return False, 'manifest truncated'
    ids = {r.get('rule') for r in report.get('results', []) if isinstance(r, dict)}
    missing = [r for r in required if r not in ids]
    if missing:
        return False, f'mandatory rules missing: {missing[:6]}'
    return True, ''


def _copy_verified(candidate: Path, dest: Path, entries: List[Dict[str, str]]) -> bool:
    for e in entries:
        src = candidate / e['path']
        dst = dest / e['path']
        if src.is_symlink():
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists() or dst.is_symlink():
                dst.unlink()
            os.symlink(os.readlink(src), dst)
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            if _sha(dst) != e['sha256']:
                return False
        else:
            return False
    return True


def _refusal_dir(published: Path, name: str) -> Path:
    return published / f'{name}.refusals'


def _refuse(published: Path, name: str, reason: str, report: Optional[Dict[str, Any]], code: int,
            active: Optional[Dict[str, Any]], extra: Optional[Dict[str, Any]] = None) -> int:
    payload: Dict[str, Any] = {
        'schema_version': SCHEMA,
        'promoter_version': VERSION,
        'status': 'refused',
        'reason': reason,
        'checker_exit_code': code,
        'active': active,
        'refusal_evidence_separate': True,
        'injection': next((k for k in os.environ if k.startswith('SQA_TEST_FAIL_')), None),
        'failure_kind': 'injected_oserror' if any(k.startswith('SQA_TEST_FAIL_') for k in os.environ) else 'runtime_oserror',
        'hard_interruption_simulated': False,
    }
    if report is not None:
        payload['checker_report'] = report
    if extra:
        payload.update(extra)
    directory = _refusal_dir(published, name)
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    target = directory / f'{stamp}-{uuid.uuid4().hex[:8]}.json'
    target.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'refused', 'reason': reason, 'refusal_evidence': str(target)}))
    return 1


def _active_snapshot(published: Path, name: str, verdict: Path, checker: Path, policy: Path) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    active_pkg = published / name
    if not active_pkg.exists():
        return None, None
    try:
        checker_lib = _checker_module(checker)
        entries, sha = checker_lib.content_manifest(active_pkg)
    except Exception:
        return {'package_exists': True, 'manifest_sha256': None, 'error': 'active package manifest unavailable'}, None
    verdict_data = None
    if verdict.exists():
        try:
            verdict_data = json.loads(verdict.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            verdict_data = None
    return {'package_exists': True, 'manifest_sha256': sha, 'file_count': len(entries), 'revision': verdict_data.get('candidate_revision') if verdict_data else None}, verdict_data


def main(argv: Optional[list] = None) -> int:
    ap = argparse.ArgumentParser(description='Controlled promotion with exact-revision validation')
    ap.add_argument('--candidate', required=True)
    ap.add_argument('--expect-revision', required=True)
    ap.add_argument('--published', required=True)
    ap.add_argument('--verdict', required=True)
    ap.add_argument('--archive', default=None)
    ap.add_argument('--checker', default=str(Path(__file__).with_name('check.py')))
    ap.add_argument('--policy', default=str(Path(__file__).with_name('policy.yaml')))
    args = ap.parse_args(argv)

    candidate = Path(args.candidate).resolve()
    published = Path(args.published).resolve()
    verdict = Path(args.verdict).resolve()
    archive = Path(args.archive).resolve() if args.archive else published.parent / (published.name + '.archive')
    checker = Path(args.checker).resolve()
    policy = Path(args.policy).resolve()
    name = candidate.name

    if not candidate.is_dir() or not (candidate / 'SKILL.md').exists():
        return _refuse(published, name, 'candidate is not a skill package', None, 2, None)
    if not checker.exists() or not policy.exists():
        return _refuse(published, name, 'trusted checker or policy missing', None, 2, None)

    published.mkdir(parents=True, exist_ok=True)
    if verdict.exists() and verdict.is_dir():
        return _refuse(published, name, 'verdict destination is a directory', None, 2, None)
    if not verdict.parent.is_dir() or not os.access(verdict.parent, os.W_OK):
        return _refuse(published, name, 'verdict destination unavailable', None, 2, None)
    if not archive.parent.exists() or not os.access(archive.parent, os.W_OK):
        return _refuse(published, name, 'archive destination unavailable', None, 2, None)

    lock_path = published / '.promote.lock'
    lock = open(lock_path, 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
    except OSError:
        lock.close()

    active, old_verdict = _active_snapshot(published, name, verdict, checker, policy)
    if active is None and old_verdict is not None:
        return _refuse(published, name, 'verdict exists without an active package', old_verdict, 2, None)
    if active is not None and old_verdict is not None and old_verdict.get('candidate_manifest_sha256') != active.get('manifest_sha256'):
        return _refuse(published, name, 'active package and verdict disagree', old_verdict, 2, {'active': active})
    if active is not None and old_verdict is None:
        old_verdict = {'status': 'published', 'candidate_revision': None, 'candidate_manifest_sha256': active.get('manifest_sha256'), 'promoter_version': VERSION}

    manifest = Path(tempfile.mkdtemp(prefix='sqa-promote-manifest-')) / 'candidate.manifest.json'
    report, code = _run(checker, candidate, policy, args.expect_revision, manifest)
    if report is None:
        return _refuse(published, name, 'checker produced malformed JSON or could not run', None, code, active)
    if report.get('exit_code') != 0:
        return _refuse(published, name, 'candidate failed validation', report, code, active)
    complete, why = _report_complete(report, _policy_ids(policy))
    if not complete:
        return _refuse(published, name, f'incomplete checker result: {why}', report, code, active)
    if report.get('manifest_truncated'):
        return _refuse(published, name, 'manifest truncated; complete file set not verified', report, code, active)
    entries, truncated = _manifest_entries(manifest)
    if truncated:
        return _refuse(published, name, 'manifest truncated; complete file set not verified', report, code, active)
    if not entries:
        return _refuse(published, name, 'candidate manifest is empty', report, code, active)

    staging = Path(tempfile.mkdtemp(prefix=f'.sqa-staging-{name}-', dir=published.parent))
    staging_pkg = staging / name
    staging_verdict = staging / f'{name}.verdict.json'
    try:
        if not _copy_verified(candidate, staging_pkg, entries):
            return _refuse(published, name, 'staging copy did not match verified entries', report, code, active)
        staged_manifest = staging / 'staged.manifest.json'
        staged_report, staged_code = _run(checker, staging_pkg, policy, None, staged_manifest)
        if staged_report is None or staged_report.get('exit_code') != 0:
            return _refuse(published, name, 'staged copy did not revalidate', staged_report, staged_code, active)
        staged_entries, staged_truncated = _manifest_entries(staged_manifest)
        if staged_truncated:
            return _refuse(published, name, 'staged manifest truncated', staged_report, staged_code, active)
        if staged_report.get('manifest_sha256') != report.get('manifest_sha256') or staged_entries != entries:
            return _refuse(published, name, 'staged manifest differs from validated manifest', staged_report, code, active)
        if os.environ.get('SQA_TEST_FAIL_AFTER_STAGE'):
            raise OSError('simulated interruption after staging')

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
            'file_count': len(entries),
        }
        staging_verdict.write_text(json.dumps(verdict_payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')

        moved_old = False
        activated_new = False
        if active is not None and (published / name).exists():
            backup = archive / name / (old_verdict.get('candidate_revision') or 'unversioned')
            backup.parent.mkdir(parents=True, exist_ok=True)
            if backup.exists():
                shutil.rmtree(backup)
            shutil.move(str(published / name), str(backup))
            moved_old = True
        shutil.move(str(staging_pkg), published / name)
        activated_new = True
        if os.environ.get('SQA_TEST_FAIL_AFTER_PACKAGE_MOVE'):
            raise OSError('simulated interruption after package activation')
        shutil.move(str(staging_verdict), verdict)
        shutil.rmtree(staging, ignore_errors=True)
        print(json.dumps({'status': 'published', 'revision': args.expect_revision,
                         'manifest_sha256': report.get('manifest_sha256'), 'file_count': len(entries)}))
        return 0
    except OSError as exc:
        if active is None:
            shutil.rmtree(published / name, ignore_errors=True)
            if verdict.exists():
                verdict.unlink(missing_ok=True)
        else:
            if moved_old:
                backup = archive / name / (old_verdict.get('candidate_revision') or 'unversioned')
                if backup.exists():
                    shutil.rmtree(published / name, ignore_errors=True)
                    shutil.move(str(backup), str(published / name))
            if verdict.exists() and old_verdict is not None and old_verdict.get('status') == 'published':
                try:
                    verdict.write_text(json.dumps(old_verdict, indent=2, sort_keys=True) + '\n', encoding='utf-8')
                except OSError:
                    pass
        shutil.rmtree(staging, ignore_errors=True)
        return _refuse(published, name, f'publication interrupted: {exc}', None, 2, active)
    finally:
        lock.close()


if __name__ == '__main__':
    raise SystemExit(main())