import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile


MANIFEST = ".agent-customizations.json"


def digest(content):
    return hashlib.sha256(content).hexdigest()


def atomic_write(path, content):
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def installed_content(path):
    if path.is_symlink():
        raise ValueError(f"Replace the symbolic link at {path} before installing bundles.")
    return path.read_bytes() if path.exists() else None


def install_bundles(source, profile):
    destination = profile / "skill-bundles"
    if not profile.is_dir() or destination.is_symlink():
        raise ValueError(f"Expected a Hermes profile and a profile-owned bundle directory at {destination}.")
    destination.mkdir(exist_ok=True)
    manifest_path = destination / MANIFEST
    recorded = installed_content(manifest_path)
    previous = json.loads(recorded) if recorded else {}
    files = {path.name: path.read_bytes() for path in sorted(source.iterdir()) if path.suffix in {".yaml", ".yml"}}
    current = {name: digest(content) for name, content in files.items()}
    replaced = {}
    for name, content in files.items():
        path = destination / name
        existing = installed_content(path)
        if existing == content:
            continue
        if existing is not None and digest(existing) != previous.get(name):
            raise ValueError(f"Profile already has a locally managed bundle at {path}.")
        replaced[path] = content
    for path, content in replaced.items():
        atomic_write(path, content)
        previous[path.name] = current[path.name]
        atomic_write(manifest_path, (json.dumps(previous, sort_keys=True) + "\n").encode())
    merged = {**previous, **current}
    if not recorded or merged != json.loads(recorded):
        atomic_write(manifest_path, (json.dumps(merged, sort_keys=True) + "\n").encode())
    return len(files)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile-dir", action="append", type=Path, required=True)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "skill-bundles"
    try:
        for profile in args.profile_dir:
            directory = profile.expanduser()
            count = install_bundles(source, directory)
            print(f"Installed {count} versioned Hermes bundles in {directory / 'skill-bundles'}.")
    except (OSError, ValueError) as exc:
        print(f"Cannot install skill bundles: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
