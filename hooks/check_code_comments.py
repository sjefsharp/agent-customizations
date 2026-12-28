import argparse
import ast
import collections
import io
import os
import re
import subprocess
import sys
import tokenize
from pathlib import Path, PurePosixPath

from pygments.lexers import get_lexer_by_name
from pygments.token import Comment, String

LANGUAGES = {
    ".py": "python", ".pyi": "python", ".pyw": "python",
    ".js": "javascript", ".mjs": "javascript", ".ajs": "javascript",
    ".cjs": "javascript", ".jsx": "jsx", ".ts": "typescript",
    ".mts": "typescript", ".cts": "typescript", ".tsx": "tsx",
    ".sh": "bash", ".bash": "bash", ".zsh": "bash", ".fish": "fish",
    ".rb": "ruby", ".go": "go", ".java": "java", ".c": "c", ".h": "c",
    ".cc": "cpp", ".cxx": "cpp", ".cpp": "cpp", ".hh": "cpp", ".hxx": "cpp", ".hpp": "cpp",
    ".rs": "rust", ".cs": "csharp", ".swift": "swift", ".kt": "kotlin", ".kts": "kotlin",
    ".php": "php", ".lua": "lua", ".r": "r", ".dart": "dart", ".scala": "scala",
    ".ps1": "powershell", ".psm1": "powershell",
    ".html": "html", ".htm": "html", ".vue": "vue", ".css": "css",
    ".scss": "scss", ".sass": "sass", ".less": "less", ".sql": "sql",
    ".yaml": "yaml", ".yml": "yaml", ".toml": "toml", ".jsonc": "json",
    ".tf": "terraform", ".hcl": "terraform", ".mk": "make", ".dockerfile": "docker",
}
SOURCE_NAMES = {"dockerfile": "docker", "containerfile": "docker", "makefile": "make",
                "gemfile": "ruby", "rakefile": "ruby", "jenkinsfile": "groovy",
                ".bashrc": "bash", ".zshrc": "bash"}

WORK_REFERENCE = re.compile(r"(?:^|[_.-])(?:issue|pr|pull[_-]?request|ticket|task|regression)[_-]?\d+(?=[_.-]|$)", re.I)


def transient_name(name):
    return bool(WORK_REFERENCE.search(name) or re.fullmatch(r"(?:test[_-])?\d+", name, re.I))


EXCLUDED = {".git", "node_modules", "vendor", "vendored", "third_party", "third-party", "dist", "build", "generated", "__pycache__", ".venv", "venv"}


def git(root, *args, missing=False):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=30)
    if result.returncode:
        if missing:
            return b""
        raise RuntimeError(result.stderr.decode("utf-8", "replace").strip())
    return result.stdout


def exact_revision(revision):
    if revision == "HEAD" or re.fullmatch(r"[a-f0-9]{40}", revision):
        return revision
    raise ValueError("Use HEAD or a full Git commit SHA for the comparison.")


def source_language(path):
    parts = PurePosixPath(path)
    return LANGUAGES.get(parts.suffix.lower()) or SOURCE_NAMES.get(parts.name.lower())


def source_comments(path, content):
    language = source_language(path)
    if not language:
        return []
    found = []
    if language == "python":
        encoding, _ = tokenize.detect_encoding(io.BytesIO(content).readline)
        text = content.decode(encoding)
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type == tokenize.COMMENT and not (token.start[0] == 1 and token.string.startswith("#!")):
                found.append(("comment", token.string, token.start[0]))
        tree = ast.parse(text, filename=path)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                if ast.get_docstring(node, clean=False) is not None:
                    value = node.body[0]
                    found.append(("docstring", ast.get_docstring(node, clean=False), value.lineno))
    else:
        text = content.decode("utf-8-sig")
        if not text.endswith("\n"):
            text += "\n"
        lexer = get_lexer_by_name(language, stripnl=False, ensurenl=False)
        for offset, kind, value in lexer.get_tokens_unprocessed(text):
            if kind in Comment.Hashbang or kind in Comment.Preproc or kind in Comment.PreprocFile:
                continue
            if kind in Comment or kind in String.Doc:
                line = text.count("\n", 0, offset) + 1
                found.append(("comment", value, line))
    return found


def additions(path, before, after):
    old = collections.Counter((kind, value) for kind, value, _ in source_comments(path, before)) if before else collections.Counter()
    result = []
    for kind, value, line in source_comments(path, after):
        key = (kind, value)
        if old[key]:
            old[key] -= 1
        else:
            result.append((kind, line))
    return result


def changed_sources(root, base, target, all_files):
    if all_files:
        for path in git(root, "ls-files", "-z").split(b"\0"):
            if path:
                yield path, path
        return
    args = ["diff", "--name-status", "-z", "--find-renames", "--diff-filter=AMR"]
    if target == ":":
        args += ["--cached", "--end-of-options", base]
    else:
        args += ["--end-of-options", base, target]
    fields = iter(git(root, *args, "--").rstrip(b"\0").split(b"\0"))
    for status in fields:
        if not status:
            break
        original = next(fields)
        path = next(fields) if status.startswith(b"R") else original
        yield original, path


def check(root, base, target, all_files=False):
    root = Path(root).resolve(strict=True)
    base = exact_revision(base)
    if target != ":":
        target = exact_revision(target)
    errors = []
    for original, raw in changed_sources(root, base, target, all_files):
        path = raw.decode("utf-8", "surrogateescape")
        parts = PurePosixPath(path)
        if not source_language(path) or EXCLUDED.intersection(parts.parts):
            continue
        if all_files:
            source = (root / path).resolve()
            if not source.is_relative_to(root):
                errors.append(f"{path}: source path is outside the checkout")
                continue
            try:
                after = source.read_bytes()
            except FileNotFoundError:
                continue
            before = b""
        else:
            old_path = original.decode("utf-8", "surrogateescape")
            before = git(root, "show", "--end-of-options", f"{base}:{old_path}", missing=True)
            after = git(root, "show", "--end-of-options", f":{path}" if target == ":" else f"{target}:{path}")
        if transient_name(parts.stem) and (all_files or not before):
            errors.append(f"{path}: name refers to transient work; use the domain or behavior")
        try:
            errors.extend(f"{path}:{line}: {kind}" for kind, line in additions(path, before, after))
            if source_language(path) == "python":
                def functions(data):
                    return {n.name for n in ast.walk(ast.parse(data)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
                for name in sorted(functions(after) - (functions(before) if before else set())):
                    if transient_name(name):
                        errors.append(f"{path}: identifier {name} refers to transient work")
        except (SyntaxError, UnicodeError, tokenize.TokenError, ValueError) as exc:
            errors.append(f"{path}: unable to verify source ({type(exc).__name__})")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--target", default=":")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    try:
        errors = check(args.root, args.base, args.target, args.all)
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Code comment verification failed: {exc}", file=sys.stderr)
        return 2
    for error in errors:
        print(error, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
