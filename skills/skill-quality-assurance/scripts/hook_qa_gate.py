from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ADAPTER_VERSION = '1.1.0'
CHECKER = Path(os.environ.get('SQA_CHECKER') or Path(__file__).with_name('check.py'))
POLICY = Path(os.environ.get('SQA_POLICY') or Path(__file__).with_name('policy.yaml'))
POLICY_ROOT = Path(os.environ.get('SQA_POLICY_ROOT') or Path(__file__).resolve().parent)
TIMEOUT = 20


def _skill_roots() -> List[Path]:
    raw = os.environ.get('SQA_ROOTS')
    if raw:
        return [Path(p) for p in raw.split(':') if p]
    return []


def _find_skill(path: Optional[str], name: Optional[str]) -> Optional[Path]:
    if path:
        p = Path(path).expanduser()
        if p.is_file():
            if p.name == 'SKILL.md':
                return p.parent
            for cand in p.parents:
                if (cand / 'SKILL.md').exists():
                    return cand
            return None
        if p.is_dir():
            for cand in [p, *p.parents]:
                if (cand / 'SKILL.md').exists():
                    return cand
            return None
    if name:
        for root in _skill_roots() or [Path.cwd()]:
            cand = root / name
            if (cand / 'SKILL.md').exists():
                return cand
    return None


def _classify(tool_name: str, args: Dict[str, Any]) -> Tuple[str, Optional[Path]]:
    if tool_name == 'skill_manage':
        ops = args.get('operations')
        targets: List[Tuple[Optional[str], Optional[str], Optional[str]]] = []
        if isinstance(ops, list):
            for op in ops:
                if isinstance(op, dict):
                    targets.append((op.get('action'), op.get('path') or op.get('skill_path'), op.get('name') or op.get('skill')))
        else:
            targets.append((args.get('action'), args.get('path'), args.get('name') or args.get('skill')))
        for action, path, name in targets:
            skill = _find_skill(path, name)
            if action in {'patch', 'update', 'delete', 'rename', 'move'}:
                return 'authoring', skill
            if skill is not None:
                return 'inside', skill
            if action == 'create':
                return 'new', None
        return 'none', None
    if tool_name in {'write_file', 'patch', 'apply_patch', 'edit_file'}:
        p = args.get('path') or args.get('file_path') or args.get('notebook_path')
        if not p:
            return 'none', None
        skill = _find_skill(str(p), None)
        return ('inside', skill) if skill is not None else ('unrelated', None)
    return 'none', None


def _policy_ids() -> List[str]:
    try:
        import yaml
        data = yaml.safe_load(POLICY.read_text(encoding='utf-8')) or {}
        rules = data.get('rules') or []
        if isinstance(rules, dict):
            return list(rules.keys())
        return [str(r) for r in rules]
    except Exception:
        return []


def _report_ok(report: Any, required: List[str]) -> Tuple[bool, str]:
    if not isinstance(report, dict):
        return False, 'malformed checker result (not an object)'
    for key in ('schema_version', 'results', 'summary', 'exit_code'):
        if key not in report:
            return False, f'missing key {key}'
    if report.get('exit_code') not in (0, 1, 2, 3):
        return False, f'unexpected exit code {report.get("exit_code")}'
    results = report.get('results')
    if not isinstance(results, list):
        return False, 'results is not a list'
    ids = {r.get('rule') for r in results if isinstance(r, dict)}
    missing = [r for r in required if r not in ids]
    if missing:
        return False, f'mandatory rules missing: {missing[:6]}'
    if any(isinstance(r, dict) and r.get('status') == 'error' for r in results):
        return False, 'checker reported an error result'
    return True, ''


def run_checker(skill: Path, timeout: int = TIMEOUT) -> Tuple[int, str, Any]:
    try:
        p = subprocess.run(
            [sys.executable, str(CHECKER), '--skill', str(skill), '--policy', str(POLICY),
             '--policy-root', str(POLICY_ROOT), '--format', 'json'],
            capture_output=True, text=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return 124, 'checker timeout', {}
    except OSError as exc:
        return 126, f'checker could not start: {exc}', {}
    try:
        data = json.loads(p.stdout) if p.stdout.strip() else {}
    except ValueError:
        return 127, 'checker produced malformed JSON', {}
    return p.returncode, p.stderr.strip()[:400], data


def evaluate(payload: Dict[str, Any]) -> Dict[str, Any]:
    tool_name = payload.get('tool_name') or ''
    args = payload.get('tool_input') or {}
    if not isinstance(args, dict):
        return {'action': 'block', 'message': 'Malformed tool_input; fail closed.'}
    if not tool_name and not args:
        return {'action': 'block', 'message': 'Malformed hook payload; fail closed.'}
    scope, skill = _classify(tool_name, args)
    if scope in ('none', 'unrelated'):
        return {'action': 'allow', 'message': f'No decidable skill target ({scope}); promotion binding applies.'}
    if scope == 'new':
        return {'action': 'allow', 'message': 'New-skill creation is staging; whole-package validation binds at promotion.'}
    if scope == 'authoring':
        return {'action': 'allow', 'message': 'Authoring operation (patch/update/delete/rename) is logged, not a directive; promotion binds the complete check.'}
    if skill is None:
        return {'action': 'block', 'message': 'Resolved scope is missing a skill target; fail closed.'}
    if not CHECKER.exists() or not POLICY.exists():
        return {'action': 'allow', 'message': 'QA feedback unavailable (checker or policy missing); promotion will refuse.'}
    code, err, report = run_checker(skill)
    if code in (124, 126, 127) or not isinstance(report, dict):
        return {'action': 'allow', 'message': f'QA feedback unavailable (checker could not produce a report: {err}); promotion will refuse.'}
    blockers = [r for r in report.get('results', []) if isinstance(r, dict) and r.get('status') == 'fail' and r.get('severity') == 'BLOCKER']
    detail = '; '.join(f"{r.get('rule')} {r.get('location')}" for r in blockers[:5]) or 'none'
    direct = tool_name in {'write_file', 'patch', 'apply_patch', 'edit_file'}
    authorized = [Path(p) for p in os.environ.get('SQA_AUTHORIZED_ROOTS', '').split(os.pathsep) if p]
    if direct and blockers and any(str(skill.resolve()) == str(r.resolve()) or str(skill.resolve()).startswith(str(r.resolve()) + os.sep) for r in authorized):
        return {'action': 'allow', 'message': 'QA repair allowed in an authorized worktree (logged, not a directive); promotion binds the complete check.',
                'skill': str(skill), 'manifest_sha256': report.get('manifest_sha256'), 'revision': report.get('revision')}
    if direct and blockers:
        return {'action': 'block', 'message': f'QA BLOCKER: {detail}. Promotion would refuse this content.'}
    return {'action': 'allow', 'message': f'QA feedback (logged, not a directive): blockers={detail}. Promotion binds the complete check.',
            'skill': str(skill), 'manifest_sha256': report.get('manifest_sha256'), 'revision': report.get('revision')}


def self_test() -> int:
    global CHECKER, POLICY

    def write_skill(root: Path, name: str, broken: bool = False) -> Path:
        skill = root / name
        skill.mkdir(parents=True, exist_ok=True)
        text = (
            f'---\nname: {name}\n'
            'description: Fixture skill for adapter tests.\n'
            'license: MIT\nplatforms: [linux]\nversion: 0.0.1\nauthor: tester\n'
            'metadata:\n  hermes:\n    tags: [fixture]\n---\n'
            '## When to Use\n\nUse for tests.\n\n## Do not activate\n\nNot for production.\n'
        )
        if broken:
            text += '\nSee `references/missing.md` and [`../../etc/passwd`].\n'
        (skill / 'SKILL.md').write_text(text, encoding='utf-8')
        return skill

    def fake_checker(code: int, payload: Dict[str, Any]) -> Path:
        path = Path(tempfile.gettempdir()) / 'sqa-fake-checker.py'
        path.write_text(
            'import json, sys\n'
            f'payload = json.loads({json.dumps(payload)})\n'
            'print(json.dumps(payload))\n'
            f'sys.exit({code})\n',
            encoding='utf-8',
        )
        return path

    def full_report(exit_code: int = 0, missing: Optional[List[str]] = None, blockers: Optional[List[str]] = None) -> Dict[str, Any]:
        ids = [f'SQ-R{i:02d}' for i in range(1, 21)]
        if missing:
            ids = [i for i in ids if i not in missing]
        blockers = set(blockers or [])
        results = [{'rule': i, 'status': 'fail' if i in blockers else 'pass', 'severity': 'BLOCKER', 'location': 'test', 'evidence': 'test'} for i in ids]
        return {'schema_version': 'sqa/1', 'checker_version': '1.0.0', 'policy_version': 'qa-1.0.0',
                'results': results, 'summary': {}, 'exit_code': exit_code}

    cases: List[Tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        clean = write_skill(root, 'clean-skill')
        broken = write_skill(root, 'broken-skill', broken=True)
        os.environ['SQA_ROOTS'] = str(root)

        cases.append(('allow clean skill write', evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(clean / 'SKILL.md')}})['action'] == 'allow'))
        cases.append(('allow new skill create',
                      evaluate({'tool_name': 'skill_manage', 'tool_input': {'action': 'create', 'name': 'brand-new-skill'}})['action'] == 'allow'))
        cases.append(('allow unrelated README write',
                      evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(root / 'README.md')}})['action'] == 'allow'))
        cases.append(('allow supporting file addition',
                      evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(clean / 'references' / 'new.md')}})['action'] == 'allow'))
        cases.append(('allow skill_manage repair of an incorrect name',
                      evaluate({'tool_name': 'skill_manage', 'tool_input': {'operations': [
                          {'action': 'patch', 'name': 'broken-skill', 'path': str(broken / 'SKILL.md')},
                          {'action': 'patch', 'name': 'broken-skill', 'path': str(broken / 'references' / 'new.md')},
                      ]}})['action'] == 'allow'))
        cases.append(('allow multi-file edit via operations',
                      evaluate({'tool_name': 'skill_manage', 'tool_input': {'operations': [
                          {'action': 'patch', 'path': str(clean / 'SKILL.md')},
                          {'action': 'patch', 'path': str(clean / 'references' / 'a.md')},
                      ]}})['action'] == 'allow'))
        cases.append(('block broken direct write with exposed blockers',
                      evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(broken / 'SKILL.md')}})['action'] == 'block'
                      and 'QA BLOCKER' in evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(broken / 'SKILL.md')}})['message']
                      and 'SQ-R' in evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(broken / 'SKILL.md')}})['message']))
        cases.append(('allow skill_manage repair with logged feedback',
                      evaluate({'tool_name': 'skill_manage', 'tool_input': {'operations': [
                          {'action': 'patch', 'name': 'broken-skill', 'path': str(broken / 'SKILL.md')},
                      ]}})['action'] == 'allow'
                      and 'logged' in evaluate({'tool_name': 'skill_manage', 'tool_input': {'operations': [
                          {'action': 'patch', 'name': 'broken-skill', 'path': str(broken / 'SKILL.md')},
                      ]}})['message']))
        os.environ['SQA_AUTHORIZED_ROOTS'] = str(broken)
        cases.append(('allow direct repair in authorized worktree (logged)',
                      evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(broken / 'SKILL.md')}})['action'] == 'allow'
                      and 'authorized worktree' in evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(broken / 'SKILL.md')}})['message']))
        os.environ.pop('SQA_AUTHORIZED_ROOTS', None)
        cases.append(('block direct repair outside authorized worktree',
                      evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(broken / 'SKILL.md')}})['action'] == 'block'))
        cases.append(('block malformed payload', evaluate({})['action'] == 'block'))

        real_checker, real_policy = CHECKER, POLICY
        try:
            CHECKER = fake_checker(2, full_report(2))
            cases.append(('allow incomplete checker with feedback unavailable', evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(clean / 'SKILL.md')}})['action'] == 'allow'))
            CHECKER = fake_checker(0, {'not': 'a report'})
            cases.append(('allow malformed checker result with feedback unavailable', evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(clean / 'SKILL.md')}})['action'] == 'allow'))
            CHECKER = fake_checker(0, full_report(0, missing=['SQ-R07']))
            cases.append(('allow unexpected result with feedback unavailable', evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(clean / 'SKILL.md')}})['action'] == 'allow'))
            CHECKER = Path('/nonexistent/check.py')
            cases.append(('allow missing checker with feedback unavailable', evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(clean / 'SKILL.md')}})['action'] == 'allow'))
        finally:
            CHECKER, POLICY = real_checker, real_policy

        cases.append(('allow undecidable terminal',
                      evaluate({'tool_name': 'terminal', 'tool_input': {'command': 'echo hi'}})['action'] == 'allow'))

    ok = True
    for name, passed in cases:
        print(f"{'PASS' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"adapter self-test: {sum(1 for _, p in cases if p)}/{len(cases)} pass")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description='Narrow pre_tool_call QA adapter')
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--timeout', type=int, default=TIMEOUT)
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        print(json.dumps({'action': 'block', 'message': 'Malformed hook payload; fail closed.'}))
        return 0
    if payload.get('hook_event_name') not in (None, 'pre_tool_call'):
        print(json.dumps({'action': 'allow'}))
        return 0
    print(json.dumps(evaluate(payload)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
