import re
from datetime import datetime, timezone

AC_ID_RE = re.compile(r"^AC-\d{2}$")


def now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def verification_command(verification, criterion_id):
    command = verification.get("command")
    if not isinstance(command, str) or not command.strip():
        raise ValueError(f"criterion {criterion_id} needs a nonempty verification command")
    return command


def normalize_criteria(data, require_verification=True):
    if isinstance(data, dict):
        items = data.get("criteria")
    else:
        items = data
    if not isinstance(items, list):
        raise ValueError("criteria must be a list or an object with a criteria list")
    seen = set()
    normalized = []
    for raw in items:
        if not isinstance(raw, dict):
            raise ValueError("each criterion must be an object")
        criterion_id = raw.get("id")
        statement = raw.get("statement")
        if not isinstance(criterion_id, str) or not AC_ID_RE.match(criterion_id):
            raise ValueError(f"invalid criterion id: {criterion_id!r}")
        if criterion_id in seen:
            raise ValueError(f"duplicate criterion id: {criterion_id}")
        if not isinstance(statement, str) or not statement.strip() or "\n" in statement:
            raise ValueError(f"invalid statement for {criterion_id}")
        verification = raw.get("verification")
        if require_verification:
            if not isinstance(verification, dict) or not verification.get("type"):
                raise ValueError(f"criterion {criterion_id} needs a verification type")
        else:
            verification = verification or {"type": "manual", "note": "manual evidence required"}
        if isinstance(verification, dict) and verification.get("type") == "command":
            verification_command(verification, criterion_id)
        seen.add(criterion_id)
        normalized.append({
            "id": criterion_id,
            "statement": statement,
            "required": bool(raw.get("required", True)),
            "status": raw.get("status") or "pending",
            "verification": verification,
            "evidence": raw.get("evidence"),
            "verified_at": raw.get("verified_at"),
            "commit": raw.get("commit"),
        })
    normalized.sort(key=lambda item: item["id"])
    return normalized