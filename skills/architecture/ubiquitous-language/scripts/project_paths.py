from pathlib import Path


def project_path(path: Path, root: Path | None = None) -> Path:
    base = Path.cwd().resolve() if root is None else root.resolve()
    target = (base / path).resolve()
    if not target.is_relative_to(base):
        raise ValueError("path must stay inside the project directory")
    return target


def read_yaml(path: Path) -> str:
    target = project_path(path)
    if target.suffix.lower() not in {".yaml", ".yml"} or not target.is_file():
        raise ValueError("expected a regular project YAML file")
    return target.read_text(encoding="utf-8")
