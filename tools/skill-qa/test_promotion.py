import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

QA = Path(__file__).resolve().parent


def git(repo: Path, *args: str) -> str:
    return subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True, check=True).stdout


def write_skill(root: Path, description: str) -> None:
    skill = root / 'skills' / 'demo-skill'
    skill.mkdir(parents=True, exist_ok=True)
    (skill / 'SKILL.md').write_text(
        '---\nname: demo-skill\n'
        f'description: {description}\n'
        'license: MIT\nplatforms: [linux]\nversion: 0.1.0\nauthor: tester\n'
        'metadata:\n  hermes:\n    tags: [demo]\n---\n'
        '## When to Use\n\nUse for tests.\n\n## Do not activate\n\nNot for production.\n',
        encoding='utf-8',
    )
    (skill / 'references').mkdir(exist_ok=True)
    (skill / 'references' / 'a.md').write_text('# A\n', encoding='utf-8')


def setup(tmp: Path) -> tuple[str, str]:
    repo = tmp / 'repo'
    (repo / 'skills').mkdir(parents=True)
    write_skill(repo, 'Demo skill for promotion tests.')
    git(repo, 'init', '-q')
    git(repo, 'add', '-A')
    git(repo, '-c', 'user.name=t', '-c', 'user.email=t@e', 'commit', '-q', '-m', 'rev0')
    rev0 = git(repo, 'rev-parse', 'HEAD').strip()
    write_skill(repo, 'Demo skill for promotion tests, revision one.')
    git(repo, 'add', '-A')
    git(repo, '-c', 'user.name=t', '-c', 'user.email=t@e', 'commit', '-q', '-m', 'rev1')
    rev1 = git(repo, 'rev-parse', 'HEAD').strip()
    return rev0, rev1


def reset(repo: Path, rev: str) -> None:
    subprocess.run(['git', '-C', str(repo), 'checkout', '--', '.'], check=False)
    subprocess.run(['git', '-C', str(repo), 'clean', '-fdq'], check=False)
    subprocess.run(['git', '-C', str(repo), 'reset', '--hard', rev], check=True)


def manifest(skill: Path) -> str:
    return subprocess.run(['sha256sum', str(skill / 'SKILL.md')], capture_output=True, text=True).stdout.split()[0]


def main() -> int:
    results = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        rev0, rev1 = setup(tmp)
        published = tmp / 'published'
        published.mkdir()
        verdict = tmp / 'verdict.json'
        checker = QA / 'check.py'
        policy = QA / 'policy.yaml'

        def promote():
            return subprocess.run(
                [sys.executable, str(QA / 'promote.py'), '--candidate', str(tmp / 'repo' / 'skills' / 'demo-skill'),
                 '--expect-revision', rev1, '--published', str(published), '--verdict', str(verdict),
                 '--checker', str(checker), '--policy', str(policy)],
                capture_output=True, text=True,
            )

        clean = promote()
        results.append(('clean exact-revision promotion succeeds', clean.returncode == 0))
        published_hash = manifest(published / 'demo-skill') if (published / 'demo-skill' / 'SKILL.md').exists() else ''
        verdict_data = json.loads(verdict.read_text()) if verdict.exists() else {}
        results.append(('verdict bound to rev1 and published', verdict_data.get('status') == 'published' and verdict_data.get('candidate_revision') == rev1))

        def refused(name: str) -> None:
            before = manifest(published / 'demo-skill') if (published / 'demo-skill' / 'SKILL.md').exists() else ''
            p = promote()
            after = manifest(published / 'demo-skill') if (published / 'demo-skill' / 'SKILL.md').exists() else ''
            results.append((f'{name} refuses', p.returncode == 1))
            results.append((f'{name} leaves published revision in place', before == after and before != ''))

        reset(tmp / 'repo', rev1)
        (tmp / 'repo' / 'skills' / 'demo-skill' / 'SKILL.md').write_text(
            (tmp / 'repo' / 'skills' / 'demo-skill' / 'SKILL.md').read_text() + '\nTracked change.\n', encoding='utf-8')
        refused('tracked change with unchanged HEAD')

        reset(tmp / 'repo', rev1)
        (tmp / 'repo' / 'skills' / 'demo-skill' / 'untracked.md').write_text('# new\n', encoding='utf-8')
        refused('untracked addition')

        reset(tmp / 'repo', rev1)
        (tmp / 'repo' / 'skills' / 'demo-skill' / 'references' / 'a.md').unlink()
        refused('deletion')

        reset(tmp / 'repo', rev1)
        git(tmp / 'repo', 'mv', 'skills/demo-skill/references/a.md', 'skills/demo-skill/references/b.md')
        refused('rename')

        reset(tmp / 'repo', rev1)
        stale = {'schema_version': 'sqa-promote/1', 'status': 'published', 'candidate_revision': rev0}
        verdict.write_text(json.dumps(stale), encoding='utf-8')
        before = manifest(published / 'demo-skill') if (published / 'demo-skill' / 'SKILL.md').exists() else ''
        p = promote()
        after = manifest(published / 'demo-skill') if (published / 'demo-skill' / 'SKILL.md').exists() else ''
        results.append(('stale verdict for another revision refuses', p.returncode == 1))
        results.append(('stale verdict leaves published revision in place', before == after and before != ''))

        reset(tmp / 'repo', rev1)
        good = promote()
        results.append(('clean promotion succeeds after refusals', good.returncode == 0))
        results.append(('published content revalidated with same manifest',
                        json.loads(verdict.read_text()).get('published_manifest_sha256') == json.loads(verdict.read_text()).get('candidate_manifest_sha256')))

    ok = True
    for name, passed in results:
        print(f"{'PASS' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"promotion: {sum(1 for _, p in results if p)}/{len(results)} pass")
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())