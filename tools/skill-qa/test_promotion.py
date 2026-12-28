import hashlib
import json
import os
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


def setup(tmp: Path) -> tuple[str, str, str, str]:
    repo = tmp / 'repo'
    (repo / 'skills').mkdir(parents=True)
    git(repo, 'init', '-q')
    revs = []
    for i, desc in enumerate([
        'Demo skill revision A.',
        'Demo skill revision B.',
        'Demo skill revision C.',
        'Demo skill revision D.',
    ], start=1):
        write_skill(repo, desc)
        git(repo, 'add', '-A')
        git(repo, '-c', 'user.name=t', '-c', 'user.email=t@e', 'commit', '-q', '-m', f'rev{i}')
        revs.append(git(repo, 'rev-parse', 'HEAD').strip())
    (repo / 'skills' / 'demo-skill' / '__pycache__').mkdir(exist_ok=True)
    (repo / 'skills' / 'demo-skill' / '__pycache__' / 'junk.pyc').write_bytes(b'PYC')
    run = repo / 'skills' / 'demo-skill' / 'run.sh'
    run.write_text('exit 0\n', encoding='utf-8')
    run.chmod(0o755)
    (repo / 'skills' / 'demo-skill' / 'link.md').symlink_to('SKILL.md')
    git(repo, 'add', '-A')
    git(repo, '-c', 'user.name=t', '-c', 'user.email=t@e', 'commit', '-q', '-m', 'revE')
    revs.append(git(repo, 'rev-parse', 'HEAD').strip())
    return revs[0], revs[1], revs[2], revs[4]


def reset(repo: Path, rev: str) -> None:
    subprocess.run(['git', '-C', str(repo), 'checkout', '--', '.'], check=False)
    subprocess.run(['git', '-C', str(repo), 'clean', '-fdq'], check=False)
    subprocess.run(['git', '-C', str(repo), 'reset', '--hard', rev], check=True)


def manifest_sha(skill: Path, checker: Path, policy: Path) -> str:
    with tempfile.TemporaryDirectory() as td:
        manifest = Path(td) / 'm.json'
        subprocess.run([sys.executable, str(checker), '--skill', str(skill), '--policy', str(policy),
                        '--format', 'json', '--manifest', str(manifest), '--manifest-root', str(manifest.parent)],
                       capture_output=True, text=True)
        return json.loads(manifest.read_text())['manifest_sha256'] if manifest.exists() else ''


def entries(skill: Path, checker: Path, policy: Path) -> list:
    with tempfile.TemporaryDirectory() as td:
        manifest = Path(td) / 'm.json'
        subprocess.run([sys.executable, str(checker), '--skill', str(skill), '--policy', str(policy),
                        '--format', 'json', '--manifest', str(manifest), '--manifest-root', str(manifest.parent)],
                       capture_output=True, text=True)
        data = json.loads(manifest.read_text()) if manifest.exists() else {}
        return data.get('files') or []


def main() -> int:
    results = []

    def check(name: str, passed: bool) -> None:
        results.append((name, bool(passed)))
        print(f"{'PASS' if passed else 'FAIL'} {name}")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        revA, revB, revC, revE = setup(tmp)
        repo = tmp / 'repo'
        skill = repo / 'skills' / 'demo-skill'
        published = tmp / 'published'
        published.mkdir()
        archive = tmp / 'archive'
        releases = tmp / 'published.releases'
        checker = QA / 'check.py'
        policy = QA / 'policy.yaml'

        def active_verdict() -> Path | None:
            link = published / 'demo-skill'
            if link.is_symlink():
                return Path(os.path.realpath(link)).parent / 'demo-skill.verdict.json'
            return None

        def promote(rev: str, extra_env: dict | None = None, verdict_path: Path | None = None,
                            published_path: Path | None = None, checker_path: Path | None = None) -> subprocess.CompletedProcess:
                env = dict(os.environ)
                if extra_env:
                    env.update(extra_env)
                root = published_path or published
                rel = root.parent / (root.name + '.releases')
                v = verdict_path or (rel / rev / 'demo-skill.verdict.json')
                promoter = checker_path.with_name('promote.py') if checker_path else QA / 'promote.py'
                cmd = [sys.executable, str(promoter), '--candidate', str(skill),
                       '--expect-revision', rev, '--published', str(root),
                       '--verdict', str(v), '--releases', str(rel),
                       '--archive', str(archive),
                       '--policy', str(policy), '--policy-root', str(policy.parent)]
                p = subprocess.run(cmd, capture_output=True, text=True, env=env)
                active_verdict()
                return p

        def consistency(rev: str) -> bool:
            v = active_verdict()
            if v is None or not v.exists() or not (published / 'demo-skill').is_symlink():
                return False
            if Path(os.path.realpath(published / 'demo-skill')).parent.parent != releases / rev:
                return False
            data = json.loads(v.read_text())
            active = published / 'demo-skill'
            return (data.get('status') == 'published'
                    and data.get('candidate_revision') == rev
                    and data.get('candidate_manifest_sha256') == manifest_sha(active, checker, policy)
                    and data.get('published_manifest_sha256') == manifest_sha(active, checker, policy))

        def consistency_at(root: Path, rev: str) -> bool:
            link = root / 'demo-skill'
            if not link.is_symlink():
                return False
            target = Path(os.path.realpath(link))
            rel = root.parent / (root.name + '.releases')
            if target.parent.parent != rel / rev:
                return False
            ver = target.parent / 'demo-skill.verdict.json'
            if not ver.is_file():
                return False
            data = json.loads(ver.read_text())
            active = root / 'demo-skill'
            return (data.get('status') == 'published'
                    and data.get('candidate_revision') == rev
                    and data.get('candidate_manifest_sha256') == manifest_sha(active, checker, policy)
                    and data.get('published_manifest_sha256') == manifest_sha(active, checker, policy))

        def one_candidate() -> bool:
            return len([p for p in published.iterdir() if p.name == 'demo-skill']) == 1

        def refusals() -> list:
            d = published / 'demo-skill.refusals'
            return sorted(d.glob('*.json')) if d.exists() else []

        def under_rev(root: Path, name: str, rel: Path, rev: str) -> bool:
            link = root / name
            if not link.is_symlink():
                return False
            return Path(os.path.realpath(link)).parent.parent == rel / rev

        def vrev(root: Path, name: str) -> str | None:
            link = root / name
            if not link.is_symlink():
                return None
            v = Path(os.path.realpath(link)).parent / f'{name}.verdict.json'
            return json.loads(v.read_text())['candidate_revision'] if v.is_file() else None

        reset(repo, revA)
        p = promote(revA)
        check('publish A succeeds', p.returncode == 0)
        check('A active and consistent with its verdict', consistency(revA))
        check('exactly one candidate in the discovery root', one_candidate())

        reset(repo, revB)
        p = promote(revB)
        check('normal A-to-B update succeeds on first attempt', p.returncode == 0)
        check('B active and consistent with its fresh verdict', consistency(revB))
        check('B verdict supersedes A without refusal', 'refused' not in p.stdout)
        check('A archived outside the discovery root',
              any((b / 'demo-skill' / 'SKILL.md').is_file() and (b / 'demo-skill.verdict.json').is_file()
                  for b in (releases / revA).iterdir() if b.is_dir()))
        check('still exactly one candidate after update', one_candidate())

        fresh = tmp / 'fresh'
        fresh.mkdir()
        fresh_releases = tmp / 'fresh.releases'
        fresh_archive = tmp / 'fresh-archive'
        p = subprocess.run(
            [sys.executable, str(QA / 'promote.py'), '--candidate', str(skill), '--expect-revision', revA,
             '--published', str(fresh), '--verdict', str(fresh_releases / revA / 'demo-skill.verdict.json'),
             '--releases', str(fresh_releases), '--archive', str(fresh_archive),
             '--policy', str(policy), '--policy-root', str(policy.parent)],
            capture_output=True, text=True, env={**os.environ, 'SQA_TEST_FAIL_AFTER_STAGE': '1'},
        )
        check('first publication refusal exits 1', p.returncode == 1)
        check('refused first publication leaves no active package', not list(fresh.rglob('SKILL.md')))
        check('refused first publication leaves no verdict', not (fresh_releases / revA / 'demo-skill.verdict.json').exists())
        check('refused first publication stores refusal evidence', bool(list((fresh / 'demo-skill.refusals').glob('*.json'))))
        fresh_evidence_path = json.loads(p.stdout).get('refusal_evidence')
        fresh_evidence = json.loads(Path(fresh_evidence_path).read_text()) if fresh_evidence_path else {}
        check('first publication refusal labelled injected OSError',
              fresh_evidence.get('failure_kind') == 'injected_oserror'
              and fresh_evidence.get('injection') == 'SQA_TEST_FAIL_AFTER_STAGE'
              and fresh_evidence.get('hard_interruption_simulated') is False)

        (skill / 'SKILL.md').write_text((skill / 'SKILL.md').read_text() + '\nTracked.\n', encoding='utf-8')
        before_verdict = active_verdict().read_text()
        p = promote(revB)
        check('tracked change with unchanged HEAD refuses', p.returncode == 1)
        check('refusal preserves active B', consistency(revB))
        check('active verdict unchanged after refusal', active_verdict().read_text() == before_verdict)
        check('refusal evidence stored separately', len(refusals()) >= 1)
        check('refusal evidence is not the active verdict', all(f != active_verdict() for f in refusals()))

        reset(repo, revB)
        (skill / 'untracked.md').write_text('new runtime file\n', encoding='utf-8')
        before_verdict = active_verdict().read_text()
        p = promote(revB)
        check('untracked addition refuses and preserves B', p.returncode == 1 and consistency(revB) and active_verdict().read_text() == before_verdict)

        reset(repo, revB)
        (skill / 'references' / 'a.md').unlink()
        before_verdict = active_verdict().read_text()
        p = promote(revB)
        check('deletion refuses and preserves B', p.returncode == 1 and consistency(revB) and active_verdict().read_text() == before_verdict)

        reset(repo, revB)
        git(repo, 'mv', 'skills/demo-skill/references/a.md', 'skills/demo-skill/references/b.md')
        before_verdict = active_verdict().read_text()
        p = promote(revB)
        check('rename refuses and preserves B', p.returncode == 1 and consistency(revB) and active_verdict().read_text() == before_verdict)

        reset(repo, revB)

        reset(repo, revB)
        p = promote(revB)
        check('repeated attempt after restore succeeds', p.returncode == 0)
        check('B still consistent after repeated attempt', consistency(revB))
        check('earlier refusal evidence retained', len(refusals()) >= 1)

        blocked = tmp / 'blocked'
        blocked.write_text('not a directory', encoding='utf-8')
        before_pkg = manifest_sha(published / 'demo-skill', checker, policy)
        before_verdict = active_verdict().read_text()
        p = promote(revC, verdict_path=blocked / 'verdict.json')
        check('unavailable verdict destination refuses', p.returncode == 1)
        check('unavailable verdict destination leaves active B', consistency(revB))
        check('unavailable destination does not expose C', manifest_sha(published / 'demo-skill', checker, policy) == before_pkg)
        check('unavailable destination leaves verdict B unchanged', active_verdict().read_text() == before_verdict)
        check('no staging residue after refusal', not list(published.glob('.staging-*')))

        reset(repo, revC)
        p = promote(revC, extra_env={'SQA_TEST_FAIL_AFTER_STAGE': '1'})
        check('interrupted activation refuses', p.returncode == 1)
        check('interrupted activation preserves B content and verdict', consistency(revB))
        check('interrupted activation leaves no staging residue', not list(published.glob('.staging-*')))
        refusal_path = json.loads(p.stdout).get('refusal_evidence')
        last_evidence = json.loads(Path(refusal_path).read_text()) if refusal_path else {}
        check('interrupted refusal reported as injected OSError, not hard interruption',
              last_evidence.get('failure_kind') == 'injected_oserror'
              and last_evidence.get('injection') == 'SQA_TEST_FAIL_AFTER_STAGE'
              and last_evidence.get('hard_interruption_simulated') is False)
        p = promote(revC)
        check('retry after interruption succeeds', p.returncode == 0)
        check('C active and consistent after retry', consistency(revC))

        def hard_cmd(rev: str, root: Path, rel: Path) -> list[str]:
            return [sys.executable, str(QA / 'promote.py'), '--candidate', str(skill),
                    '--expect-revision', rev, '--published', str(root),
                    '--verdict', str(rel / rev / 'demo-skill.verdict.json'), '--releases', str(rel),
                    '--archive', str(archive),
                    '--policy', str(policy), '--policy-root', str(policy.parent)]

        def hard_run(rev: str, root: Path, rel: Path, seam: str) -> tuple[int, bool]:
            marker = tmp / f'{seam}.marker'
            if marker.exists():
                marker.unlink()
            p = subprocess.run(hard_cmd(rev, root, rel), capture_output=True, text=True,
                               env={**os.environ, seam: str(marker)})
            return p.returncode, marker.exists()

        reset(repo, revA)
        fresh2 = tmp / 'fresh2'
        fresh2.mkdir()
        rel2 = tmp / 'fresh2.releases'
        rc, marker = hard_run(revA, fresh2, rel2, 'SQA_TEST_STOP_BEFORE_SWAP')
        check('hard stop before first-swap exits 9', rc == 9 and marker)
        check('hard stop before swap leaves no active package', not (fresh2 / 'demo-skill').exists()
              and not (fresh2 / 'demo-skill').is_symlink())
        check('hard stop before swap leaves no active verdict', not (fresh2 / 'demo-skill.verdict.json').exists())
        check('hard stop before swap leaves a complete unreleased release',
              any((bundle / 'demo-skill' / 'SKILL.md').is_file()
                  and (bundle / 'demo-skill.verdict.json').is_file()
                  for bundle in (rel2 / revA).iterdir() if bundle.is_dir()))
        p = subprocess.run(hard_cmd(revA, fresh2, rel2), capture_output=True, text=True)
        check('retry after hard stop before swap publishes A', p.returncode == 0)
        check('retry after hard stop before swap is consistent',
              under_rev(fresh2, 'demo-skill', rel2, revA) and vrev(fresh2, 'demo-skill') == revA)

        reset(repo, revB)
        check('B ready for hard-stop update', promote(revB).returncode == 0 and consistency(revB))
        reset(repo, revE)
        rc, marker = hard_run(revE, published, releases, 'SQA_TEST_STOP_AFTER_SWAP')
        check('hard stop after update swap exits 9', rc == 9 and marker)
        check('hard stop after swap leaves new complete release active',
              (published / 'demo-skill').is_symlink()
              and Path(os.path.realpath(published / 'demo-skill')).parent.parent == releases / revE
              and json.loads(active_verdict().read_text())['candidate_revision'] == revE)

        reset(repo, revA)
        rc, marker = hard_run(revA, published, releases, 'SQA_TEST_STOP_AFTER_SWAP')
        check('hard stop after rollback swap exits 9', rc == 9 and marker)
        check('hard stop after rollback leaves new complete release active',
              (published / 'demo-skill').is_symlink()
              and Path(os.path.realpath(published / 'demo-skill')).parent.parent == releases / revA
              and json.loads(active_verdict().read_text())['candidate_revision'] == revA)

        reset(repo, revC)
        write_skill(repo, 'Demo skill revision F.')
        git(repo, 'add', '-A')
        git(repo, '-c', 'user.name=t', '-c', 'user.email=t@e', 'commit', '-q', '-m', 'revF')
        revF = git(repo, 'rev-parse', 'HEAD').strip()
        p = promote(revF, extra_env={'SQA_TEST_FAIL_AFTER_STAGE': '1'})
        refusal_path = json.loads(p.stdout).get('refusal_evidence')
        refusal = json.loads(Path(refusal_path).read_text()) if refusal_path else {}
        check('handled OSError refusal is separate from hard stop',
              p.returncode == 1 and refusal.get('failure_kind') == 'injected_oserror'
              and refusal.get('injection') == 'SQA_TEST_FAIL_AFTER_STAGE'
              and refusal.get('hard_interruption_simulated') is False)

        try:
            revD = git(repo, 'rev-parse', 'revD').strip()
        except subprocess.CalledProcessError:
            write_skill(repo, 'Demo skill revision D.')
            git(repo, 'add', '-A')
            git(repo, '-c', 'user.name=t', '-c', 'user.email=t@e', 'commit', '-q', '-m', 'revD')
            revD = git(repo, 'rev-parse', 'HEAD').strip()
        wt_c = tmp / 'wt-c'
        wt_d = tmp / 'wt-d'
        subprocess.run(['git', '-C', str(repo), 'worktree', 'add', '-q', str(wt_c), revC], check=True)
        subprocess.run(['git', '-C', str(repo), 'worktree', 'add', '-q', str(wt_d), revD], check=True)
        cand_c = wt_c / 'skills' / 'demo-skill'
        cand_d = wt_d / 'skills' / 'demo-skill'

        def promote_rev(rev: str, candidate: Path) -> subprocess.CompletedProcess:
            rel = published.parent / (published.name + '.releases')
            return subprocess.run(promote_cmd(rev, candidate, published, rel), capture_output=True, text=True)

        def promote_cmd(rev: str, candidate: Path, root: Path, rel: Path) -> list[str]:
            return [sys.executable, str(QA / 'promote.py'), '--candidate', str(candidate),
                    '--expect-revision', rev, '--published', str(root),
                    '--verdict', str(rel / rev / 'demo-skill.verdict.json'), '--releases', str(rel),
                    '--archive', str(archive),
                    '--policy', str(policy), '--policy-root', str(policy.parent)]

        procs = [subprocess.Popen(promote_cmd(revD, cand_d, published, published.parent / (published.name + '.releases')),
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True),
                 subprocess.Popen(promote_cmd(revC, cand_c, published, published.parent / (published.name + '.releases')),
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)]
        for proc in procs:
            proc.wait(timeout=120)
        final = json.loads(active_verdict().read_text()) if active_verdict().exists() else {}
        check('concurrent offers end with one active candidate', one_candidate())
        check('concurrent offers end with consistent content and verdict',
              final.get('status') == 'published'
              and final.get('candidate_manifest_sha256') == manifest_sha(published / 'demo-skill', checker, policy)
              and final.get('candidate_revision') in {revC, revD})

        pub1 = tmp / 'pub1'
        pub2 = tmp / 'pub2'
        pub1.mkdir()
        pub2.mkdir()
        v1 = pub1.parent / 'pub1.releases' / revC / 'demo-skill.verdict.json'
        v2 = pub2.parent / 'pub2.releases' / revD / 'demo-skill.verdict.json'

        def launch(root: Path, ver: Path, arc: Path, cand: Path, rev: str):
            rel = root.parent / (root.name + '.releases')
            return subprocess.Popen(
                [sys.executable, str(QA / 'promote.py'), '--candidate', str(cand), '--expect-revision', rev,
                 '--published', str(root), '--verdict', str(ver), '--releases', str(rel),
                 '--archive', str(arc),
                 '--policy', str(policy), '--policy-root', str(policy.parent)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )

        q1 = launch(pub1, v1, tmp / 'arc1', cand_c, revC)
        q2 = launch(pub2, v2, tmp / 'arc2', cand_d, revD)
        q1.wait(timeout=120)
        q2.wait(timeout=120)
        check('different roots publish concurrently', q1.returncode == 0 and q2.returncode == 0)
        check('root1 matches its own verdict', consistency_at(pub1, revC))
        check('root2 matches its own verdict', consistency_at(pub2, revD))
        check('root1 is C and root2 is D',
              json.loads((Path(os.path.realpath(pub1 / 'demo-skill')).parent / 'demo-skill.verdict.json').read_text())['candidate_revision'] == revC
              and json.loads((Path(os.path.realpath(pub2 / 'demo-skill')).parent / 'demo-skill.verdict.json').read_text())['candidate_revision'] == revD)
        check('different roots do not mix manifests', manifest_sha(pub1 / 'demo-skill', checker, policy)
              != manifest_sha(pub2 / 'demo-skill', checker, policy))

        reset(repo, revE)
        before_entries = entries(skill, checker, policy)
        p = promote(revE)
        check('publish E with runtime artifacts succeeds', p.returncode == 0)
        check('published package has no __pycache__ or .pyc', not any(
            '__pycache__' in str(x) or x.suffix in ('.pyc', '.pyo') for x in (published / 'demo-skill').rglob('*')))
        check('published package manifest equals verified candidate manifest',
              entries(published / 'demo-skill', checker, policy) == before_entries)
        check('executable mode preserved', os.access(published / 'demo-skill' / 'run.sh', os.X_OK))
        check('symlink preserved as a link', (published / 'demo-skill' / 'link.md').is_symlink())
        check('E active and consistent with its verdict', consistency(revE))
        check('exactly one candidate after verified-set promotion', one_candidate())

        data = json.loads(active_verdict().read_text())
        good_verdict = active_verdict().read_text()
        data['candidate_manifest_sha256'] = '0' * 64
        active_verdict().write_text(json.dumps(data), encoding='utf-8')
        before_pkg = manifest_sha(published / 'demo-skill', checker, policy)
        before_verdict = active_verdict().read_text()
        p = promote(revD)
        check('inconsistent active verdict refuses', p.returncode == 1)
        check('inconsistent active attempt preserves package', manifest_sha(published / 'demo-skill', checker, policy) == before_pkg)
        check('inconsistent active attempt preserves verdict', active_verdict().read_text() == before_verdict)
        active_verdict().write_text(good_verdict, encoding='utf-8')
        check('verdict restored after inconsistency test', consistency(revE))

        def fake_checker(mode: str) -> Path:
            fixture = tmp / f'fake-{mode}'
            fixture.mkdir()
            (fixture / 'promote.py').write_bytes((QA / 'promote.py').read_bytes())
            path = fixture / 'check.py'
            body = (
                'import runpy\n'
                f'real = {str(checker)!r}\n'
                'implementation = runpy.run_path(real)\n'
                'scoped_path = implementation["scoped_path"]\n'
                'load_policy = implementation["load_policy"]\n'
                'content_manifest = implementation["content_manifest"]\n'
                'def run_check(*args, **kwargs):\n'
                f'    mode = {mode!r}\n'
                '    if mode == "malformed":\n'
                '        return "not a report"\n'
                '    r = implementation["run_check"](*args, **kwargs)\n'
                '    if mode == "exit2":\n'
                '        r["exit_code"] = 2\n'
                '    elif mode == "missing":\n'
                '        r["results"] = [x for x in r.get("results", []) if x.get("rule") != "SQ-R07"]\n'
                '    return r\n'
            )
            path.write_text(body, encoding='utf-8')
            return path

        for mode in ('exit2', 'missing', 'malformed'):
            p = promote(revE, checker_path=fake_checker(mode))
            check(f'incomplete/malformed checker ({mode}) refuses', p.returncode == 1)
            check(f'incomplete/malformed checker ({mode}) preserves E', consistency(revE))
        check('refusal evidence for incomplete results stored separately', len(refusals()) >= 1)

        reset(repo, revA)
        check('rehearsal publish A', promote(revA).returncode == 0 and consistency(revA) and one_candidate())
        reset(repo, revB)
        check('rehearsal update to B', promote(revB).returncode == 0 and consistency(revB) and one_candidate())
        reset(repo, revA)
        check('rehearsal rollback to A', promote(revA).returncode == 0 and consistency(revA) and one_candidate())
        check('rehearsal rollback archives B outside discovery root',
              any((b / 'demo-skill' / 'SKILL.md').is_file() and (b / 'demo-skill.verdict.json').is_file()
                  for b in (releases / revB).iterdir() if b.is_dir()))
        check('rehearsal archive is outside the discovery root', releases != published and published not in releases.parents)

        def pair_cmd(skill_path: Path, rev: str, root: Path, rel: Path) -> list[str]:
            return [sys.executable, str(QA / 'promote.py'), '--candidate', str(skill_path),
                    '--expect-revision', rev, '--published', str(root),
                    '--verdict', str(rel / rev / f'{skill_path.name}.verdict.json'), '--releases', str(rel),
                    '--archive', str(root.parent / (root.name + '.archive')),
                    '--policy', str(policy), '--policy-root', str(policy.parent)]

        other = repo / 'skills' / 'other-skill'
        other.mkdir(parents=True, exist_ok=True)
        (other / 'SKILL.md').write_text(
            '---\nname: other-skill\ndescription: Other skill.\nlicense: MIT\nplatforms: [linux]\nversion: 0.1.0\nauthor: tester\nmetadata:\n  hermes:\n    tags: [other]\n---\n'
            '## When to Use\n\nOther.\n\n## Do not activate\n\nNot for production.\n',
            encoding='utf-8')
        (other / 'references').mkdir(exist_ok=True)
        (other / 'references' / 'a.md').write_text('# A\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, '-c', 'user.name=t', '-c', 'user.email=t@e', 'commit', '-q', '-m', 'two skills')
        revTwo = git(repo, 'rev-parse', 'HEAD').strip()

        lib = tmp / 'lib'
        lib.mkdir()
        lib_rel = tmp / 'lib.releases'

        def run_pair(skill_path: Path, rev: str) -> subprocess.CompletedProcess:
            return subprocess.run(pair_cmd(skill_path, rev, lib, lib_rel), capture_output=True, text=True)

        def active_of(root: Path, name: str) -> Path | None:
            link = root / name
            return Path(os.path.realpath(link)) if link.is_symlink() else None

        def verdict_of(root: Path, name: str) -> dict | None:
            target = active_of(root, name)
            if target is None:
                return None
            v = target.parent / f'{name}.verdict.json'
            return json.loads(v.read_text()) if v.is_file() else None

        def under_rev(root: Path, name: str, rel: Path, rev: str) -> bool:
            t = active_of(root, name)
            return t is not None and t.parent.parent == rel / rev

        def vrev(root: Path, name: str) -> str | None:
            t = active_of(root, name)
            if t is None:
                return None
            v = t.parent / f'{name}.verdict.json'
            return json.loads(v.read_text())['candidate_revision'] if v.is_file() else None

        reset(repo, revTwo)
        check('publish first skill from shared commit', run_pair(skill, revTwo).returncode == 0)
        check('publish second skill from same commit', run_pair(other, revTwo).returncode == 0)
        check('both links resolve to shared-commit releases',
              under_rev(lib, 'demo-skill', lib_rel, revTwo)
              and under_rev(lib, 'other-skill', lib_rel, revTwo)
              and vrev(lib, 'demo-skill') == revTwo and vrev(lib, 'other-skill') == revTwo)
        check('both verdicts match shared commit',
              (verdict_of(lib, 'demo-skill') or {}).get('candidate_revision') == revTwo
              and (verdict_of(lib, 'other-skill') or {}).get('candidate_revision') == revTwo)

        write_skill(repo, 'Demo skill revision three.')
        git(repo, 'add', '-A')
        git(repo, '-c', 'user.name=t', '-c', 'user.email=t@e', 'commit', '-q', '-m', 'demo three')
        revThree = git(repo, 'rev-parse', 'HEAD').strip()
        reset(repo, revThree)
        check('update first skill from shared commit', run_pair(skill, revThree).returncode == 0)
        check('first skill active at revThree',
              under_rev(lib, 'demo-skill', lib_rel, revThree)
              and vrev(lib, 'demo-skill') == revThree)
        check('second skill preserved at revTwo',
              under_rev(lib, 'other-skill', lib_rel, revTwo)
              and vrev(lib, 'other-skill') == revTwo)

        reset(repo, revTwo)
        check('rollback first skill to shared commit', run_pair(skill, revTwo).returncode == 0)
        check('first skill rolled back to revTwo',
              under_rev(lib, 'demo-skill', lib_rel, revTwo) and vrev(lib, 'demo-skill') == revTwo)
        check('second skill still preserved at revTwo',
              under_rev(lib, 'other-skill', lib_rel, revTwo)
              and vrev(lib, 'other-skill') == revTwo)

        reset(repo, revA)
        lib2 = tmp / 'lib2'
        lib2.mkdir()
        lib2_rel = tmp / 'lib2.releases'

        def run_pair2(rev: str) -> subprocess.CompletedProcess:
            return subprocess.run(pair_cmd(skill, rev, lib2, lib2_rel), capture_output=True, text=True)

        check('publish equal-manifest A', run_pair2(revA).returncode == 0)
        (repo / 'ROOTNOTE').write_text('same skill bytes, new commit\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, '-c', 'user.name=t', '-c', 'user.email=t@e', 'commit', '-q', '-m', 'equal bytes')
        revB2 = git(repo, 'rev-parse', 'HEAD').strip()
        check('publish equal-manifest B2', run_pair2(revB2).returncode == 0)
        check('active is B2 after equal-manifest publish',
              under_rev(lib2, 'demo-skill', lib2_rel, revB2) and vrev(lib2, 'demo-skill') == revB2)
        reset(repo, revA)
        p_equal = run_pair2(revA)
        check('request A with identical manifest succeeds', p_equal.returncode == 0
              and json.loads(p_equal.stdout)['revision'] == revA)
        check('actual pointer is A after identical-manifest request',
              under_rev(lib2, 'demo-skill', lib2_rel, revA) and vrev(lib2, 'demo-skill') == revA)
        check('active verdict is A after identical-manifest request',
              (verdict_of(lib2, 'demo-skill') or {}).get('candidate_revision') == revA)
        p_noop = run_pair2(revA)
        check('A no-op keeps A and reports A', p_noop.returncode == 0
              and json.loads(p_noop.stdout).get('no_op') is True
              and under_rev(lib2, 'demo-skill', lib2_rel, revA)
              and vrev(lib2, 'demo-skill') == revA)

        policy2 = tmp / 'policy2.yaml'
        policy2.write_text(policy.read_text().replace('qa-1.0.0', 'qa-2.0.0'), encoding='utf-8')
        lib3 = tmp / 'lib3'
        lib3.mkdir()
        lib3_rel = tmp / 'lib3.releases'

        def run_policy(rev: str, pol: Path, stop_before_swap: Path | None = None) -> subprocess.CompletedProcess:
            env = dict(os.environ)
            if stop_before_swap is not None:
                env['SQA_TEST_STOP_BEFORE_SWAP'] = str(stop_before_swap)
            return subprocess.run([sys.executable, str(QA / 'promote.py'), '--candidate', str(skill),
                                   '--expect-revision', rev, '--published', str(lib3),
                                   '--verdict', str(lib3_rel / rev / 'demo-skill.verdict.json'),
                                   '--releases', str(lib3_rel), '--archive', str(tmp / 'lib3.archive'),
                                   '--policy', str(pol), '--policy-root', str(pol.parent)],
                                  capture_output=True, text=True, env=env)

        def active3() -> Path | None:
            link = lib3 / 'demo-skill'
            return Path(os.path.realpath(link)) if link.is_symlink() else None

        def verdict3() -> dict | None:
            target = active3()
            if target is None:
                return None
            v = target.parent / 'demo-skill.verdict.json'
            return json.loads(v.read_text()) if v.is_file() else None

        reset(repo, revA)
        check('publish under policy qa-1.0.0', run_policy(revA, policy).returncode == 0)
        initial_target, initial_verdict = active3(), verdict3()
        marker = tmp / 'policy-before-swap'
        interrupted = run_policy(revA, policy2, stop_before_swap=marker)
        check('policy change interrupted before swap exits 9', interrupted.returncode == 9 and marker.is_file())
        check('interrupted policy change preserves the former active bundle and verdict',
              active3() == initial_target and verdict3() == initial_verdict
              and (initial_verdict or {}).get('policy_version') == 'qa-1.0.0')
        p_identity = run_policy(revA, policy2)
        check('changed policy rebuilds fresh evidence, not a stale no-op',
              p_identity.returncode == 0 and json.loads(p_identity.stdout).get('no_op') is not True)
        check('active verdict carries qa-2.0.0', (verdict3() or {}).get('policy_version') == 'qa-2.0.0')
        check('release verdict carries qa-2.0.0', (verdict3() or {}).get('policy_version') == 'qa-2.0.0')
        check('pointer stays at revA with fresh evidence',
              under_rev(lib3, 'demo-skill', lib3_rel, revA) and vrev(lib3, 'demo-skill') == revA)
        p_noop2 = run_policy(revA, policy2)
        check('identical approved inputs allow genuine no-op',
              p_noop2.returncode == 0 and json.loads(p_noop2.stdout).get('no_op') is True
              and (verdict3() or {}).get('policy_version') == 'qa-2.0.0'
              and under_rev(lib3, 'demo-skill', lib3_rel, revA)
              and vrev(lib3, 'demo-skill') == revA)

        same_label = tmp / 'same-label.yaml'
        same_label.write_text(policy2.read_text() + '\n', encoding='utf-8')
        previous_target = active3()
        changed = run_policy(revA, same_label)
        check('changed policy bytes with the same label require a new bundle',
              changed.returncode == 0 and not json.loads(changed.stdout).get('no_op')
              and active3() != previous_target and (verdict3() or {}).get('policy_version') == 'qa-2.0.0'
              and (verdict3() or {}).get('policy_sha256') == hashlib.sha256(same_label.read_bytes()).hexdigest())
        repeated = run_policy(revA, same_label)
        check('identical policy bytes still allow a no-op',
              repeated.returncode == 0 and json.loads(repeated.stdout).get('no_op') is True)

        target = active3()
        active_manifest = target.parent / 'demo-skill.manifest.json'
        active_manifest.write_text('{}\n', encoding='utf-8')
        before_refusal = verdict3()
        refused = run_policy(revA, same_label)
        check('existing mismatched bundle is refused without replacing it',
              refused.returncode == 1 and active3() == target and verdict3() == before_refusal
              and active_manifest.read_text(encoding='utf-8') == '{}\n')

        boundary = tmp / 'checker-boundary'
        boundary.mkdir()
        outside = tmp / 'outside.json'
        outside.write_text('{}\n', encoding='utf-8')
        link = boundary / 'linked.json'
        link.symlink_to(outside)
        checker_command = [sys.executable, str(checker), '--skill', str(skill)]

        def verify_checker(*options: str) -> subprocess.CompletedProcess:
            return subprocess.run([*checker_command, *options], cwd=boundary, capture_output=True, text=True)

        check('revision binding rejects a symbolic revision',
              verify_checker('--expect-revision', 'HEAD').returncode == 1)
        check('policy reads outside the trusted directory are refused',
              verify_checker('--policy', str(policy2)).returncode == 2)
        check('edit manifests outside the working directory are refused',
              verify_checker('--edit-manifest', str(outside)).returncode == 2)
        check('manifest output refuses a symlink outside its directory',
              verify_checker('--manifest', str(link)).returncode == 2 and outside.read_text() == '{}\n')
        new_manifest = boundary / 'new.json'
        check('manifest output creates a scoped file',
              verify_checker('--manifest', str(new_manifest)).returncode == 0 and new_manifest.is_file())
        check('manifest output refuses to overwrite a file',
              verify_checker('--manifest', str(new_manifest)).returncode == 2)

    ok = True
    for name, passed in results:
        if not passed:
            ok = False
    print(f"promotion: {sum(1 for _, p in results if p)}/{len(results)} pass")
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
