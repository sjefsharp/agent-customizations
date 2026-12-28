import json
import re
import sys

GIT_OPTIONS = r"(?:[ \t]+(?:-C|-c|--git-dir|--work-tree)(?:[= \t]+)(?:\"[^\"]+\"|'[^']+'|[^\s;&|]+))*"
STASH_RE = re.compile(r"\bgit(?:['\"])?" + GIT_OPTIONS + r"(?:[\s,'\"]+)stash\b|--autostash\b|\brebase\.autoStash\s*=",
                   re.IGNORECASE)


def block(message):
    print(json.dumps({"action": "block", "message": f"Git stash guard: {message}"}))
    sys.exit(0)


def inspect(payload):
    name = payload.get("tool_name") or ""
    args = payload.get("tool_input") or {}
    if name not in ("terminal", "execute_code"):
        return
    command = str(args.get("command") or args.get("code") or "")
    if STASH_RE.search(command):
        block(
            "Git stash and autostash are forbidden. Commit work-in-progress on a feature "
            "branch or discard it explicitly instead; see AGENTS.md."
        )


def main():
    try:
        inspect(json.load(sys.stdin))
    except SystemExit:
        raise
    except Exception as exc:
        print(json.dumps({"action": "block", "message": f"Git stash guard error: {exc}"}))
        sys.exit(0)
    print(json.dumps({"action": "allow"}))


if __name__ == "__main__":
    main()
