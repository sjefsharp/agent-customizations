import re
import sys
from collections import Counter
from pathlib import Path

import yaml
from skills_ref import SkillError, read_properties


SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def validate_bundles(repository):
    skills_root = repository / "skills"
    packages = [manifest.parent for manifest in sorted(skills_root.rglob("SKILL.md"))]
    names = Counter(read_properties(package).name for package in packages)
    paths = {package.relative_to(skills_root).as_posix() for package in packages}
    bundle_dir = repository / "skill-bundles"
    files = sorted(path for path in bundle_dir.iterdir() if path.suffix in {".yaml", ".yml"})
    slugs = Counter(path.stem for path in files)
    for path in files:
        data = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            yield f"{path.name}: expected a YAML mapping."
            continue
        if not SLUG.fullmatch(path.stem) or data.get("name", path.stem) != path.stem:
            yield f"{path.name}: the bundle name and filename must use the same slash slug."
        if slugs[path.stem] > 1 or path.stem in names:
            yield f"{path.name}: the bundle command collides with another bundle or skill."
        references = data.get("skills")
        if not isinstance(references, list) or not references or any(
            not isinstance(value, str) or not value.strip() for value in references
        ):
            yield f"{path.name}: skills must be a non-empty list of skill identifiers."
            continue
        references = [value.strip() for value in references]
        if len(set(references)) != len(references):
            yield f"{path.name}: skills contains duplicate identifiers."
        for reference in references:
            if "/" in reference and reference in paths:
                continue
            if names[reference] > 1:
                yield f"{path.name}: {reference!r} matches multiple skills; use a package path."
            elif not names[reference]:
                yield f"{path.name}: skill {reference!r} is missing from the repository."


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
