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

VERSION = '1.2.0'
SCHEMA = 'sqa-promote/3'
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


def _resolve_active(published: Path, name: str) -> Optional[Tuple[Path, Path, Path]]:
    link = published / name
    if not link.is_symlink():
        return None
    content = Path(os.path.realpath(link))
    release = content.parent
    verdict = release / f'{name}.verdict.json'
    if not content.is_dir() or not verdict.is_file():
        return None
    return content, release, verdict


def _active_snapshot(published: Path, name: str, checker: Path, policy: Path) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], Optional[Tuple[Path, Path, Path]]]:
    resolved = _resolve_active(published, name)
    if resolved is None:
        return None, None, None
    content, release, verdict = resolved
    try:
        checker_lib = _checker_module(checker)
        entries, sha = checker_lib.content_manifest(content)
    except Exception:
        return {'package_exists': True, 'manifest_sha256': None, 'error': 'active package manifest unavailable'}, None, resolved
    try:
        verdict_data = json.loads(verdict.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        verdict_data = None
    return {'package_exists': True, 'manifest_sha256': sha, 'file_count': len(entries),
            'revision': verdict_data.get('candidate_revision') if verdict_data else None}, verdict_data, resolved


def main(argv: Optional[list] = None) -> int:
    ap = argparse.ArgumentParser(description='Controlled promotion with exact-revision validation')
    ap.add_argument('--candidate', required=True)
    ap.add_argument('--expect-revision', required=True)
    ap.add_argument('--published', required=True)
    ap.add_argument('--verdict', required=True, help='release verdict path outside the discovery root')
    ap.add_argument('--releases', default=None, help='release root outside the discovery root (default: sibling <published>.releases)')
    ap.add_argument('--archive', default=None)
    ap.add_argument('--checker', default=str(Path(__file__).with_name('check.py')))
    ap.add_argument('--policy', default=str(Path(__file__).with_name('policy.yaml')))
    args = ap.parse_args(argv)

    candidate = Path(args.candidate).resolve()
    published = Path(args.published).resolve()
    verdict = Path(args.verdict).resolve()
    releases = Path(args.releases).resolve() if args.releases else published.parent / (published.name + '.releases')
    archive = Path(args.archive).resolve() if args.archive else published.parent / (published.name + '.archive')
    checker = Path(args.checker).resolve()
    policy = Path(args.policy).resolve()
    name = candidate.name

    if not candidate.is_dir() or not (candidate / 'SKILL.md').exists():
        return _refuse(published, name, 'candidate is not a skill package', None, 2, None)
    if not checker.exists() or not policy.exists():
        return _refuse(published, name, 'trusted checker or policy missing', None, 2, None)

    published.mkdir(parents=True, exist_ok=True)
    if published == verdict or published in verdict.parents:
        return _refuse(published, name, 'verdict must be outside the discovery root', None, 2, None)
    if releases not in verdict.parents:
        return _refuse(published, name, 'verdict must live inside the release root', None, 2, None)
    if not releases.parent.exists() or not os.access(releases.parent, os.W_OK):
        return _refuse(published, name, 'release destination unavailable', None, 2, None)
    if not archive.parent.exists() or not os.access(archive.parent, os.W_OK):
        return _refuse(published, name, 'archive destination unavailable', None, 2, None)

    lock_path = published / '.promote.lock'
    lock = open(lock_path, 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
    except OSError:
        lock.close()

    active, old_verdict, resolved = _active_snapshot(published, name, checker, policy)
    if active is None and old_verdict is not None:
        return _refuse(published, name, 'verdict exists without an active package', old_verdict, 2, None)
    if active is not None and old_verdict is not None and old_verdict.get('candidate_manifest_sha256') != active.get('manifest_sha256'):
        return _refuse(published, name, 'active package and verdict disagree', old_verdict, 2, {'active': active})
    if active is not None and old_verdict is None:
        old_verdict = {'status': 'published', 'candidate_revision': None,
                       'candidate_manifest_sha256': active.get('manifest_sha256'), 'promoter_version': VERSION}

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

    checker_sha = _sha(checker)
    policy_sha = _sha(policy)
    bundle_id = hashlib.sha256(
        f'{args.expect_revision}|{report.get("manifest_sha256")}|{checker_sha}|{policy_sha}'.encode()
    ).hexdigest()[:16]
    bundle_root = releases / args.expect_revision / bundle_id
    release_content = bundle_root / name
    release_verdict = bundle_root / f'{name}.verdict.json'
    release_manifest = bundle_root / f'{name}.manifest.json'

    def _release_matches() -> bool:
        if not (release_content.is_dir() and release_verdict.is_file() and release_manifest.is_file()):
            return False
        try:
            existing = json.loads(release_verdict.read_text(encoding='utf-8'))
            manifest_data = json.loads(release_manifest.read_text(encoding='utf-8'))
            existing_entries, existing_sha = _checker_module(checker).content_manifest(release_content)
            return (existing.get('candidate_revision') == args.expect_revision
                    and existing.get('candidate_manifest_sha256') == report.get('manifest_sha256')
                    and existing.get('checker_version') == report.get('checker_version')
                    and existing.get('policy_version') == report.get('policy_version')
                    and existing.get('checker_sha256') == checker_sha
                    and existing.get('policy_sha256') == policy_sha
                    and existing_sha == report.get('manifest_sha256')
                    and manifest_data.get('files') == entries
                    and not manifest_data.get('truncated'))
        except Exception:
            return False

    reuse = _release_matches()
    staging = None
    try:
        if not reuse:
            staging = Path(tempfile.mkdtemp(prefix=f'.sqa-release-{name}-{uuid.uuid4().hex[:8]}', dir=releases.parent))
            staging_content = staging / name
            staging_verdict = staging / f'{name}.verdict.json'
            staging_manifest = staging / f'{name}.manifest.json'
            if not _copy_verified(candidate, staging_content, entries):
                return _refuse(published, name, 'staging copy did not match verified entries', report, code, active)
            staged_report, staged_code = _run(checker, staging_content, policy, None, staging_manifest)
            if staged_report is None or staged_report.get('exit_code') != 0:
                return _refuse(published, name, 'staged copy did not revalidate', staged_report, staged_code, active)
            staged_entries, staged_truncated = _manifest_entries(staging_manifest)
            if staged_truncated:
                return _refuse(published, name, 'staged manifest truncated', staged_report, active)
            if staged_report.get('manifest_sha256') != report.get('manifest_sha256') or staged_entries != entries:
                return _refuse(published, name, 'staged manifest differs from validated manifest', staged_report, code, active)
            if os.environ.get('SQA_TEST_FAIL_AFTER_STAGE'):
                raise OSError('simulated interruption after staging, before activation')

            verdict_payload = {
                'schema_version': SCHEMA,
                'promoter_version': VERSION,
                'status': 'published',
                'candidate_revision': args.expect_revision,
                'candidate_manifest_sha256': report.get('manifest_sha256'),
                'published_manifest_sha256': staged_report.get('manifest_sha256'),
                'checker_version': report.get('checker_version'),
                            'policy_version': report.get('policy_version'),
                            'checker_sha256': checker_sha,
                            'policy_sha256': policy_sha,
                'schema_version': report.get('schema_version'),
                'summary': report.get('summary'),
                'file_count': len(entries),
            }
            staging_verdict.write_text(json.dumps(verdict_payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')

            bundle_root.mkdir(parents=True, exist_ok=True)
            for target in (release_content, release_verdict, release_manifest):
                if target.exists() or target.is_symlink():
                    backup = archive / name / (args.expect_revision + '.old')
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    if backup.is_dir():
                        shutil.rmtree(backup)
                    else:
                        backup.unlink(missing_ok=True)
                    shutil.move(str(target), str(backup))
            shutil.move(str(staging_content), str(release_content))
            shutil.move(str(staging_verdict), str(release_verdict))
            shutil.move(str(staging_manifest), str(release_manifest))
            shutil.rmtree(staging, ignore_errors=True)
            staging = None

        if os.environ.get('SQA_TEST_STOP_BEFORE_SWAP'):
            marker = Path(os.environ['SQA_TEST_STOP_BEFORE_SWAP'])
            marker.write_text('before swap\n', encoding='utf-8')
            os._exit(9)

        resolved = _resolve_active(published, name)
        already = (active is not None and old_verdict is not None
                  and old_verdict.get('candidate_revision') == args.expect_revision
                  and old_verdict.get('candidate_manifest_sha256') == report.get('manifest_sha256')
                  and old_verdict.get('checker_version') == report.get('checker_version')
                  and old_verdict.get('policy_version') == report.get('policy_version')
                  and old_verdict.get('checker_sha256') == checker_sha
                  and old_verdict.get('policy_sha256') == policy_sha
                  and active.get('manifest_sha256') == report.get('manifest_sha256')
                  and resolved is not None
                  and resolved[0] == release_content
                  and resolved[2] == release_verdict)
        if not already:
            tmp_link = published / f'.{name}.{args.expect_revision}.link'
            if tmp_link.exists() or tmp_link.is_symlink():
                tmp_link.unlink()
            os.symlink(os.path.relpath(release_content, published), tmp_link)
            os.replace(tmp_link, published / name)
            if os.environ.get('SQA_TEST_STOP_AFTER_SWAP'):
                marker = Path(os.environ['SQA_TEST_STOP_AFTER_SWAP'])
                marker.write_text('after swap\n', encoding='utf-8')
                os._exit(9)

        print(json.dumps({'status': 'published', 'revision': args.expect_revision,
                         'release': str(release_content), 'verdict': str(release_verdict),
                         'reused': reuse, 'no_op': already,
                         'manifest_sha256': report.get('manifest_sha256'), 'file_count': len(entries)}))
        return 0
    except OSError as exc:
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)
        tmp_link = published / f'.{name}.{args.expect_revision}.link'
        if tmp_link.exists() or tmp_link.is_symlink():
            tmp_link.unlink(missing_ok=True)
        return _refuse(published, name, f'publication interrupted: {exc}', None, 2, active)
    finally:
        lock.close()


if __name__ == '__main__':
    raise SystemExit(main())