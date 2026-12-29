import json
import re
import shlex
import stat
import subprocess
import sys
from pathlib import Path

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
    root = args.get("workdir")
    if words[:2] == ["git", "-C"] and len(words) >= 4:
        location = Path(words[2]).expanduser()
        if not location.is_absolute():
            location = absolute_path(root, "Git writes require an explicit absolute workdir") / location
        root = location
        words = ["git", *words[3:]]
    if len(words) < 2 or words[0] != "git" or words[1] not in ("commit", "push"):
        raise ValueError("Run git commit or push as a standalone command")
    root = absolute_path(root, "Git writes require an explicit absolute workdir")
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
            base = run_git(root, "rev-parse", "--verify", "@{upstream}")
        except ValueError:
            base = run_git(root, "rev-parse", "--verify", "refs/remotes/origin/HEAD")
        comparison = ["--base", base, "--target", "HEAD"]
    result = subprocess.run([sys.executable, str(CHECKER), "--root", root, *comparison],
                            text=True, capture_output=True, timeout=120)
    if result.returncode:
        raise ValueError("Source policy failed. " + (result.stderr.strip()[:3000] or "Verification unavailable"))


def absolute_path(path, reason):
    if not path or not Path(path).expanduser().is_absolute():
        raise ValueError(reason)
    return Path(path).expanduser().resolve()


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


def replaced_source(path, before, args):
    if before is None:
        raise ValueError(f"{path}: cannot verify a replacement in a missing file")
    original = before.decode("utf-8")
    old, new = args["old_string"], args["new_string"]
    if not old or "\r" in original or original.startswith("\ufeff"):
        raise ValueError(f"{path}: use a full-file write for this edit")
    first = original.find(old)
    if first < 0 or (not args.get("replace_all") and original.find(old, first + 1) >= 0):
        raise ValueError(f"{path}: replacement requires an exact match; re-read the file and supply exact text")
    return original.replace(old, new, -1 if args.get("replace_all") else 1).encode()


def inspect(payload):
    tool = payload.get("tool_name")
    args = payload.get("tool_input") or {}
    if tool in {"terminal", "execute_code", "Bash"}:
        inspect_git(payload)
        return
    if tool not in {"write_file", "patch", "apply_patch", "edit_file"}:
        return
    patch_body = args.get("patch") or (args.get("command") if tool == "apply_patch" else None)
    if patch_body:
        raise ValueError("Use an exact old_string/new_string edit or a full-file write so the source can be checked")
    path = args.get("path") or args.get("file_path")
    if not path:
        raise ValueError("File edit has no path to verify")
    target = absolute_path(path, "Use an absolute file path so the hook can check the same source file as Hermes")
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
