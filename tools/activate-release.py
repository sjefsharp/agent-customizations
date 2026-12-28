import argparse
import fcntl
import hashlib
import os
import re
import stat
import subprocess
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory


def git(repository, *args):
    return subprocess.run(
        ["git", "-C", str(repository), *args],
        capture_output=True, check=True, timeout=30,
    ).stdout


def package_archive(repository, revision, branch):
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Supply the full reviewed Git commit SHA.")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]*", branch):
        raise ValueError("Supply a valid default branch name.")
    git(repository, "merge-base", "--is-ancestor", revision, "refs/remotes/origin/" + branch)
    return git(repository, "archive", "--format=tar", revision)


def manifest(directory):
    entries = {}
    for path in directory.rglob("*"):
        relative = path.relative_to(directory).as_posix()
        if path.is_symlink():
            entries[relative] = ("link", os.readlink(path))
        elif path.is_file():
            entries[relative] = ("file", bool(path.stat().st_mode & stat.S_IXUSR),
                                 hashlib.sha256(path.read_bytes()).hexdigest())
        elif path.is_dir():
            entries[relative] = ("directory",)
        else:
            raise ValueError(f"Unexpected release entry {relative}")
    return entries


def make_read_only(directory):
    for path in sorted(directory.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if not path.is_symlink():
            path.chmod(stat.S_IMODE(path.stat().st_mode) & ~0o222)
    directory.chmod(stat.S_IMODE(directory.stat().st_mode) & ~0o222)


def activate(repository, release_root, revision, branch):
    archive = package_archive(repository, revision, branch)
    release_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    releases = release_root / "releases"
    releases.mkdir(exist_ok=True)
    active = release_root / "current"
    release = releases / revision
    with (release_root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if active.exists() and not active.is_symlink():
            raise ValueError("The activation path must be a symbolic link.")
        with TemporaryDirectory(prefix=".release-", dir=release_root) as stage:
            stage = Path(stage)
            package = stage / "package"
            package.mkdir()
            tar_path = stage / "source.tar"
            tar_path.write_bytes(archive)
            with tarfile.open(tar_path) as packed:
                packed.extractall(package, filter="data")
            for name in ("skills", "hooks"):
                if not (package / name).is_dir():
                    raise ValueError(f"The reviewed revision is missing {name}/.")
            if release.is_symlink() or (release.exists() and not release.is_dir()):
                raise ValueError("The release path is occupied by a non-directory.")
            if release.exists():
                if manifest(release) != manifest(package):
                    raise ValueError("Published release content differs from the reviewed Git tree.")
            else:
                package.rename(release)
            make_read_only(release)
            link = stage / "current"
            link.symlink_to(release)
            os.replace(link, active)
    return active.resolve()


def main():
    parser = argparse.ArgumentParser(description="Activate a reviewed agent customizations revision.")
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--release-root", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--branch", default="main")
    args = parser.parse_args()
    try:
        print(activate(args.repository.resolve(), args.release_root.resolve(), args.revision, args.branch))
    except (OSError, ValueError, tarfile.TarError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Release activation refused: {error}\n")


if __name__ == "__main__":
    main()
