import json
import os
import re
import shlex
import sqlite3
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from check_code_comments import additions, source_language

CHECKER = Path(__file__).with_name("check_code_comments.py")


def run_git(root, *args):
    result = subprocess.run(["git", "-C", root, *args], text=True, capture_output=True, timeout=15)
    if result.returncode:
        raise ValueError("Cannot establish Git comparison baseline")
    return result.stdout.strip()


def inspect_git(payload):
    args = payload.get("tool_input") or {}
    command = str(args.get("command") or args.get("code") or "")
    if not re.search(r"\bgit\b[^\n;&|]*?\b(?:commit|push)\b", command):
        return
    if payload.get("tool_name") == "execute_code":
        raise ValueError("Run git commit or push through the verified terminal procedure")
    if re.search(r"[;&|\n\r`$<>]", command):
        raise ValueError("Run git commit or push separately with an explicit workdir")
    words = shlex.split(command)
    root = working_directory(payload)
    if words[:2] == ["git", "-C"] and len(words) >= 4:
        root = str(Path(root) / words[2])
        words = ["git", *words[3:]]
    if len(words) < 2 or words[0] != "git" or words[1] not in ("commit", "push"):
        raise ValueError("Run git commit or push as a standalone command")
    root = run_git(str(root), "rev-parse", "--show-toplevel")
    if words[1] == "commit":
        options = words[2:]
        while options:
            option = options.pop(0)
            if option in ("-m", "--message", "-F", "--file") and options:
                options.pop(0)
            elif option.startswith(("--message=", "--file=")):
                continue
            else:
                raise ValueError("Stage files explicitly; use only a message or message file with git commit")
        try:
            base = run_git(root, "rev-parse", "--verify", "HEAD")
        except ValueError:
            base = subprocess.run(["git", "-C", root, "hash-object", "-t", "tree", "--stdin"],
                                  input="", text=True, capture_output=True, timeout=15, check=True).stdout.strip()
        comparison = ["--base", base, "--target", ":"]
    else:
        try:
            base = run_git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
        except ValueError:
            base = run_git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
        comparison = ["--base", base, "--target", "HEAD"]
    result = subprocess.run([sys.executable, str(CHECKER), "--root", root, *comparison],
                            text=True, capture_output=True, timeout=120)
    if result.returncode:
        raise ValueError("Source policy failed. " + (result.stderr.strip()[:3000] or "Verification unavailable"))


def working_directory(payload):
    extra = payload.get("extra") or {}
    args = payload.get("tool_input") or {}
    if args.get("workdir") or extra.get("cwd"):
        return Path(args.get("workdir") or extra["cwd"])
    home = os.environ.get("HERMES_HOME")
    session_id = payload.get("session_id")
    if home and session_id and payload.get("hook_event_name") == "pre_tool_call":
        state = (Path(home) / "state.db").resolve()
        if state.is_file():
            with sqlite3.connect(state.as_uri() + "?mode=ro", uri=True, timeout=2) as connection:
                row = connection.execute("select cwd from sessions where id = ?", (session_id,)).fetchone()
            if row and row[0]:
                return Path(row[0])
    return Path(payload.get("cwd") or os.getcwd())


def source_path(cwd, path):
    return (cwd / Path(path).expanduser()).resolve()


def read_source(path):
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode):
        raise ValueError(f"{path}: expected a regular source file")
    return path.read_bytes()


def validate_source(path, before, after):
    try:
        violations = additions(str(path), before, after)
    except (SyntaxError, UnicodeError, ValueError) as error:
        raise ValueError(f"{path}: source cannot be checked ({type(error).__name__})") from error
    if violations:
        report = "\n".join(f"{path}:{line}: new {kind}" for kind, line in violations[:20])
        raise ValueError("New code comments or docstrings are prohibited. Put explanations in Markdown.\n" + report)


class PatchPreview:
    def __init__(self, cwd):
        self.cwd = cwd
        self.files = {}

    def read(self, path):
        target = source_path(self.cwd, path)
        return self.files[target] if target in self.files else read_source(target)

    def read_file_raw(self, path):
        raw = self.read(path)
        if raw is None:
            return SimpleNamespace(error="missing file", not_found=True)
        return SimpleNamespace(error=None, content=raw.decode("utf-8"))

    def write_file(self, path, content, pre_content=None):
        target = source_path(self.cwd, path)
        data = content.encode()
        if source_language(str(target)):
            validate_source(target, self.read(path), data)
        self.files[target] = data
        return SimpleNamespace(error=None)

    def move(self, old, new):
        old_path = source_path(self.cwd, old)
        new_path = source_path(self.cwd, new)
        raw = self.read(old)
        if raw is None:
            raise ValueError(f"{old_path}: move source missing")
        if source_language(str(new_path)) and source_language(str(old_path)) != source_language(str(new_path)):
            validate_source(new_path, None, raw)
        self.files[new_path] = raw
        self.files[old_path] = None


def inspect_patch(cwd, patch_body):
    from tools.builtin.files.v4a import OperationType, _apply_update, parse_v4a_patch

    moves = {}
    lines = []
    current_path = None
    for line in patch_body.splitlines():
        if line.startswith("*** Update File: "):
            current_path = line.removeprefix("*** Update File: ").strip()
        elif line.startswith("*** Move to: "):
            if current_path is None:
                raise ValueError("Patch move requires a source file")
            moves[current_path] = line.removeprefix("*** Move to: ").strip()
            continue
        lines.append(line)
    operations, error = parse_v4a_patch("\n".join(lines))
    if error or not operations:
        raise ValueError("Patch cannot be verified: " + (error or "no file operations"))
    preview = PatchPreview(cwd)
    renamed = set(moves) | {operation.file_path for operation in operations if operation.new_path}
    for operation in operations:
        path = operation.file_path
        target = source_path(cwd, path)
        kind = operation.operation
        if kind == OperationType.DELETE:
            preview.files[target] = None
        elif kind == OperationType.ADD:
            data = "\n".join(line.content for hunk in operation.hunks for line in hunk.lines if line.prefix == "+").encode()
            if source_language(str(target)):
                validate_source(target, None, data)
            preview.files[target] = data
        elif kind == OperationType.MOVE:
            preview.move(path, operation.new_path)
        elif source_language(str(target)) or path in renamed:
            result = _apply_update(operation, preview)
            if not result.ok:
                raise ValueError(f"{target}: patch cannot be verified")
        if path in moves:
            preview.move(path, moves[path])


def replaced_source(path, before, args):
    from tools.builtin.files.fuzzy import fuzzy_find_and_replace

    if before is None:
        raise ValueError(f"{path}: cannot verify a replacement in a missing file")
    after, _, _, error = fuzzy_find_and_replace(
        before.decode("utf-8"), args["old_string"], args["new_string"],
        replace_all=args.get("replace_all", False), keep_line_endings=True,
    )
    if error:
        raise ValueError(f"{path}: replacement cannot be verified")
    return after.encode()


def inspect_skill_files(args):
    from tools.skill_manager_tool import _find_skill, _resolve_supporting_file

    staged = {}
    for operation in args.get("operations") or [args]:
        path = operation.get("file_path")
        action = operation.get("action")
        if not path or not source_language(path) or action not in {"write_file", "patch", "remove_file"}:
            continue
        name = operation.get("name") or args.get("name")
        key = (name, path)
        before = None
        if key in staged:
            before = staged[key]
        else:
            match = _find_skill(name) if name else None
            if match:
                target, error = _resolve_supporting_file(Path(match["path"]), path)
                if error:
                    raise ValueError(f"{path}: cannot resolve skill source file")
                before = read_source(target)
        if action == "remove_file":
            staged[key] = None
            continue
        after = (operation["file_content"].encode() if action == "write_file"
                 else replaced_source(path, before, operation))
        validate_source(path, before, after)
        staged[key] = after


def inspect(payload):
    tool = payload.get("tool_name")
    args = payload.get("tool_input") or {}
    if tool in {"terminal", "execute_code", "Bash"}:
        inspect_git(payload)
        return
    if tool == "skill_manage":
        inspect_skill_files(args)
        return
    if tool not in {"write_file", "patch", "apply_patch", "edit_file"}:
        return
    cwd = working_directory(payload)
    patch_body = args.get("patch") or (args.get("command") if tool == "apply_patch" else None)
    if patch_body:
        inspect_patch(cwd, patch_body)
        return
    path = args.get("path") or args.get("file_path")
    if not path:
        raise ValueError("File edit has no path to verify")
    target = source_path(cwd, path)
    if not source_language(str(target)):
        return
    before = read_source(target)
    if tool == "write_file":
        validate_source(target, before, args["content"].encode())
        return
    validate_source(target, before, replaced_source(target, before, args))


def main():
    codex = sys.argv[1:] == ["--codex"]
    try:
        inspect(json.load(sys.stdin))
    except Exception as exc:
        reason = "Code comment guard: " + str(exc)
        if codex:
            print(json.dumps({"decision": "block", "reason": reason}))
        else:
            print(json.dumps({"action": "block", "message": reason}))
        return
    if not codex:
        print(json.dumps({"action": "allow"}))


if __name__ == "__main__":
    main()
