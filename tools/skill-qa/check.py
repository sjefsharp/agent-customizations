from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
CHECKER_VERSION = '1.0.0'
SCHEMA_VERSION = 'sqa/1'
try:
    import yaml
except ImportError:
    json.dump({'schema_version': SCHEMA_VERSION, 'checker_version': CHECKER_VERSION, 'error': 'required dependency PyYAML is unavailable', 'exit_code': 2}, sys.stdout, indent=2)
    sys.stderr.write('check.py: PyYAML is required\n')
    raise SystemExit(2)

class DuplicateKeyError(ValueError):
    pass

class _UniqueKeyLoader(yaml.SafeLoader):
    pass

def _construct_mapping(loader: yaml.SafeLoader, node: yaml.Node, deep: bool=False) -> Dict[Any, Any]:
    mapping: Dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise DuplicateKeyError(f'duplicate key: {key!r}')
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping
_UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)

def split_frontmatter(text: str) -> Tuple[Optional[str], str, str]:
    if text.startswith('\ufeff'):
        text = text[1:]
    if not text.startswith('---'):
        return (None, text, 'missing YAML opening fence')
    lines = text.splitlines(keepends=True)
    if len(lines) < 3 or lines[0].strip() != '---':
        return (None, text, 'malformed YAML opening fence')
    for i in range(1, len(lines)):
        if lines[i].strip() in ('---', '...'):
            raw = ''.join(lines[1:i])
            body = ''.join(lines[i + 1:])
            return (raw, body, None)
    return (None, text, 'missing YAML closing fence')

def parse_frontmatter(raw: Optional[str]) -> Dict[Any, Any]:
    if raw is None:
        raise DuplicateKeyError('no frontmatter')
    loaded = yaml.load(raw, Loader=_UniqueKeyLoader)
    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise DuplicateKeyError('frontmatter is not a mapping')
    return loaded

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

def content_manifest(root: Path) -> Tuple[List[Dict[str, str]], str]:
    entries: List[Dict[str, str]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted((d for d in dirnames if d not in ('.git', '__pycache__', '.pytest_cache')))
        for name in sorted(filenames):
            if name.endswith(('.pyc', '.pyo')):
                continue
            p = Path(dirpath) / name
            entries.append({'path': p.relative_to(root).as_posix(), 'sha256': sha256_file(p)})
    entries.sort(key=lambda e: e['path'])
    digest = hashlib.sha256(''.join((f"{e['path']}:{e['sha256']}\n" for e in entries)).encode()).hexdigest()
    return (entries, digest)

def canonical_anchor(s: str) -> str:
    return re.sub('-+', '-', s)

def github_anchor(text: str) -> str:
    s = text.strip().lower()
    s = s.replace('—', '-').replace('–', '-').replace('’', "'")
    s = re.sub('[^\\w\\s-]', '', s, flags=re.UNICODE)
    s = re.sub('\\s+', '-', s.strip())
    return s.strip('-')

def slugify_duplicates(heads: Iterable[str]) -> Dict[str, int]:
    seen: Dict[str, int] = {}
    out: Dict[str, str] = {}
    for h in heads:
        base = github_anchor(h)
        n = seen.get(base, 0)
        out[h] = base if n == 0 else f'{base}-{n + 1}'
        seen[base] = n + 1
    return out

def count_tokens_estimate(text: str) -> Tuple[int, str]:
    words = len(re.findall('\\S+', text))
    return (int(words * 1.35 + 0.5), 'whitespace-estimate v1 (words*1.35)')

def run_syntax_check(cmd: List[str], timeout: int=20) -> Tuple[bool, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (p.returncode == 0, (p.stdout or p.stderr).strip()[:400], ' '.join(cmd))
    except (OSError, subprocess.SubprocessError) as exc:
        return (False, str(exc)[:400], ' '.join(cmd))

class Findings:

    def __init__(self) -> None:
        self.items: List[Dict[str, Any]] = []

    def add(self, rule_id: str, severity: str, status: str, location: str, evidence: str, rationale: str, remediation: str='', verification: str='', applicable: bool=True) -> None:
        self.items.append({'rule': rule_id, 'severity': severity, 'status': status, 'location': location, 'evidence': evidence, 'rationale': rationale, 'remediation': remediation, 'verification': verification, 'applicable': applicable})

    def by_rule(self) -> Dict[str, Dict[str, Any]]:
        return {i['rule']: i for i in self.items}

def check_frontmatter(fm: Dict[Any, Any], raw: Optional[str], parse_error: Optional[str], findings: Findings) -> None:
    if parse_error:
        findings.add('SQ-R01', 'BLOCKER', 'fail', 'SKILL.md frontmatter', parse_error, 'Portable skills require a single valid YAML frontmatter document.', 'Correct the frontmatter; keep one document and unique keys.', 'Re-run the checker; expect SQ-R01 pass.')
        return
    findings.add('SQ-R01', 'BLOCKER', 'pass', 'SKILL.md frontmatter', 'Valid YAML mapping with unique keys.', 'Objective portable conformance.', '', 'Re-run; expect pass.')

def check_name(fm: Dict[Any, Any], skill_dir: Path, findings: Findings) -> None:
    name = fm.get('name')
    if not isinstance(name, str) or not name:
        findings.add('SQ-R02', 'BLOCKER', 'fail', 'frontmatter name', 'missing or non-string name.', 'Portable name is required and must match the parent directory.', 'Add a lowercase-kebab-case `name` equal to the skill directory name.', 'Re-run; expect SQ-R02 pass.')
        return
    parent = skill_dir.name
    ok = bool(re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*', name)) and len(name) <= 64 and (name == parent)
    findings.add('SQ-R02', 'BLOCKER', 'pass' if ok else 'fail', 'frontmatter name', f"name={name!r} parent={parent!r} pattern_ok={bool(re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*', name))}", 'The Agent Skills name must be portable, lowercase-alphanumeric-hyphen, <=64 chars, and match the directory.', 'Rename the directory or the `name` field so they match exactly.', 'Re-run; expect SQ-R02 pass.')

def check_metadata(fm: Dict[Any, Any], policy: Dict[str, Any], findings: Findings) -> None:
    required = policy.get('required_frontmatter') or ['description']
    for key in required:
        present = key in fm and fm.get(key) not in (None, '')
        findings.add('SQ-R03', 'BLOCKER' if key in ('description', 'name') else 'MAJOR', 'pass' if present else 'fail', f'frontmatter {key}', f'present={present}', 'Required metadata for the active policy profile.', f'Add a non-empty `{key}`.' if not present else '', 'Re-run; expect SQ-R03 pass.')
    for key in policy.get('hermes_authoring_fields', []) or []:
        if key not in fm:
            findings.add('SQ-R03', 'MAJOR', 'fail', f'frontmatter {key}', f'missing {key}', 'Hermes native authoring requires this field; it is a Hermes extension, not portable.', f'Add `{key}` per the repository convention.', 'Re-run; expect SQ-R03 pass.')

def check_extension_isolation(fm: Dict[Any, Any], findings: Findings) -> None:
    metadata = fm.get('metadata')
    if metadata is None:
        findings.add('SQ-R04', 'MAJOR', 'fail', 'frontmatter metadata', 'missing metadata mapping.', 'Hermes extensions must be isolated under metadata.hermes; portable fields stay top-level.', 'Add `metadata.hermes` for Hermes-specific keys.', 'Re-run; expect SQ-R04 pass.')
        return
    if not isinstance(metadata, dict):
        findings.add('SQ-R04', 'BLOCKER', 'fail', 'frontmatter metadata', 'metadata is not a mapping.', 'metadata must be a map of strings to values.', 'Make metadata a mapping.', 'Re-run; expect SQ-R04 pass.')
        return
    hermes = metadata.get('hermes')
    if hermes is None:
        findings.add('SQ-R04', 'MAJOR', 'warn', 'frontmatter metadata.hermes', 'metadata present without metadata.hermes.', 'Hermes extensions belong under metadata.hermes; absence may be valid for non-Hermes consumers.', 'Add metadata.hermes only if Hermes-specific keys are used.', 'Re-run; expect SQ-R04 pass or documented portability.')
        return
    if not isinstance(hermes, dict):
        findings.add('SQ-R04', 'BLOCKER', 'fail', 'frontmatter metadata.hermes', 'metadata.hermes is not a mapping.', 'Hermes extensions must be a mapping.', 'Make metadata.hermes a mapping.', 'Re-run; expect SQ-R04 pass.')
        return
    allowed = set(('tags', 'related_skills', 'requires', 'default_prompt'))
    unknown = sorted((k for k in hermes if k not in allowed))
    findings.add('SQ-R04', 'BLOCKER' if unknown else 'pass', 'pass' if not unknown else 'fail', 'frontmatter metadata.hermes', f'allowed_keys={sorted(allowed)} unknown={unknown}', 'Only declared Hermes extension keys are permitted; unknown keys are not portable and may be ignored.', 'Remove unknown keys or declare them in the policy.', 'Re-run; expect SQ-R04 pass.')

def check_description(fm: Dict[Any, Any], policy: Dict[str, Any], findings: Findings) -> None:
    desc = fm.get('description')
    if not isinstance(desc, str) or not desc.strip():
        findings.add('SQ-R05a', 'BLOCKER', 'fail', 'frontmatter description', 'missing or non-string description.', 'Portable description is required and bounded by 1,024 characters.', 'Add a concise description of 1-1024 characters.', 'Re-run; expect SQ-R05a pass.')
        return
    if len(desc) > 1024:
        findings.add('SQ-R05a', 'BLOCKER', 'fail', 'frontmatter description', f'length={len(desc)} limit=1024', 'The portable description limit is 1,024 characters.', 'Shorten the description to <=1024 characters.', 'Re-run; expect SQ-R05a pass.')
    else:
        findings.add('SQ-R05a', 'BLOCKER', 'pass', 'frontmatter description', f'length={len(desc)} limit=1024', 'Within the portable 1,024-character limit.', '', 'Re-run; expect SQ-R05a pass.')
    limit = int((policy.get('effective_limits') or {}).get('hermes_description_limit', 60))
    if len(desc) > limit:
        findings.add('SQ-R05b', 'MAJOR', 'fail', 'frontmatter description (effective index budget)', f'length={len(desc)} effective_limit={limit} model_sees={desc[:limit]!r}', 'The effective Hermes discovery budget truncates the description the model sees; this is separate from the portable 1,024 limit.', 'Shorten to the effective budget, or record an approved exception.', 'Re-run; inspect the observed description in a fresh session.')
    else:
        findings.add('SQ-R05b', 'MAJOR', 'pass', 'frontmatter description (effective index budget)', f'length={len(desc)} effective_limit={limit} truncated=False', 'Within the effective Hermes discovery budget.', '', 'Re-run; expect SQ-R05b pass.')

def check_guidance_limits(skill_dir: Path, policy: Dict[str, Any], findings: Findings) -> None:
    skill_md = skill_dir / 'SKILL.md'
    text = skill_md.read_text(encoding='utf-8')
    lines = text.splitlines()
    max_lines = int((policy.get('guidance_limits') or {}).get('max_skill_lines', 500))
    max_tokens = int((policy.get('guidance_limits') or {}).get('max_body_tokens', 5000))
    n_lines = len(lines)
    n_tokens, tok_name = count_tokens_estimate(text)
    findings.add('SQ-R06', 'MINOR', 'pass' if n_lines < max_lines else 'warn', 'SKILL.md', f'physical_lines={n_lines} guidance_max={max_lines} (counting: 1-indexed physical lines, final newline not counted as a line)', '500 physical lines is guidance, not a hard portable requirement; kept advisory for the first pilot.', 'Split reference material into files if the limit is approached.', 'Re-run; line count and convention are reported.')
    findings.add('SQ-R06b', 'MINOR', 'pass' if n_tokens < max_tokens else 'warn', 'SKILL.md body', f'estimated_tokens={n_tokens} tokenizer={tok_name} guidance_max={max_tokens}', '5,000 tokens is guidance; the figure is an estimate, not a tokenizer measurement.', 'Move stable detail into references; keep the loader body focused.', f'Re-run with the declared estimator ({tok_name}); treat as an estimate.')

def _extract_toc(lines: List[str]) -> Tuple[Optional[int], List[str]]:
    start = None
    for i, line in enumerate(lines[:100], start=1):
        if re.match('^#{1,3}\\s+Table of Contents\\s*$', line, re.I):
            start = i
            break
    if start is None:
        return (None, [])
    entries: List[str] = []
    for line in lines[start:]:
        if line.startswith('#') and (not line.startswith('###')):
            break
        item = re.match(r'(?:[-*+]|\d+[.)])\s+', line.lstrip())
        if item:
            label, marker, target = line.lstrip()[item.end():].partition('](#')
            anchor, end, _ = target.partition(')')
            if label.startswith('[') and marker and end and anchor:
                entries.append(anchor)
        elif line.strip() == '':
            continue
        elif line.startswith('#'):
            break
    return (start, entries)

def check_toc(skill_dir: Path, policy: Dict[str, Any], findings: Findings) -> None:
    skill_md = skill_dir / 'SKILL.md'
    text = skill_md.read_text(encoding='utf-8')
    lines = text.splitlines()
    toc_line_threshold = int((policy.get('guidance_limits') or {}).get('toc_line_threshold', 100))
    if len(lines) <= toc_line_threshold:
        findings.add('SQ-R07', 'MINOR', 'not_applicable', 'SKILL.md', f'physical_lines={len(lines)} <= threshold={toc_line_threshold}', 'The navigable-TOC guidance applies only to Markdown over 100 physical lines.', '', 'Re-run; expect not_applicable.')
        return
    start, entries = _extract_toc(lines)
    if start is None:
        findings.add('SQ-R07', 'MINOR', 'fail', 'SKILL.md TOC', f"physical_lines={len(lines)} no 'Table of Contents' heading within first 100 lines", 'Local policy: documents over 100 physical lines need a complete navigable TOC in the first 100 lines.', 'Add a TOC after the introductory heading, before line 100.', 'Re-run; expect SQ-R07 pass.')
        return
    if start > toc_line_threshold:
        findings.add('SQ-R07', 'MINOR', 'fail', 'SKILL.md TOC', f'toc_start={start} threshold={toc_line_threshold}', 'The TOC must be within the first 100 physical lines.', 'Move the TOC earlier.', 'Re-run; expect SQ-R07 pass.')
        return
    heads = [re.sub('^#{1,6}\\s*', '', l) for l in lines if re.match('^#{1,6}\\s+', l)]
    slugs = slugify_duplicates(heads)
    heading_slugs = set(slugs.values())
    missing = [a for a in entries if canonical_anchor(a) not in {canonical_anchor(h) for h in heading_slugs}]
    h2 = [re.sub('^#{1,6}\\s*', '', l) for l in lines if re.match('^##\\s+', l)]
    h2 = [h for h in h2 if github_anchor(h) != 'table-of-contents']
    h2_slugs = {github_anchor(h) for h in h2}
    toc_canon = {canonical_anchor(e) for e in entries}
    missing_h2 = sorted((s for s in h2_slugs if canonical_anchor(s) not in toc_canon))
    status = 'pass' if not missing and (not missing_h2) else 'fail'
    findings.add('SQ-R07', 'MINOR', status, 'SKILL.md TOC', f'toc_start={start} entries={len(entries)} unresolved_anchors={missing} missing_h2={missing_h2[:8]}', 'Local policy: a complete navigable TOC within the first 100 lines; completeness is measured against H2 headings.', 'Add missing entries or correct anchors; keep the TOC within 100 lines.', 'Re-run; expect SQ-R07 pass.')
FILE_EXT = ('.md', '.py', '.sh', '.json', '.yaml', '.yml', '.txt', '.jar', '.pdf', '.archimate', '.item', '.csv', '.xml')
CMD_WORDS = {'python3', 'python', 'bash', 'sh', 'cd', 'export', 'git', 'jq', 'grep', 'rg', 'cat', 'ls', 'cp', 'mv', 'rm', 'mkdir', 'chmod', 'xvfb-run', 'source', 'set'}

def _looks_like_path(t: str) -> bool:
    if not t or any((c in t for c in '<>|*?[]$')) or t.startswith(('http://', 'https://', 'mailto:', '#')):
        return False
    if any((c in t for c in '\n\t')) or any((c in t for c in ('  ',))):
        return False
    if t.startswith('-'):
        return False
    if t.split()[0] in CMD_WORDS:
        return False
    if '/' not in t:
        return False
    if t.endswith(FILE_EXT):
        return True
    return bool(re.match('^(references|scripts|assets|test)/', t))

def check_references(skill_dir: Path, policy: Dict[str, Any], findings: Findings) -> None:
    root = skill_dir.resolve()
    artifacts = set(policy.get('artifact_filenames') or [])
    blockers: List[str] = []
    majors: List[str] = []
    warns: List[str] = []
    checked = 0

    def resolve(raw: str, base: Path, via_link: bool) -> None:
        nonlocal checked
        if raw.startswith(('http://', 'https://', 'mailto:', '#')):
            return
        if '..' in raw.split('/'):
            blockers.append(raw)
            return
        checked += 1
        if raw.startswith('/') or raw.startswith('~') or re.match('^[A-Za-z]:', raw):
            (blockers if via_link else warns).append(raw)
            return
        candidate = (base / raw).resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            blockers.append(raw)
            return
        if candidate.is_dir() or candidate.exists():
            if candidate.name in artifacts:
                majors.append(f'{raw} (artifact filename)')
            return
        root_candidate = (root / raw).resolve()
        if root_candidate.is_dir() or root_candidate.exists():
            if root_candidate.name in artifacts:
                majors.append(f'{raw} (artifact filename)')
            return
        if re.match('^(references|scripts|assets|test|agents)/', raw):
            majors.append(f'{raw} (missing)')
        return

    def scan_file(path: Path) -> None:
        try:
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            return
        base = path.parent
        for target in re.findall('\\[[^\\]]*\\]\\([^)]*\\)', text):
            m = re.search('\\]\\(([^)#]+)', target)
            if m:
                resolve(m.group(1).strip(), base, True)
        for token in re.findall('`([^`]+)`', text):
            t = token.strip()
            if not t or any((c in t for c in '<>|*?[]$')):
                continue
            if '/' in t or t.endswith(FILE_EXT):
                resolve(t, base, False)
    for path in sorted(skill_dir.rglob('*')):
        if path.is_file() and path.suffix in ('.md', '.py', '.sh'):
            scan_file(path)
    if blockers:
        findings.add('SQ-R09', 'BLOCKER', 'fail', 'SKILL.md references', f'path_escapes_or_absolute_links={blockers[:8]} checked={checked}', 'References must stay inside the skill package; absolute links and escapes are not portable.', 'Use package-relative links; remove machine-specific paths from link targets.', 'Re-run; expect SQ-R09 pass.')
    elif majors:
        findings.add('SQ-R09', 'MAJOR', 'fail', 'SKILL.md references', f'unresolved_or_machine_specific={majors[:12]} checked={checked}', 'Required relative references must resolve; absolute/home paths in examples are portability observations.', 'Create the referenced file or correct the path; move machine-specific paths into an explicitly environment-scoped reference.', 'Re-run; expect SQ-R09 pass.')
    else:
        findings.add('SQ-R09', 'BLOCKER', 'pass', 'SKILL.md references', f'all_relative_refs_resolve checked={checked}', 'References are package-relative and resolvable.', '', 'Re-run; expect SQ-R09 pass.')

def check_context_cost(skill_dir: Path, policy: Dict[str, Any], findings: Findings) -> None:
    text = (skill_dir / 'SKILL.md').read_text(encoding='utf-8', errors='replace')
    n_tokens, tok_name = count_tokens_estimate(text)
    budget = int((policy.get('guidance_limits') or {}).get('context_budget_tokens', 8000))
    findings.add('SQ-R20', 'MINOR', 'pass' if n_tokens <= budget else 'warn', 'SKILL.md context cost', f'estimated_tokens={n_tokens} tokenizer={tok_name} context_budget={budget}', 'Context cost is a budget concern, not a portable conformance rule; the figure is an estimate.', 'Move stable detail into references; keep the loaded body focused.', f'Re-run with the declared estimator ({tok_name}); treat as an estimate.')

def check_collision(skill_dirs: List[Path], findings: Findings) -> None:
    names: Dict[str, List[str]] = {}
    for d in skill_dirs:
        sm = d / 'SKILL.md'
        if not sm.exists():
            continue
        try:
            text = sm.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        m = re.search('^name:\\s*(\\S+)', text, re.M)
        name = m.group(1) if m else d.name
        names.setdefault(name, []).append(str(d))
    duplicates = {k: v for k, v in names.items() if len(v) > 1}
    findings.add('SQ-R11', 'BLOCKER' if duplicates else 'pass', 'fail' if duplicates else 'pass', 'effective roots', f'duplicate_skill_names={ {k: v[:4] for k, v in list(duplicates.items())[:4]}} roots={len(skill_dirs)}', 'Same skill name in more than one effective root is ambiguous or shadowed; native resolution refuses or picks a tier.', 'Rename one skill or remove it from an effective root; record the intended precedence.', 'Re-run with the effective roots; expect SQ-R11 pass.')

def check_headings(skill_dir: Path, findings: Findings) -> None:
    text = (skill_dir / 'SKILL.md').read_text(encoding='utf-8')
    lines = text.splitlines()
    heads = [re.sub('^#{1,6}\\s*', '', l) for l in lines if re.match('^#{1,6}\\s+', l)]
    dupes = sorted({h for h in heads if heads.count(h) > 1})
    findings.add('SQ-R10', 'MAJOR', 'pass' if not dupes else 'fail', 'SKILL.md headings', f'duplicate_headings={dupes[:8]} total={len(heads)}', 'Duplicate headings make TOC anchors ambiguous and navigation unreliable.', 'Rename duplicates or make anchors explicit.', 'Re-run; expect SQ-R10 pass.')

def script_syntax(skill_dir: Path, findings: Findings) -> None:
    checked = 0
    failures: List[str] = []
    versions: List[str] = []
    for path in sorted(skill_dir.rglob('*')):
        if not path.is_file():
            continue
        if path.suffix == '.sh':
            checked += 1
            ok, out, cmd = run_syntax_check(['bash', '-n', str(path)])
            versions.append(_version('bash'))
            if not ok:
                failures.append(f'{path.relative_to(skill_dir)}: {out[:120]}')
        elif path.suffix == '.py':
            checked += 1
            try:
                compile(path.read_text(encoding='utf-8', errors='replace'), str(path), 'exec')
                ok, out = True, ''
            except (SyntaxError, ValueError) as exc:
                ok, out = False, f'{exc.__class__.__name__}: {exc}'
            versions.append(_version(sys.executable))
            if not ok:
                failures.append(f'{path.relative_to(skill_dir)}: {out[:120]}')
        elif path.suffix == '.js' or path.name.endswith('.mjs'):
            checked += 1
            ok, out, cmd = run_syntax_check(['node', '--check', str(path)])
            versions.append(_version('node'))
            if not ok:
                failures.append(f'{path.relative_to(skill_dir)}: {out[:120]}')
    findings.add('SQ-R12', 'MAJOR', 'pass' if not failures else 'fail', 'scripts/', f'checked={checked} failures={failures[:6]} interpreters={versions[:4]}', 'Scripts must parse with their declared interpreters; reproducible versions are recorded.', 'Fix syntax or record why a file is not executed.', 'Re-run; expect SQ-R12 pass.')

def _version(executable: str) -> str:
    ok, out, _ = run_syntax_check([executable, '--version'], timeout=10)
    first = out.splitlines()[0][:120] if ok and out else 'unavailable'
    return f'{executable}: {first}'

def check_security(skill_dir: Path, policy: Dict[str, Any], findings: Findings) -> None:
    secret_patterns = [('AKIA[0-9A-Z]{16}', 'AWS access key id'), ('-----BEGIN [A-Z ]*PRIVATE KEY-----', 'private key block'), ('gh[pousr]_[A-Za-z0-9]{36,}', 'GitHub token'), ('sk-[A-Za-z0-9]{20,}', 'model/API key shape'), ('(?i)(api[_-]?key|secret|token)\\s*[:=]\\s*[\'\\"][^\'\\"]{8,}[\'\\"]', 'inline credential assignment')]
    dangerous = [('curl\\s+[^\\n|]*\\|\\s*(bash|sh)', 'remote pipe to shell'), ('wget\\s+[^\\n|]*\\|\\s*(bash|sh)', 'remote pipe to shell')]
    placeholder = re.compile('(?i)(invalid|example|placeholder|changeme|change-me|dummy|fake|sample|selftest|self-test|test-?token|xxx+|\\*{3,})')
    secrets: List[str] = []
    risky: List[str] = []
    for path in sorted(skill_dir.rglob('*')):
        if not path.is_file() or path.suffix not in ('.md', '.py', '.sh', '.json', '.txt', '.yaml', '.yml'):
            continue
        try:
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        rel = path.relative_to(skill_dir).as_posix()
        for pattern, label in secret_patterns:
            for m in re.finditer(pattern, text):
                value = m.group(0)
                if placeholder.search(value):
                    continue
                if value.strip().startswith(('$(', '${')) or '$' in value:
                    continue
                secrets.append(f'{rel}: {label}')
        for pattern, label in dangerous:
            if re.search(pattern, text):
                risky.append(f'{rel}: {label}')
    findings.add('SQ-R13', 'BLOCKER' if secrets else 'MAJOR', 'pass' if not secrets and (not risky) else 'fail' if secrets else 'warn', 'skill package', f'secrets={secrets[:6]} risky_patterns={risky[:6]}', 'Credentials must not be embedded; remote piping is an approved exception only with explicit justification.', 'Remove secrets; replace remote pipes with pinned downloads and verification, or document an approved exception.', 'Re-run with the declared pattern set and version; scope is the files listed in policy.')

def check_dependencies(skill_dir: Path, findings: Findings) -> None:
    deps = [p for p in skill_dir.rglob('*') if p.is_file() and (p.suffix in ('.jar', '.whl', '.tgz', '.zip') or 'requirements' in p.name or 'lock' in p.name.lower())]
    skill_md = (skill_dir / 'SKILL.md').read_text(encoding='utf-8', errors='replace')
    unreferenced = [d.relative_to(skill_dir).as_posix() for d in deps if d.relative_to(skill_dir).as_posix() not in skill_md]
    findings.add('SQ-R14', 'MAJOR', 'pass' if not unreferenced else 'warn', 'dependencies', f'dependency_files={len(deps)} unreferenced_in_SKILL.md={unreferenced[:8]}', 'Every bundled dependency or lockfile should be justified and referenced for maintenance.', 'Reference the dependency and its provenance/license in SKILL.md or a reference.', 'Re-run; expect SQ-R14 pass or a documented waiver.')

def check_activation(fm: Dict[Any, Any], skill_dir: Path, findings: Findings) -> None:
    text = (skill_dir / 'SKILL.md').read_text(encoding='utf-8', errors='replace')
    has_when = bool(re.search('^#{1,6}\\s*(?:\\d+[.)]\\s*)?When to Use', text, re.M | re.I))
    has_anti = bool(re.search('^#{0,6}\\s*(?:\\d+[.)]\\s*)?(?:[*+-]\\s*)?(?:\\*\\s*)?(?:Do not activate|Do not use|Anti-?triggers)(?![A-Za-z])', text, re.M | re.I))
    findings.add('SQ-R18', 'MAJOR', 'pass' if has_when and has_anti else 'fail', 'SKILL.md activation', f'when_to_use={has_when} anti_trigger={has_anti}', 'Activation needs positive triggers and explicit anti-triggers so selection is unambiguous.', "Add 'When to Use' and a 'Do not activate'/anti-trigger section.", 'Re-run; expect SQ-R18 pass.')

def check_overlap(skill_dirs: List[Path], findings: Findings) -> None:
    if len(skill_dirs) < 2:
        findings.add('SQ-R19', 'MINOR', 'not_applicable', 'effective roots', f'only {len(skill_dirs)} root(s) supplied', 'Overlap detection needs at least two skills in the effective roots.', '', 'Re-run with multiple roots; expect not_applicable or a result.')
        return
    descriptions = {}
    for d in skill_dirs:
        sm = d / 'SKILL.md'
        if not sm.exists():
            continue
        try:
            text = sm.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        raw, _, error = split_frontmatter(text)
        try:
            description = parse_frontmatter(raw).get('description') if not error else None
        except (ValueError, yaml.YAMLError):
            description = None
        descriptions[d.name] = description.strip().lower() if isinstance(description, str) else ''
    pairs = []
    names = list(descriptions)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = (descriptions[names[i]], descriptions[names[j]])
            if not a or not b:
                continue
            aw = set(a.split())
            bw = set(b.split())
            jac = len(aw & bw) / max(1, len(aw | bw))
            if jac >= 0.6:
                pairs.append(f'{names[i]}<->{names[j]} jaccard={jac:.2f}')
    findings.add('SQ-R19', 'MINOR', 'pass' if not pairs else 'warn', 'effective roots', f'high_overlap_pairs={pairs[:8]}', 'Composable skills should not shadow each other through near-identical descriptions.', 'Differentiate triggers or narrow scope; record the separation.', 'Re-run with the effective roots; expect SQ-R19 pass or a disposition.')

def _git_root_head(skill_dir: Path) -> Tuple[Optional[Path], Optional[str]]:
    try:
        root = subprocess.run(['git', '-C', str(skill_dir), 'rev-parse', '--show-toplevel'], capture_output=True, text=True, timeout=5)
        head = subprocess.run(['git', '-C', str(skill_dir), 'rev-parse', 'HEAD'], capture_output=True, text=True, timeout=5)
        if root.returncode == 0 and head.returncode == 0:
            return Path(root.stdout.strip()), head.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return None, None

def _ignored_runtime(rel: str) -> bool:
    parts = rel.split('/')
    return any(p in ('__pycache__', '.pytest_cache') for p in parts) or rel.endswith(('.pyc', '.pyo'))


def _tree_manifest(repo: Path, rev: str, rel: str) -> Optional[Dict[str, Tuple[str, str]]]:
    commit = re.fullmatch(r'[0-9a-f]{40}(?:[0-9a-f]{24})?', rev)
    if commit is None:
        return None
    try:
        treeish = f'{commit.group()}^{{commit}}'
        listed = subprocess.run(['git', '-C', str(repo), '--literal-pathspecs', 'ls-tree', '-rz', treeish, '--', rel], capture_output=True, text=True, timeout=10)
        if listed.returncode != 0:
            return None
        prefix = rel.rstrip('/') + '/'
        out: Dict[str, Tuple[str, str]] = {}
        for line in listed.stdout.rstrip('\0').split('\0') if listed.stdout else ():
            meta, path = line.split('\t', 1)
            parts = meta.split()
            if len(parts) != 3:
                continue
            mode, typ, blob = parts
            if typ not in ('blob', 'link'):
                continue
            key = path[len(prefix):] if path.startswith(prefix) else path
            if _ignored_runtime(key):
                continue
            content = subprocess.run(['git', '-C', str(repo), 'cat-file', 'blob', blob], capture_output=True, timeout=10)
            if content.returncode != 0:
                return None
            if mode == '120000':
                out[key] = ('link', content.stdout.decode('utf-8', 'replace'))
            else:
                out[key] = ('blob', hashlib.sha256(content.stdout).hexdigest())
        return out
    except (OSError, subprocess.SubprocessError):
        return None

def check_revision_binding(skill_dir: Path, expect_revision: Optional[str], findings: Findings) -> Tuple[Dict[str, Any], str]:
    entries, manifest_sha = content_manifest(skill_dir)
    info: Dict[str, Any] = {'file_count': len(entries), 'manifest_sha256': manifest_sha, 'files': entries[:200], 'truncated': len(entries) > 200}
    checked = {e['path']: ('link', os.readlink(skill_dir / e['path'])) if (skill_dir / e['path']).is_symlink() else ('blob', e['sha256']) for e in entries}
    if not expect_revision:
        rev = _git_revision(skill_dir)
        if rev:
            findings.add('SQ-R16', 'BLOCKER', 'pass', 'revision binding', f'revision={rev} manifest_sha256={manifest_sha} bound_to_expected=off', 'Content manifest is computed; an expected revision was not supplied, so the verdict is not yet bound to a reviewed commit.', 'Pass --expect-revision with the reviewed commit for promotion.', 'Re-run with --expect-revision <sha>; expect SQ-R16 pass.')
        else:
            findings.add('SQ-R16', 'MAJOR', 'warn', 'revision binding', 'not a git worktree or no HEAD', 'The verdict cannot be bound to a commit outside a reviewed revision.', 'Run the check inside the reviewed worktree/commit.', 'Re-run in the reviewed revision; expect SQ-R16 pass.')
        return (info, manifest_sha)
    repo, head = _git_root_head(skill_dir)
    if repo is None:
        findings.add('SQ-R16', 'BLOCKER', 'fail', 'revision binding', f'expected={expect_revision} actual=not-a-git-worktree', 'A promotion verdict must be bound to content from a reviewed Git commit.', 'Run the check from the reviewed worktree/commit.', 'Re-run with --expect-revision <sha> in the reviewed worktree; expect SQ-R16 pass.')
        return (info, manifest_sha)
    rel = os.path.relpath(skill_dir, repo).replace(os.sep, '/')
    tree = _tree_manifest(repo, expect_revision, rel)
    if tree is None:
        findings.add('SQ-R16', 'BLOCKER', 'fail', 'revision binding', f'expected={expect_revision} tree={rel} unreadable', 'The reviewed tree could not be read for the checked package.', 'Use a valid commit that contains the package; do not publish.', 'Re-run with --expect-revision <sha>; expect SQ-R16 pass.')
        return (info, manifest_sha)
    diffs = []
    for path in sorted(set(tree) | set(checked)):
        if tree.get(path) != checked.get(path):
            if path not in tree:
                diffs.append(f'{path}: added-not-in-tree')
            elif path not in checked:
                diffs.append(f'{path}: deleted-in-checked')
            else:
                diffs.append(f'{path}: content-changed {tree[path]} != {checked[path]}')
    if diffs:
        findings.add('SQ-R16', 'BLOCKER', 'fail', 'revision binding', f'expected={expect_revision} tree={rel} differences={diffs[:10]} count={len(diffs)}', 'The checked package must equal the exact reviewed Git tree, including untracked, deleted and renamed files.', 'Do not publish; restore the reviewed content or re-review the exact revision.', 'Re-run with --expect-revision <sha>; expect SQ-R16 pass.')
    else:
        findings.add('SQ-R16', 'BLOCKER', 'pass', 'revision binding', f'expected={expect_revision} tree={rel} head={head} manifest_sha256={manifest_sha} files={len(checked)}', 'Checked content equals the exact reviewed Git tree.', '', 'Re-run; expect SQ-R16 pass.')
    return (info, manifest_sha)

def _git_revision(skill_dir: Path) -> Optional[str]:
    try:
        p = subprocess.run(['git', '-C', str(skill_dir), 'rev-parse', 'HEAD'], capture_output=True, text=True, timeout=5)
        if p.returncode == 0:
            return p.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return None

def check_edit_manifest(manifest: Optional[str], findings: Findings) -> None:
    if manifest is None:
        findings.add('SQ-R15', 'MINOR', 'not_applicable', 'edit manifest', 'no --edit-manifest supplied (create mode)', 'Knowledge-preservation mapping is required when reorganizing an existing document; create mode has no prior map.', '', 'Re-run with --edit-manifest for edit-mode audits; expect a result.')
        return
    try:
        data = json.loads(manifest)
        if not isinstance(data, dict):
            raise ValueError('edit manifest must be a mapping')
    except ValueError as exc:
        findings.add('SQ-R15', 'BLOCKER', 'error', 'edit manifest', f'unreadable: {exc}', 'An edit manifest is mandatory for edit-mode reorganization.', 'Provide a valid manifest mapping requirements, procedures, examples, constraints and evidence.', 'Re-run with a valid manifest; expect SQ-R15 pass.')
        return
    sections = data.get('sections') or {}
    required = {'requirements', 'procedures', 'examples', 'constraints', 'evidence'}
    missing = sorted(required - set(sections))
    findings.add('SQ-R15', 'BLOCKER' if missing else 'pass', 'pass' if not missing else 'fail', 'edit manifest', f'sections={sorted(sections)} missing={missing}', 'Reorganization must map requirements, procedures, examples, constraints and evidence before editing.', 'Add the missing sections or record an approved exception with coverage evidence.', 'Re-run; expect SQ-R15 pass.')

def check_no_silent_skip(results: List[Dict[str, Any]], policy_ids: List[str], findings: Findings) -> None:
    seen = {r['rule'] for r in results}
    own = 'SQ-R17'
    missing = [r for r in policy_ids if r not in seen and r != own]
    findings.add('SQ-R17', 'BLOCKER', 'pass' if not missing else 'error', 'checker contract', f'missing_mandatory_checks={missing}', 'Missing or incomplete mandatory checks must be visible; the checker must never silently skip a rule.', 'Implement the missing check or mark it not_applicable with an explicit reason.', 'Re-run; expect SQ-R21 pass.')

def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')

def run_self_tests(policy: Dict[str, Any]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    fm = '---\nname: fixture-skill\ndescription: Fixture skill for boundary tests.\nlicense: MIT\nplatforms: [linux]\n---\n'
    toc = '## Table of Contents\n\n- [Body](#body)\n'

    def build_skill(lines: int, with_toc: bool) -> str:
        head = fm + (toc if with_toc else '')
        head_lines = head.splitlines()
        body_open = ['## Body', '']
        fixed = len(head_lines) + len(body_open)
        if lines < fixed:
            raise ValueError('fixture too small')
        padding = lines - fixed
        return ''.join((l + '\n' for l in head_lines)) + ''.join((l + '\n' for l in body_open)) + ''.join((f'p{i}\n' for i in range(padding)))

    def case(name: str, text: str, expect_rule: str, expect_status: str) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'fixture-skill'
            _write(root / 'SKILL.md', text)
            rep = run_check(root, policy, expect_revision=None, edit_manifest=None, run_self_test=False)
            status = next((r['status'] for r in rep['results'] if r['rule'] == expect_rule), 'missing')
            results.append({'case': name, 'rule': expect_rule, 'expected': expect_status, 'actual': status, 'pass': status == expect_status})
    case('toc-100-lines', build_skill(100, True), 'SQ-R07', 'not_applicable')
    case('toc-101-lines', build_skill(101, True), 'SQ-R07', 'pass')
    case('lines-499', build_skill(499, False), 'SQ-R06', 'pass')
    case('lines-500', build_skill(500, False), 'SQ-R06', 'warn')
    case('lines-501', build_skill(501, False), 'SQ-R06', 'warn')
    case('duplicate-key', '---\nname: fixture-skill\nname: fixture-skill\ndescription: Dupe.\n---\nBody\n', 'SQ-R01', 'fail')
    case('name-mismatch', '---\nname: wrong-name\ndescription: Mismatch.\nlicense: MIT\nplatforms: [linux]\n---\nBody\n', 'SQ-R02', 'fail')
    case('broken-ref', '---\nname: fixture-skill\ndescription: Broken reference.\nlicense: MIT\nplatforms: [linux]\n---\nSee `references/missing.md`.\n', 'SQ-R09', 'fail')
    case('escape-ref', '---\nname: fixture-skill\ndescription: Escaping reference.\nlicense: MIT\nplatforms: [linux]\n---\nSee [`../../etc/passwd`].\n', 'SQ-R09', 'fail')
    return results

def _fm_unused(skill_dir: Path) -> Dict[Any, Any]:
    raw, _body, _err = split_frontmatter((skill_dir / 'SKILL.md').read_text(encoding='utf-8'))
    try:
        return parse_frontmatter(raw)
    except Exception:
        return {}

def run_check(skill_dir: Path, policy: Dict[str, Any], expect_revision: Optional[str], edit_manifest: Optional[str], run_self_test: bool, roots: Optional[List[str]]=None) -> Dict[str, Any]:
    findings = Findings()
    skill_dir = skill_dir.resolve()
    skill_md = skill_dir / 'SKILL.md'
    if not skill_md.exists():
        findings.add('SQ-R01', 'BLOCKER', 'error', 'SKILL.md', 'missing', 'A skill package must contain SKILL.md.', 'Add SKILL.md.', 'Re-run; expect SQ-R01 pass.')
        results = findings.items
        return {'schema_version': SCHEMA_VERSION, 'checker_version': CHECKER_VERSION, 'policy_version': policy.get('policy_version'), 'root': str(skill_dir), 'results': results, 'summary': _summary(results), 'ok': False, 'exit_code': 2}
    raw, _body, parse_err = split_frontmatter(skill_md.read_text(encoding='utf-8'))
    try:
        fm = parse_frontmatter(raw)
    except Exception as exc:
        fm = {}
        findings.add('SQ-R01', 'BLOCKER', 'fail', 'SKILL.md frontmatter', f'parse error: {exc}', 'Frontmatter must be valid, unique-key YAML.', 'Fix the frontmatter.', 'Re-run; expect SQ-R01 pass.')
    check_frontmatter(fm, raw, parse_err, findings)
    check_name(fm, skill_dir, findings)
    check_metadata(fm, policy, findings)
    check_extension_isolation(fm, findings)
    check_description(fm, policy, findings)
    check_guidance_limits(skill_dir, policy, findings)
    check_toc(skill_dir, policy, findings)
    check_references(skill_dir, policy, findings)
    check_headings(skill_dir, findings)
    script_syntax(skill_dir, findings)
    check_security(skill_dir, policy, findings)
    check_dependencies(skill_dir, findings)
    check_activation(fm, skill_dir, findings)
    check_context_cost(skill_dir, policy, findings)
    all_dirs = [skill_dir] + [Path(r) for r in roots or []]
    check_collision(all_dirs, findings)
    check_overlap(all_dirs, findings)
    manifest, manifest_sha = check_revision_binding(skill_dir, expect_revision, findings)
    check_edit_manifest(edit_manifest, findings)
    self_tests = run_self_tests(policy) if run_self_test else None
    if run_self_test:
        passed = sum(1 for case in self_tests if case['pass'])
        failed = [case['case'] for case in self_tests if not case['pass']]
        findings.add('SQ-R08', 'BLOCKER', 'pass' if not failed else 'fail', 'self-test', f'passed={passed} total={len(self_tests)} failed={failed[:6]}', 'Boundary fixtures prove the line/TOC/frontmatter/link rules.', 'Fix the fixture or rule implementation; a failing required self-test fails the verdict.', 'Re-run --self-test; expect SQ-R08 pass.')
    policy_ids = list(policy.get('rules') or [])
    results = findings.items
    check_no_silent_skip(results, policy_ids, findings)
    results = findings.items
    return {'schema_version': SCHEMA_VERSION, 'checker_version': CHECKER_VERSION, 'policy_version': policy.get('policy_version'), 'root': str(skill_dir), 'revision': _git_revision(skill_dir), 'manifest_sha256': manifest_sha, 'manifest_truncated': manifest['truncated'], 'manifest_file_count': manifest['file_count'], 'manifest': manifest, 'results': results, 'self_test': self_tests, 'summary': _summary(results), 'ok': _exit_code(results) == 0, 'exit_code': _exit_code(results)}

def _summary(results: List[Dict[str, Any]]) -> Dict[str, int]:
    s = {'blockers': 0, 'majors': 0, 'minors': 0, 'advisories': 0, 'not_applicable': 0, 'passes': 0, 'fails': 0, 'errors': 0}
    for r in results:
        if r['status'] == 'fail':
            s['fails'] += 1
            if r['severity'] == 'BLOCKER':
                s['blockers'] += 1
            elif r['severity'] == 'MAJOR':
                s['majors'] += 1
            elif r['severity'] == 'MINOR':
                s['minors'] += 1
            else:
                s['advisories'] += 1
        elif r['status'] == 'error':
            s['errors'] += 1
        elif r['status'] == 'not_applicable':
            s['not_applicable'] += 1
        else:
            s['passes'] += 1
    return s

def _exit_code(results: List[Dict[str, Any]]) -> int:
    if any((r['status'] == 'error' for r in results)):
        return 2
    if any((r['status'] == 'fail' and r['severity'] == 'BLOCKER' for r in results)):
        return 1
    if any((r['status'] == 'fail' for r in results)):
        return 3
    return 0

def format_text(report: Dict[str, Any]) -> str:
    out = [f"Skill QA {report['checker_version']} policy={report['policy_version']} exit={report['exit_code']} summary={report['summary']}"]
    for r in report['results']:
        if r['status'] in ('pass', 'not_applicable'):
            continue
        out.append(f"[{r['status']}:{r['severity']}] {r['rule']} {r['location']}\n  evidence: {r['evidence'][:300]}")
        if r.get('remediation'):
            out.append(f"  fix: {r['remediation'][:300]}")
    return '\n'.join(out)

def scoped_path(root: Path, path: Path) -> Path:
    root = root.resolve(strict=True)
    resolved = (root / path).resolve()
    if not root.is_dir() or not resolved.is_relative_to(root) or resolved == root:
        raise ValueError('document path must be inside its authorized root')
    return resolved

def read_document(root: Path, path: Path, extensions: Tuple[str, ...]) -> str:
    document = scoped_path(root, path)
    if document.suffix not in extensions or not document.is_file():
        raise ValueError('expected a regular document with a supported extension')
    return document.read_text(encoding='utf-8')

def load_policy(root: Path, path: Path) -> Dict[str, Any]:
    data = yaml.safe_load(read_document(root, path, ('.yaml', '.yml'))) or {}
    if not isinstance(data, dict) or 'rules' not in data:
        raise ValueError("policy must be a mapping containing a 'rules' list")
    return data

def main(argv: Optional[List[str]]=None) -> int:
    ap = argparse.ArgumentParser(description='Deterministic Skill Quality Assurance checker')
    ap.add_argument('--skill', required=True, help='skill directory')
    ap.add_argument('--root', action='append', default=[], help='additional effective root for collision/overlap scan')
    ap.add_argument('--policy', default=None, help='policy YAML (default: policy.yaml next to this script)')
    ap.add_argument('--policy-root', type=Path, default=Path(__file__).resolve().parent, help='trusted policy directory')
    ap.add_argument('--format', choices=['json', 'text'], default='json')
    ap.add_argument('--manifest', default=None)
    ap.add_argument('--manifest-root', type=Path, default=Path.cwd(), help='authorized directory for a new manifest file')
    ap.add_argument('--expect-revision', default=None)
    ap.add_argument('--edit-manifest', default=None)
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--strict-major', action='store_true', help='treat MAJOR failures as exit 1')
    args = ap.parse_args(argv)
    policy_path = Path(args.policy or 'policy.yaml')
    try:
        if args.policy and policy_path.resolve().is_relative_to(args.policy_root.resolve()):
            policy_path = policy_path.resolve()
        policy = load_policy(args.policy_root, policy_path)
        edit_manifest = read_document(Path.cwd(), Path(args.edit_manifest), ('.json',)) if args.edit_manifest else None
        skill = Path(args.skill)
        report = run_check(skill, policy, args.expect_revision, edit_manifest, args.self_test, roots=args.root)
        if args.manifest and 'manifest' in report:
            output = scoped_path(args.manifest_root, Path(args.manifest))
            if output.suffix != '.json':
                raise ValueError('manifest output requires a .json filename')
            with output.open('x', encoding='utf-8') as stream:
                json.dump(report['manifest'], stream, indent=2, sort_keys=True)
                stream.write('\n')
    except (OSError, ValueError, yaml.YAMLError) as exc:
        json.dump({'schema_version': SCHEMA_VERSION, 'checker_version': CHECKER_VERSION, 'error': f'checker input/output failed: {exc}', 'exit_code': 2}, sys.stdout, indent=2)
        return 2
    if args.strict_major and report['exit_code'] == 3:
        report['exit_code'] = 1
        report['ok'] = False
    if args.format == 'text':
        print(format_text(report))
    else:
        json.dump(report, sys.stdout, indent=2, sort_keys=False)
        sys.stdout.write('\n')
    return report['exit_code']
if __name__ == '__main__':
    raise SystemExit(main())
