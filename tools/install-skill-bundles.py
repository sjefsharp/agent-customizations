import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml


MANIFEST = ".agent-customizations.json"
ALIASES = ".agent-customizations-aliases.json"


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


def bundle_alias(path):
    bundle = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    skills = bundle["skills"]
    if len(skills) > 5 or any("/" in skill.strip() for skill in skills):
        raise ValueError(f"Gateway alias requires up to five bare skill names: {path.name}.")
    target = " ".join(f"/{skill.strip()}" for skill in skills)
    if instruction := bundle.get("instruction", "").strip():
        target += f" {instruction}"
    return {"type": "alias", "target": target}


def install_gateway_aliases(source, profile):
    aliases = {path.stem: bundle_alias(path) for path in sorted(source.iterdir()) if path.suffix in {".yaml", ".yml"}}
    manifest_path = profile / "skill-bundles" / ALIASES
    saved = installed_content(manifest_path)
    previous = json.loads(saved) if saved else {}
    environment = {**os.environ, "HERMES_HOME": str(profile.resolve())}
    result = subprocess.run(["hermes", "config", "get", "quick_commands", "--json"],
                            capture_output=True, text=True, check=True, env=environment, timeout=30)
    commands = json.loads(result.stdout)
    for name, alias in aliases.items():
        if name in commands and commands[name] != alias and commands[name] != previous.get(name):
            raise ValueError(f"Profile already has a locally managed quick command /{name} in {profile}.")
    merged = {**commands, **aliases}
    if merged != commands:
        subprocess.run(["hermes", "config", "set", "quick_commands", json.dumps(merged)],
                       check=True, env=environment, timeout=30)
    atomic_write(manifest_path, (json.dumps({**previous, **aliases}, sort_keys=True) + "\n").encode())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile-dir", action="append", type=Path, required=True)
    parser.add_argument("--gateway-aliases", action="store_true")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "skill-bundles"
    try:
        for profile in args.profile_dir:
            directory = profile.expanduser()
            count = install_bundles(source, directory)
            if args.gateway_aliases:
                install_gateway_aliases(source, directory)
            print(f"Installed {count} versioned Hermes bundles in {directory / 'skill-bundles'}.")
    except (OSError, ValueError, subprocess.SubprocessError, yaml.YAMLError) as exc:
        print(f"Cannot install skill bundles: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
