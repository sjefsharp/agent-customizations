import argparse
import json
from pathlib import Path


def report(status_file):
    if not status_file.is_file():
        return ""
    event = json.loads(status_file.read_text(encoding="utf-8"))
    status = event["status"]
    if status in {"current", "updating"}:
        return ""
    if status == "updated":
        lines = ["Hermes heeft de gedeelde skills en hooks bijgewerkt."]
    elif status == "blocked":
        lines = ["Hermes kon de gedeelde skills en hooks niet bijwerken.", event["reason"]]
    else:
        raise ValueError(f"Unknown checkout status: {status!r}")
    previous, target = event.get("previous"), event.get("target")
    if previous:
        lines.append(f"Vorige commit: {previous}")
    if target:
        lines.append(f"Commit op GitHub: {target}")
    if previous and target and previous != target:
        lines.append(f"https://github.com/sjefsharp/agent-customizations/compare/{previous}...{target}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("status_file", type=Path)
    message = report(parser.parse_args().status_file)
    if message:
        print(message)


if __name__ == "__main__":
    main()
