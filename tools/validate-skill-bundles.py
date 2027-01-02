import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml
from skills_ref import SkillError, read_properties


SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SUPPORT_DIRECTORIES = {"references", "templates", "assets", "scripts"}
DEPENDENCY_DIRECTORIES = {"venv", "node_modules", "site-packages", "__pycache__"}


class BundleLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node)
            if not isinstance(key, str) or key in seen:
                raise yaml.YAMLError(f"Invalid or duplicate bundle key {key!r} at {key_node.start_mark}")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def skill_catalog(skills_root):
    by_name = defaultdict(list)
    paths = set()
    for directory, children, files in os.walk(skills_root):
        is_package = "SKILL.md" in files
        excluded = DEPENDENCY_DIRECTORIES | (SUPPORT_DIRECTORIES if is_package else set())
        children[:] = [name for name in children if not name.startswith(".") and name not in excluded]
        if is_package:
            package = Path(directory)
            identifier = package.relative_to(skills_root).as_posix()
            by_name[read_properties(package).name].append(identifier)
            paths.add(identifier)
    return by_name, paths


def validate_references(file, references, by_name, paths):
    if not isinstance(references, list) or not references or any(
        not isinstance(value, str) or not value.strip() for value in references
    ):
        yield f"{file}: skills must be a non-empty list of skill identifiers."
        return
    seen = set()
    for reference in (value.strip() for value in references):
        matches = [reference] if "/" in reference and reference in paths else by_name.get(reference, [])
        if len(matches) > 1:
            yield f"{file}: {reference!r} matches multiple skills; use a package path."
        elif not matches:
            yield f"{file}: skill {reference!r} is missing from the repository."
        elif matches[0] in seen:
            yield f"{file}: {reference!r} repeats the skill package {matches[0]!r}."
        else:
            seen.add(matches[0])


def validate_bundles(repository):
    by_name, paths = skill_catalog(repository / "skills")
    reserved = set((repository / "tools/hermes-reserved-commands.txt").read_text(encoding="utf-8").splitlines())
    bundle_dir = repository / "skill-bundles"
    files = sorted(path for path in bundle_dir.iterdir() if path.suffix in {".yaml", ".yml"})
    slugs = Counter(path.stem for path in files)
    for path in files:
        try:
            data = yaml.load(path.read_text(encoding="utf-8-sig"), Loader=BundleLoader)
        except yaml.YAMLError as exc:
            yield f"{path.name}: {exc}"
            continue
        if not isinstance(data, dict):
            yield f"{path.name}: expected a YAML mapping."
            continue
        if not SLUG.fullmatch(path.stem) or data.get("name", path.stem) != path.stem:
            yield f"{path.name}: the bundle name and filename must use the same slash slug."
        if slugs[path.stem] > 1 or path.stem in by_name or path.stem in reserved:
            yield f"{path.name}: the bundle command collides with an existing or reserved slash command."
        yield from validate_references(path.name, data.get("skills"), by_name, paths)


def main():
    repository = Path(__file__).resolve().parents[1]
    try:
        issues = list(validate_bundles(repository))
    except (OSError, SkillError, yaml.YAMLError) as exc:
        print(f"Cannot validate skill bundles: {exc}", file=sys.stderr)
        return 1
    for issue in issues:
        print(issue, file=sys.stderr)
    if issues:
        return 1
    print("Hermes skill bundles resolve to repository skills.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
