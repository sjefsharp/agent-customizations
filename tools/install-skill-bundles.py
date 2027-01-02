import argparse
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml


MANIFEST = ".agent-customizations.json"
ALIASES = ".agent-customizations-aliases.json"
PENDING = "$pending"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def digest(content):
    return hashlib.sha256(content).hexdigest()


def sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def atomic_write(path, content):
    handle = NamedTemporaryFile(dir=path.parent, delete=False)
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
        sync_directory(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


def installed_content(path):
    if path.is_symlink():
        raise ValueError(f"Replace the symbolic link at {path} before installing bundles.")
    return path.read_bytes() if path.exists() else None


def write_manifest(path, content):
    encoded = (json.dumps(content, sort_keys=True) + "\n").encode()
    if installed_content(path) != encoded:
        atomic_write(path, encoded)


def read_manifest(path):
    content = installed_content(path)
    return json.loads(content) if content else {}


def ownership(path, lookup, *, settle=False):
    entries = read_manifest(path)
    if pending := entries.pop(PENDING, None):
        name, before, after = pending
        actual = lookup(name)
        if actual == after:
            if after is None:
                entries.pop(name, None)
            else:
                entries[name] = after
        elif actual != before:
            raise ValueError(f"Profile artifact {name} changed during a previous installation in {path.parent}.")
        if settle:
            write_manifest(path, entries)
    return entries


def bundle_digest(directory, name):
    if Path(name).name != name or Path(name).suffix not in {".yaml", ".yml"}:
        raise ValueError(f"Invalid managed bundle filename in {directory}.")
    content = installed_content(directory / name)
    return digest(content) if content is not None else None


def bundle_files(directory):
    return sorted(path for path in directory.iterdir() if path.suffix in {".yaml", ".yml"})


def bundle_slug(path, bundle):
    name = str(bundle.get("name") or path.stem).strip().lower().replace(" ", "-").replace("_", "-")
    return re.sub(r"-{2,}", "-", re.sub(r"[^\w-]", "", name)).strip("-")


def bundle_plan(source, profile):
    destination = profile / "skill-bundles"
    if not profile.is_dir() or destination.is_symlink():
        raise ValueError(f"Expected a Hermes profile and a profile-owned bundle directory at {destination}.")
    previous = ownership(destination / MANIFEST, lambda name: bundle_digest(destination, name))
    files = {path.name: path.read_bytes() for path in bundle_files(source)}
    current = {name: digest(content) for name, content in files.items()}
    managed_slugs = {Path(name).stem for name in current}
    changes = {}
    for name in sorted(current.keys() | previous.keys()):
        if Path(name).name != name or Path(name).suffix not in {".yaml", ".yml"}:
            raise ValueError(f"Invalid managed bundle filename in {destination}.")
        path = destination / name
        existing = installed_content(path)
        desired = files.get(name)
        if existing == desired:
            continue
        if existing is not None and digest(existing) != previous.get(name):
            raise ValueError(f"Profile already has a locally managed bundle at {path}.")
        changes[path] = (existing, desired)
    if destination.exists():
        for path in bundle_files(destination):
            if path.name in current or (path in changes and changes[path][1] is None):
                continue
            try:
                local = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
            except yaml.YAMLError:
                continue
            if isinstance(local, dict) and local.get("skills") and bundle_slug(path, local) in managed_slugs:
                raise ValueError(f"Profile bundle at {path} uses a managed slash name.")
    return current, changes


def apply_bundle_plan(profile, plan):
    current, changes = plan
    destination = profile / "skill-bundles"
    destination.mkdir(exist_ok=True)
    sync_directory(profile)
    manifest_path = destination / MANIFEST

    def lookup(name):
        return bundle_digest(destination, name)

    owned = ownership(manifest_path, lookup, settle=True)
    for path, (existing, content) in changes.items():
        if installed_content(path) != existing:
            raise ValueError(f"Profile bundle changed during installation at {path}.")
        before = digest(existing) if existing is not None else None
        write_manifest(manifest_path, {**owned, PENDING: [path.name, before, current.get(path.name)]})
        if content is None:
            path.unlink(missing_ok=True)
            sync_directory(destination)
        else:
            atomic_write(path, content)
        owned = ownership(manifest_path, lookup, settle=True)
    write_manifest(manifest_path, {name: checksum for name, checksum in owned.items() if name in current})
    return len(current)


def bundle_alias(path):
    bundle = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    skills = bundle["skills"]
    if len(skills) > 5 or any(not SLUG.fullmatch(skill.strip()) for skill in skills):
        raise ValueError(f"Gateway alias requires up to five bare skill names: {path.name}.")
    target = " ".join(f"/{skill.strip()}" for skill in skills)
    if instruction := str(bundle.get("instruction") or "").strip():
        target += f" {instruction}"
    return {"type": "alias", "target": target}


def quick_commands(profile, protected=()):
    config_path = profile / "config.yaml"
    data = yaml.safe_load(config_path.read_text(encoding="utf-8-sig")) if config_path.exists() else None
    if data is None:
        return {}
    if not isinstance(data, dict) or not isinstance(data.get("quick_commands", {}), dict):
        raise ValueError(f"Expected a quick_commands mapping in {config_path}.")
    for name in protected:
        if f"quick_commands.{name}" in data:
            raise ValueError(f"Literal quick_commands.{name} shadows the nested quick command in {config_path}.")
    return data.get("quick_commands", {})


def alias_plan(profile, aliases):
    previous = ownership(profile / "skill-bundles" / ALIASES, lambda name: quick_commands(profile, (name,)).get(name))
    names = aliases.keys() | previous.keys()
    if not names:
        return {}
    commands = quick_commands(profile, names)
    for name in commands:
        if isinstance(name, str) and name not in aliases and name.strip().lstrip("/").lower().replace("_", "-") in aliases:
            raise ValueError(f"Profile quick command /{name} uses a managed slash name in {profile}.")
    changes = {}
    for name in sorted(names):
        if not SLUG.fullmatch(name):
            raise ValueError(f"Invalid managed quick command name in {profile}.")
        if name in commands and commands[name] != aliases.get(name) and commands[name] != previous.get(name):
            raise ValueError(f"Profile already has a locally managed quick command /{name} in {profile}.")
        if commands.get(name) != aliases.get(name):
            changes[name] = (commands.get(name), aliases.get(name))
    return changes


def apply_alias_plan(profile, aliases, changes, lock_fd=None):
    manifest_path = profile / "skill-bundles" / ALIASES
    if not aliases and not changes and not manifest_path.exists():
        return
    selector = profile.name if profile.parent.name == "profiles" else "default"
    environment = {**os.environ, "HERMES_HOME": str(profile)}
    inherited_locks = () if lock_fd is None else (lock_fd,)

    def lookup(name):
        return quick_commands(profile, (name,)).get(name)

    owned = ownership(manifest_path, lookup, settle=True)
    for name, (existing, target) in changes.items():
        if lookup(name) != existing:
            raise ValueError(f"Profile quick command /{name} changed during installation in {profile}.")
        key = f"quick_commands.{name}"
        action = ["set", key, json.dumps(target)] if target is not None else ["unset", key]
        write_manifest(manifest_path, {**owned, PENDING: [name, existing, target]})
        try:
            subprocess.run(["hermes", "-p", selector, "config", *action], check=True, env=environment,
                           timeout=30, pass_fds=inherited_locks)
        finally:
            sync_directory((profile / "config.yaml").resolve().parent)
            owned = ownership(manifest_path, lookup, settle=True)
        if lookup(name) != target:
            raise ValueError(f"Hermes did not update quick command /{name} in {profile}.")
    write_manifest(manifest_path, {name: entry for name, entry in owned.items() if name in aliases})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile-dir", action="append", type=Path, required=True)
    parser.add_argument("--gateway-aliases", action="store_true")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "skill-bundles"
    try:
        aliases = {path.stem: bundle_alias(path) for path in bundle_files(source)} if args.gateway_aliases else {}
        profiles = dict.fromkeys(path.expanduser().resolve(strict=True) for path in args.profile_dir)
        with ExitStack() as locks:
            plans = []
            for profile in profiles:
                if profile.parent.name == "profiles" and (profile.name != profile.name.lower() or profile.name == "default"):
                    raise ValueError(f"Expected a canonical named Hermes profile at {profile}.")
                lock_path = profile / ".agent-customizations-bundles.lock"
                descriptor = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
                lock = locks.enter_context(os.fdopen(descriptor, "r+"))
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as exc:
                    raise ValueError(f"A bundle installation is already running in {profile}.") from exc
                plans.append((profile, descriptor, bundle_plan(source, profile), alias_plan(profile, aliases)))
            for profile, descriptor, bundles, alias_changes in plans:
                count = apply_bundle_plan(profile, bundles)
                apply_alias_plan(profile, aliases, alias_changes, descriptor)
                print(f"Installed {count} versioned Hermes bundles in {profile / 'skill-bundles'}.")
    except (OSError, ValueError, subprocess.SubprocessError, yaml.YAMLError) as exc:
        print(f"Cannot install skill bundles: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
