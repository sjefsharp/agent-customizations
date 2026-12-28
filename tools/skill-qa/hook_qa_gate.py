from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
ADAPTER_VERSION = '1.0.0'
CHECKER = Path(__file__).with_name('check.py')
POLICY = Path(__file__).with_name('policy.yaml')
TIMEOUT = 20

def _skill_roots() -> List[Path]:
    roots: List[Path] = []
    raw = os.environ.get('SQA_ROOTS')
    if raw:
        roots = [Path(p) for p in raw.split(':') if p]
    return roots

def _find_skill(path: Optional[str], name: Optional[str]) -> Optional[Path]:
    if path:
        p = Path(path).expanduser()
        if p.is_dir():
            for cand in [p, *p.parents]:
                if (cand / 'SKILL.md').exists():
                    return cand
            return p
        if p.name == 'SKILL.md' and p.exists():
            return p.parent
    if name:
        for root in _skill_roots() or [Path.cwd()]:
            cand = root / name
            if (cand / 'SKILL.md').exists():
                return cand
    return None

def _target_from_tool(tool_name: str, args: Dict[str, Any]) -> Optional[Path]:
    if tool_name == 'skill_manage':
        ops = args.get('operations')
        if isinstance(ops, list) and ops:
            for op in ops:
                if not isinstance(op, dict):
                    continue
                p = _find_skill(op.get('path') or op.get('skill_path'), op.get('name') or op.get('skill'))
                if p:
                    return p
        return _find_skill(args.get('path'), args.get('name') or args.get('skill'))
    if tool_name in {'write_file', 'patch', 'apply_patch', 'edit_file'}:
        p = args.get('path') or args.get('file_path') or args.get('notebook_path')
        return _find_skill(str(p) if p else None, None)
    return None

def run_checker(skill: Path, timeout: int=TIMEOUT) -> Tuple[int, str, Dict[str, Any]]:
    try:
        p = subprocess.run([sys.executable, str(CHECKER), '--skill', str(skill), '--policy', str(POLICY), '--format', 'json'], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return (124, 'checker timeout', {})
    except OSError as exc:
        return (126, f'checker could not start: {exc}', {})
    try:
        data = json.loads(p.stdout) if p.stdout.strip() else {}
    except ValueError:
        return (127, 'checker produced malformed JSON', {})
    return (p.returncode, p.stderr.strip()[:400], data)

def evaluate(payload: Dict[str, Any]) -> Dict[str, Any]:
    tool_name = payload.get('tool_name') or ''
    args = payload.get('tool_input') or {}
    if not isinstance(args, dict):
        return {'action': 'block', 'message': 'Malformed tool_input; fail closed.'}
    skill = _target_from_tool(tool_name, args)
    if skill is None:
        if tool_name in {'terminal', 'execute_code'}:
            return {'action': 'allow', 'message': 'No decidable skill target for terminal/execute_code; use the worktree guard and promotion check.'}
        return {'action': 'block', 'message': f'Cannot reliably resolve a skill target for {tool_name}; fail closed.'}
    if not CHECKER.exists() or not POLICY.exists():
        return {'action': 'block', 'message': 'Checker or policy missing; fail closed.'}
    code, err, report = run_checker(skill)
    if code in (124, 126, 127):
        return {'action': 'block', 'message': f'QA checker unavailable ({code}); fail closed. {err}'}
    if code == 2:
        return {'action': 'block', 'message': f"QA incomplete/error (exit 2): a mandatory check did not run or the revision is unbound. {err} {json.dumps(report.get('summary', {}))}"}
    if code == 1:
        blockers = [r for r in report.get('results', []) if r['status'] == 'fail' and r['severity'] == 'BLOCKER']
        detail = '; '.join((f"{r['rule']} {r['location']}" for r in blockers[:5])) or 'BLOCKER'
        return {'action': 'block', 'message': f'QA BLOCKER: {detail}'}
    feedback = []
    if code == 3:
        feedback = [f"{r['rule']} {r['status']}" for r in report.get('results', []) if r['status'] in ('fail', 'warn')][:5]
    msg = 'QA allow'
    if feedback:
        msg += ' (disposition needed at promotion: ' + ', '.join(feedback) + ')'
    return {'action': 'allow', 'message': msg, 'skill': str(skill), 'manifest_sha256': report.get('manifest_sha256'), 'revision': report.get('revision')}

def self_test() -> int:
    import tempfile

    def write_skill(root: Path, name: str, broken: bool=False) -> Path:
        skill = root / name
        skill.mkdir(parents=True, exist_ok=True)
        text = f'---\nname: {name}\ndescription: Fixture skill for adapter tests.\nlicense: MIT\nplatforms: [linux]\nversion: 0.0.1\nauthor: tester\nmetadata:\n  hermes:\n    tags: [fixture]\n---\n## When to Use\n\nUse for tests.\n\n## Do not activate\n\nNot for production.\n'
        if broken:
            text += '\nSee `references/missing.md` and [`../../etc/passwd`].\n'
        (skill / 'SKILL.md').write_text(text, encoding='utf-8')
        return skill
    cases: List[Tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        clean = write_skill(root, 'fixture-skill')
        blocked = write_skill(root, 'blocked-skill', broken=True)
        os.environ['SQA_ROOTS'] = str(root)
        cases.append(('allow clean skill', evaluate({'tool_name': 'skill_manage', 'tool_input': {'name': 'fixture-skill'}})['action'] == 'allow'))
        cases.append(('block broken reference', evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(blocked / 'SKILL.md')}})['action'] == 'block'))
        cases.append(('block malformed payload', evaluate({})['action'] == 'block'))
        cases.append(('allow undecidable terminal', evaluate({'tool_name': 'terminal', 'tool_input': {'command': 'echo hi'}})['action'] == 'allow'))
        global CHECKER, POLICY
        real_checker, real_policy = (CHECKER, POLICY)
        CHECKER = Path('/nonexistent/check.py')
        try:
            cases.append(('block missing checker', evaluate({'tool_name': 'write_file', 'tool_input': {'path': str(clean / 'SKILL.md')}})['action'] == 'block'))
        finally:
            CHECKER, POLICY = (real_checker, real_policy)
    ok = True
    for name, passed in cases:
        print(f"{('PASS' if passed else 'FAIL')} {name}")
        ok = ok and passed
    print(f'adapter self-test: {sum((1 for _, p in cases if p))}/{len(cases)} pass')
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
