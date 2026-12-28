from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

VALIDATOR_VERSION = '1.0.0'
SCHEMA_VERSION = 'skill-md-validation/1'
MAX_SKILL_LINES = 500
MAX_SKILL_TOKENS = 5000
MAX_DESCRIPTION_CHARS = 1024
MAX_NAME_CHARS = 64
TOC_LINE_LIMIT = 100
TOC_HEADING_RE = re.compile(r'^#{1,3}\s+(?:Table of Contents|Contents)\s*$', re.IGNORECASE)
HEADING_RE = re.compile(r'^(#{1,6})\s+(.*?)\s*$')
TOC_ENTRY_RE = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+\[([^\]]*)\]\(#([^)]+)\)')
LINK_RE = re.compile(r'\[([^\]]*)\]\(([^)]+)\)')
INLINE_CODE_RE = re.compile(r'`([^`]*)`')
FILE_EXTENSIONS = ('.md', '.py', '.sh', '.js', '.ts', '.json', '.yaml', '.yml', '.txt', '.toml', '.cfg', '.ini', '.css', '.html')
CMD_WORDS = {'python', 'python3', 'py', 'bash', 'sh', 'zsh', 'node', 'npm', 'npx', 'bun', 'deno', 'go', 'uv', 'pip', 'pipx', 'uvx', 'make', 'cargo', 'pytest', 'jq', 'yq', 'git', 'gh', 'curl', 'wget', 'tar', 'unzip', 'zip', 'rm', 'cp', 'mv', 'ls', 'cat', 'grep', 'rg', 'find', 'xargs', 'sed', 'awk', 'cut', 'sort', 'uniq', 'head', 'tail', 'wc', 'tee', 'env', 'export', 'source', 'set', 'cd', 'pwd', 'mkdir', 'touch', 'chmod', 'chown', 'ln', 'test', 'echo', 'printf', 'read', 'return', 'exit', 'true', 'false'}

try:
    import yaml
except ImportError:
    print(json.dumps({'schema_version': SCHEMA_VERSION, 'validator_version': VALIDATOR_VERSION, 'error': 'required dependency PyYAML is unavailable', 'exit_code': 2}, indent=2))
    raise SystemExit(2)


class UniqueKeyLoader(yaml.SafeLoader):
    pass


def construct_unique_mapping(loader: yaml.SafeLoader, node: yaml.Node, deep: bool = False) -> Dict[Any, Any]:
    mapping: Dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise ValueError(f'duplicate key: {key!r}')
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_unique_mapping)


def split_frontmatter(source_text: str) -> Tuple[Optional[str], str, Optional[str]]:
    text = source_text[1:] if source_text.startswith('\ufeff') else source_text
    if not text.startswith('---'):
        return None, text, 'missing YAML opening fence'
    lines = text.splitlines(keepends=True)
    if len(lines) < 3 or lines[0].strip() != '---':
        return None, text, 'malformed YAML opening fence'
    for index in range(1, len(lines)):
        if lines[index].strip() in ('---', '...'):
            raw = ''.join(lines[1:index])
            body = ''.join(lines[index + 1:])
            return raw, body, None
    return None, text, 'missing YAML closing fence'


def parse_frontmatter_mapping(raw: Optional[str]) -> Dict[Any, Any]:
    if raw is None:
        raise ValueError('no frontmatter')
    loaded = yaml.load(raw, Loader=UniqueKeyLoader)
    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise ValueError('frontmatter is not a mapping')
    return loaded


def canonical_anchor(value: str) -> str:
    return re.sub(r'-+', '-', value.strip())


def github_anchor(value: str) -> str:
    slug = value.strip().lower()
    slug = slug.replace('—', '-').replace('–', '-').replace('’', "'")
    slug = re.sub(r'[^\w\s-]', '', slug, flags=re.UNICODE)
    slug = re.sub(r'\s+', '-', slug.strip())
    return slug.strip('-')


def map_headings_to_slugs(headings: Iterable[str]) -> Dict[str, str]:
    slugs: Dict[str, str] = {}
    counts: Dict[str, int] = {}
    for heading in headings:
        base = github_anchor(heading)
        count = counts.get(base, 0)
        slugs[heading] = base if count == 0 else f'{base}-{count + 1}'
        counts[base] = count + 1
    return slugs


def count_token_estimate(text: str) -> Tuple[int, str]:
    words = len(re.findall(r'\S+', text))
    return int(words * 1.35 + 0.5), 'whitespace-estimate v1 (words*1.35)'


class Findings:
    def __init__(self) -> None:
        self.items: List[Dict[str, Any]] = []

    def add(self, rule_id: str, severity: str, status: str, location: str, evidence: str, rationale: str, remediation: str = '', verification: str = '', applicable: bool = True) -> None:
        self.items.append({'rule': rule_id, 'severity': severity, 'status': status, 'location': location, 'evidence': evidence, 'rationale': rationale, 'remediation': remediation, 'verification': verification, 'applicable': applicable})

    def by_rule(self, rule_id: str) -> List[Dict[str, Any]]:
        return [item for item in self.items if item['rule'] == rule_id]


def validate_frontmatter(frontmatter: Optional[Dict[Any, Any]], parse_error: Optional[str], skill_root: Path, findings: Findings) -> None:
    location = str(skill_root / 'SKILL.md')
    if parse_error is not None or frontmatter is None:
        findings.add('S01', 'BLOCKER', 'fail', location, f'frontmatter_error={parse_error or "missing"}', 'A portable skill requires one valid YAML frontmatter document.', 'Correct the frontmatter; keep one document with unique keys.', 'Re-run; expect S01 pass.')
        return
    issues: List[str] = []
    name = frontmatter.get('name')
    if not isinstance(name, str) or not name:
        issues.append('name must be a non-empty string')
    elif not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name) or len(name) > MAX_NAME_CHARS:
        issues.append(f'name must be lowercase kebab-case with 1-{MAX_NAME_CHARS} characters')
    elif name != skill_root.name:
        issues.append(f'name {name!r} does not match directory {skill_root.name!r}')
    description = frontmatter.get('description')
    if not isinstance(description, str) or not description.strip():
        issues.append('description must be a non-empty string')
    elif len(description) > MAX_DESCRIPTION_CHARS:
        issues.append(f'description exceeds {MAX_DESCRIPTION_CHARS} characters')
    if issues:
        findings.add('S01', 'BLOCKER', 'fail', location, '; '.join(issues), 'Portable frontmatter requires a matching name and a bounded description.', 'Fix the frontmatter name/description and re-run.', 'Re-run; expect S01 pass.')
    else:
        findings.add('S01', 'BLOCKER', 'pass', location, f'name={name!r} description_chars={len(description)}', 'Frontmatter is a valid mapping with a matching name and a bounded description.', '', 'Re-run; expect S01 pass.')


def validate_guidance_limits(skill_root: Path, findings: Findings) -> None:
    path = skill_root / 'SKILL.md'
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()
    tokens, estimator = count_token_estimate(text)
    if len(lines) > MAX_SKILL_LINES:
        severity, status = 'BLOCKER', 'fail'
        evidence = f'physical_lines={len(lines)} limit={MAX_SKILL_LINES} estimated_tokens={tokens} estimator={estimator}'
    elif tokens > MAX_SKILL_TOKENS:
        severity, status = 'MAJOR', 'fail'
        evidence = f'estimated_tokens={tokens} limit={MAX_SKILL_TOKENS} estimator={estimator} physical_lines={len(lines)}'
    else:
        severity, status = 'BLOCKER', 'pass'
        evidence = f'physical_lines={len(lines)} limit={MAX_SKILL_LINES} estimated_tokens={tokens} limit={MAX_SKILL_TOKENS} estimator={estimator}'
    findings.add('S02', severity, status, str(path), evidence, 'The skill keeps a bounded loader and a focused body; token counts are estimates.', 'Move stable detail into references or shorten the file, then re-run.', 'Re-run; expect S02 pass.')


def extract_table_of_contents(lines: Sequence[str]) -> Tuple[Optional[int], List[str]]:
    start: Optional[int] = None
    for index, line in enumerate(lines[:TOC_LINE_LIMIT]):
        if TOC_HEADING_RE.match(line):
            start = index
            break
    if start is None:
        return None, []
    entries: List[str] = []
    for line in lines[start + 1:]:
        if line.startswith('#'):
            break
        match = TOC_ENTRY_RE.match(line)
        if match:
            entries.append(match.group(2).strip())
            continue
        if not line.strip():
            continue
        break
    return start + 1, entries


def validate_table_of_contents(markdown_path: Path, skill_root: Path, findings: Findings) -> None:
    text = markdown_path.read_text(encoding='utf-8')
    lines = text.splitlines()
    location = markdown_path.relative_to(skill_root).as_posix()
    if len(lines) <= TOC_LINE_LIMIT:
        findings.add('S03', 'BLOCKER', 'not_applicable', location, f'lines={len(lines)} threshold={TOC_LINE_LIMIT}', 'A TOC is required only for markdown files longer than 100 lines.', 'No action.', 'Re-run; expect S03 not_applicable.')
        return
    start, entries = extract_table_of_contents(lines)
    if start is None or start > TOC_LINE_LIMIT:
        findings.add('S03', 'BLOCKER', 'fail', location, f'lines={len(lines)} toc_start={start} threshold={TOC_LINE_LIMIT}', 'A markdown file over 100 lines needs a TOC within the first 100 lines.', 'Add a TOC within the first 100 lines.', 'Re-run; expect S03 pass.')
        return
    headings = [HEADING_RE.match(line).group(2) for line in lines if HEADING_RE.match(line)]
    heading_slugs = list(map_headings_to_slugs(headings).values())
    heading_canonical = {canonical_anchor(slug) for slug in heading_slugs}
    missing_entries = [entry for entry in entries if canonical_anchor(entry) not in heading_canonical]
    h2_headings = [HEADING_RE.match(line).group(2) for line in lines if HEADING_RE.match(line) and HEADING_RE.match(line).group(1) == '##']
    toc_canonical = {canonical_anchor(entry) for entry in entries}
    missing_h2 = sorted(slug for slug in (github_anchor(heading) for heading in h2_headings) if slug not in ('table-of-contents', 'contents') and canonical_anchor(slug) not in toc_canonical)
    if missing_entries or missing_h2:
        findings.add('S03', 'BLOCKER', 'fail', location, f'lines={len(lines)} toc_start={start} entries={len(entries)} missing_entries={missing_entries[:8]} missing_h2={missing_h2[:8]}', 'A long markdown file needs a complete, resolvable TOC covering every H2 heading.', 'Add the missing entries or correct the anchors and re-run.', 'Re-run; expect S03 pass.')
    else:
        findings.add('S03', 'BLOCKER', 'pass', location, f'lines={len(lines)} toc_start={start} entries={len(entries)} h2={len(h2_headings)}', 'The TOC is within the first 100 lines and covers every H2 heading with resolvable anchors.', '', 'Re-run; expect S03 pass.')


def looks_like_path(token: str) -> bool:
    value = token.strip()
    if not value or any(char in value for char in '<>|*?[]$') or any(char in value for char in '\n\t') or ' ' in value:
        return False
    if value.startswith('-') or value.startswith(('http://', 'https://', 'mailto:', '#')):
        return False
    if value.split('/')[0] in CMD_WORDS:
        return False
    return '/' in value or value.endswith(FILE_EXTENSIONS)


def validate_references(markdown_path: Path, skill_root: Path, findings: Findings) -> None:
    text = markdown_path.read_text(encoding='utf-8')
    base = markdown_path.parent
    root = skill_root.resolve()
    blockers: List[str] = []
    majors: List[str] = []
    checked = 0

    def resolve(target: str) -> None:
        nonlocal checked
        cleaned = target.strip()
        if not cleaned or cleaned.startswith('#'):
            return
        if ' ' in cleaned:
            cleaned = cleaned.split()[0]
        cleaned = cleaned.split('#', 1)[0]
        if not cleaned:
            return
        if '..' in cleaned.split('/'):
            blockers.append(target)
            return
        checked += 1
        if cleaned.startswith('/') or cleaned.startswith('~') or re.match(r'^[A-Za-z]:', cleaned):
            blockers.append(target)
            return
        candidate = (base / cleaned).resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            blockers.append(target)
            return
        if candidate.is_dir() or candidate.exists():
            return
        majors.append(target)

    for match in LINK_RE.finditer(text):
        target = match.group(2)
        if target.strip().startswith(('http://', 'https://', 'mailto:')):
            continue
        resolve(target)
    for match in INLINE_CODE_RE.finditer(text):
        token = match.group(1).strip()
        if looks_like_path(token):
            resolve(token)

    location = markdown_path.relative_to(skill_root).as_posix()
    if blockers:
        findings.add('S04', 'BLOCKER', 'fail', location, f'checked={checked} blockers={blockers[:8]}', 'References must stay package-relative and resolvable; escapes and absolute/home paths are not portable.', 'Use package-relative links, remove machine-specific paths, and re-run.', 'Re-run; expect S04 pass.')
    elif majors:
        findings.add('S04', 'MAJOR', 'fail', location, f'checked={checked} unresolved={majors[:8]}', 'Required relative references must resolve within the skill package.', 'Create the referenced file or correct the path, then re-run.', 'Re-run; expect S04 pass.')
    else:
        findings.add('S04', 'BLOCKER', 'pass', location, f'checked={checked}', 'References are package-relative and resolvable.', '', 'Re-run; expect S04 pass.')


def build_fixture(lines: int, with_toc: bool = True, extra_heading: Optional[str] = None, toc_extra: Optional[str] = None) -> str:
    frontmatter = "---\nname: fixture-skill\ndescription: Fixture skill for boundary tests.\nlicense: MIT\n---\n"
    toc = "## Table of Contents\n\n- [Body](#body)\n" if with_toc else ""
    if toc_extra:
        toc = toc.replace("- [Body](#body)\n", "- [Body](#body)\n" + toc_extra)
    heading = "## Body\n\n"
    if extra_heading:
        heading += extra_heading + "\n\n"
    head_lines = frontmatter.splitlines() + toc.splitlines() + heading.splitlines()
    padding_needed = lines - len(head_lines)
    if padding_needed < 0:
        raise ValueError('fixture too small')
    return ''.join(line + '\n' for line in head_lines) + ''.join(f'p{index}\n' for index in range(padding_needed))


def run_boundary_self_tests() -> List[Dict[str, Any]]:
    cases: List[Dict[str, Any]] = []

    def check(name: str, text: str, expected_rule: str, expected_status: str, extra_files: Optional[Dict[str, str]] = None) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / 'fixture-skill'
            root.mkdir()
            (root / 'SKILL.md').write_text(text, encoding='utf-8')
            for relative, content in (extra_files or {}).items():
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding='utf-8')
            report = evaluate_skill(root)
            actual = 'missing'
            for result in report['results']:
                if result['rule'] == expected_rule:
                    actual = result['status']
                    break
            cases.append({'case': name, 'rule': expected_rule, 'expected': expected_status, 'actual': actual, 'pass': actual == expected_status})

    check('good-short', build_fixture(80, with_toc=False), 'S01', 'pass')
    check('toc-100-lines', build_fixture(100, with_toc=True), 'S03', 'not_applicable')
    check('toc-101-lines', build_fixture(101, with_toc=True), 'S03', 'pass')
    check('lines-499', build_fixture(499, with_toc=True), 'S02', 'pass')
    check('lines-500', build_fixture(500, with_toc=True), 'S02', 'pass')
    check('lines-501', build_fixture(501, with_toc=True), 'S02', 'fail')
    check('duplicate-key', '---\nname: fixture-skill\nname: fixture-skill\ndescription: Duplicate key fixture.\n---\n\nBody.\n', 'S01', 'fail')
    check('name-mismatch', '---\nname: wrong-name\ndescription: Name mismatch fixture.\nlicense: MIT\n---\n\nBody.\n', 'S01', 'fail')
    check('broken-ref', '---\nname: fixture-skill\ndescription: Broken reference fixture.\nlicense: MIT\n---\n\nSee `references/missing.md`.\n', 'S04', 'fail')
    check('escape-ref', '---\nname: fixture-skill\ndescription: Escaping reference fixture.\nlicense: MIT\n---\n\nSee `../../etc/passwd`.\n', 'S04', 'fail')
    check('absolute-ref', '---\nname: fixture-skill\ndescription: Absolute reference fixture.\nlicense: MIT\n---\n\nSee `/etc/passwd`.\n', 'S04', 'fail')
    check('toc-missing-entry', build_fixture(101, with_toc=True, extra_heading='## More'), 'S03', 'fail')
    check('toc-unresolved', build_fixture(101, with_toc=True, toc_extra='- [Missing](#missing)\n'), 'S03', 'fail')
    return cases


def add_self_test_result(findings: Findings, cases: List[Dict[str, Any]]) -> None:
    failed = [case for case in cases if not case['pass']]
    findings.add('S05', 'BLOCKER', 'fail' if failed else 'pass', 'self-test', f'cases={len(cases)} failed={len(failed)} details={failed[:6]}', 'Boundary fixtures prove the structural rules and the self-test contract.', 'Fix the failing fixture or rule implementation, then re-run --self-test.', 'Re-run; expect S05 pass.')


def markdown_files(skill_root: Path) -> List[Path]:
    files = [skill_root / 'SKILL.md']
    references = skill_root / 'references'
    if references.is_dir():
        files.extend(sorted(path for path in references.glob('*.md') if path.is_file()))
    return [path for path in files if path.is_file()]


def summarize_results(results: List[Dict[str, Any]]) -> Dict[str, int]:
    summary = {'total': len(results), 'pass': 0, 'fail': 0, 'error': 0, 'warn': 0, 'not_applicable': 0, 'blockers': 0, 'majors': 0, 'minors': 0}
    for result in results:
        status = result['status']
        summary[status] = summary.get(status, 0) + 1
        if status == 'fail':
            if result['severity'] == 'BLOCKER':
                summary['blockers'] += 1
            elif result['severity'] == 'MAJOR':
                summary['majors'] += 1
            elif result['severity'] == 'MINOR':
                summary['minors'] += 1
    return summary


def determine_exit_code(results: List[Dict[str, Any]], strict_major: bool = False) -> int:
    if any(result['status'] == 'error' for result in results):
        return 2
    if any(result['status'] == 'fail' and result['severity'] == 'BLOCKER' for result in results):
        return 1
    if strict_major and any(result['status'] == 'fail' and result['severity'] == 'MAJOR' for result in results):
        return 1
    if any(result['status'] == 'fail' for result in results):
        return 3
    return 0


def _report(skill_root: Path, results: List[Dict[str, Any]]) -> Dict[str, Any]:
    exit_code = determine_exit_code(results)
    return {'schema_version': SCHEMA_VERSION, 'validator_version': VALIDATOR_VERSION, 'root': str(skill_root), 'results': results, 'summary': summarize_results(results), 'ok': exit_code == 0, 'exit_code': exit_code}


def evaluate_skill(skill_root: Path, self_test: bool = False) -> Dict[str, Any]:
    findings = Findings()
    root = skill_root.resolve()
    skill_md = root / 'SKILL.md'
    if not skill_md.is_file():
        findings.add('S01', 'BLOCKER', 'error', str(skill_md), 'missing=SKILL.md', 'A skill package must contain SKILL.md.', 'Add SKILL.md.', 'Re-run; expect S01 pass.')
        return _report(root, findings.items)
    try:
        text = skill_md.read_text(encoding='utf-8')
    except OSError as exc:
        findings.add('S01', 'BLOCKER', 'error', str(skill_md), f'read_error={exc}', 'SKILL.md must be readable.', 'Fix the file permissions/path, then re-run.', 'Re-run; expect S01 pass.')
        return _report(root, findings.items)
    raw, _body, parse_error = split_frontmatter(text)
    frontmatter = None
    if parse_error is None:
        try:
            frontmatter = parse_frontmatter_mapping(raw)
        except (ValueError, yaml.YAMLError) as exc:
            parse_error = str(exc)
    validate_frontmatter(frontmatter, parse_error, root, findings)
    validate_guidance_limits(root, findings)
    for markdown_path in markdown_files(root):
        validate_table_of_contents(markdown_path, root, findings)
        validate_references(markdown_path, root, findings)
    if self_test:
        add_self_test_result(findings, run_boundary_self_tests())
    return _report(root, findings.items)


def format_text_report(report: Dict[str, Any]) -> str:
    lines = [f"Skill structure validator {report['validator_version']} exit={report['exit_code']} summary={report['summary']}"]
    for result in report['results']:
        if result['status'] in ('pass', 'not_applicable'):
            continue
        lines.append(f"[{result['status']}:{result['severity']}] {result['rule']} {result['location']}")
        lines.append(f"  evidence: {result['evidence'][:500]}")
        if result.get('remediation'):
            lines.append(f"  fix: {result['remediation'][:500]}")
        if result.get('verification'):
            lines.append(f"  verify: {result['verification'][:500]}")
    return '\n'.join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description='Validate a skill package SKILL.md and references.')
    parser.add_argument('--skill', required=True, type=Path)
    parser.add_argument('--format', choices=('text', 'json'), default='text')
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--strict-major', action='store_true')
    args = parser.parse_args(argv)
    try:
        report = evaluate_skill(args.skill, self_test=args.self_test)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(json.dumps({'schema_version': SCHEMA_VERSION, 'validator_version': VALIDATOR_VERSION, 'error': f'validator input failed: {exc}', 'exit_code': 2}, indent=2))
        return 2
    if args.format == 'json':
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(format_text_report(report))
    return determine_exit_code(report['results'], args.strict_major)


if __name__ == '__main__':
    raise SystemExit(main())