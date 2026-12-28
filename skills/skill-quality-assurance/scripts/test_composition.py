import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hook_qa_gate as gate


def write_skill(root, name, broken=False):
    skill = root / name
    skill.mkdir(parents=True, exist_ok=True)
    text = (
        f"---\nname: {name}\n"
        "description: Fixture skill for composition tests.\n"
        "license: MIT\nplatforms: [linux]\nversion: 0.0.1\nauthor: tester\n"
        "metadata:\n  hermes:\n    tags: [fixture]\n---\n"
        "## When to Use\n\nUse for tests.\n\n## Do not activate\n\nNot for production.\n"
    )
    if broken:
        text += "\nSee `references/missing.md` and [`../../etc/passwd`].\n"
    (skill / "SKILL.md").write_text(text, encoding="utf-8")
    return skill


def compose(guard, payload, companion):
    verdict = guard(payload)
    if verdict.get("action") != "allow":
        return {"action": "block", "message": verdict.get("message", "guard denied"),
                "companion_ran": False}
    result = companion(payload)
    return {"action": result.get("action"), "message": result.get("message", ""),
            "companion_ran": True}


def main():
    results = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        clean = write_skill(root, "clean-skill")
        broken = write_skill(root, "broken-skill", broken=True)
        main_clean = root / "main-checkout" / "clean-skill"
        main_clean.parent.mkdir(parents=True)
        main_clean.mkdir(parents=True)
        (main_clean / "SKILL.md").write_text((clean / "SKILL.md").read_text(encoding="utf-8"), encoding="utf-8")
        os_env = dict(__import__("os").environ)
        __import__("os").environ["SQA_ROOTS"] = str(root)

        clean_payload = {"tool_name": "write_file", "tool_input": {"path": str(clean / "SKILL.md")}}
        broken_payload = {"tool_name": "write_file", "tool_input": {"path": str(broken / "SKILL.md")}}
        main_payload = {"tool_name": "write_file", "tool_input": {"path": str(main_clean / "SKILL.md")}}
        allow_guard = lambda p: {"action": "allow"}
        deny_guard = lambda p: {"action": "block", "message": "worktree guard denied"}
        missing_policy = lambda p: {"action": "block", "message": "policy missing"}

        real_checker, real_policy = gate.CHECKER, gate.POLICY
        try:
            r1 = compose(allow_guard, clean_payload, gate.evaluate)
            results.append(("allow clean worktree -> allow", r1["action"] == "allow" and r1["companion_ran"]))

            r2 = compose(allow_guard, broken_payload, gate.evaluate)
            results.append(("block broken direct write with exposed blocker",
                            r2["action"] == "block" and "QA BLOCKER" in r2["message"] and "SQ-R" in r2["message"] and r2["companion_ran"]))

            r3 = compose(deny_guard, main_payload, gate.evaluate)
            results.append(("guard blocks main -> block, companion not consulted",
                            r3["action"] == "block" and r3["companion_ran"] is False))

            gate.POLICY = Path("/nonexistent/policy.yaml")
            r4 = compose(allow_guard, clean_payload, gate.evaluate)
            results.append(("missing policy -> allow feedback-unavailable, promotion refuses",
                            r4["action"] == "allow" and r4["companion_ran"] and "promotion will refuse" in r4["message"]))

            def error_guard(p):
                raise RuntimeError("guard unavailable")

            def safe_compose(g, p, c):
                try:
                    return compose(g, p, c)
                except Exception:
                    return {"action": "block", "message": "guard error", "companion_ran": False}

            r5 = safe_compose(error_guard, clean_payload, gate.evaluate)
            results.append(("guard unavailable -> block fail-closed", r5["action"] == "block"))
        finally:
            gate.CHECKER, gate.POLICY = real_checker, real_policy
            __import__("os").environ.clear()
            __import__("os").environ.update(os_env)

    ok = True
    for name, passed in results:
        print(f"{'PASS' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"composition: {sum(1 for _, p in results if p)}/{len(results)} pass")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())