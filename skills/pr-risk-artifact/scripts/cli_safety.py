import re
from datetime import datetime
from pathlib import Path

CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
REPO_PATTERN = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
NAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")
URL_PATTERN = re.compile(r"^https://github\.com/[^\s]+\Z")
SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$|^[0-9a-f]{64}$")


class CliError(ValueError):
    pass


def allowed_roots(*extra):
    result = [Path.cwd().resolve()]
    for item in extra:
        if item is not None:
            result.append(Path(item).resolve())
    return tuple(dict.fromkeys(result))


def safe_path(value, allowed, label, *, must_exist=False, want_file=False, want_dir=False):
    if isinstance(value, Path):
        candidate = value
    elif isinstance(value, str):
        if not value or CONTROL_CHARS.search(value):
            raise CliError(f"{label} is not a valid path")
        candidate = Path(value).expanduser()
    else:
        raise CliError(f"{label} is not a valid path")
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    resolved = candidate.resolve(strict=False)
    if not any(resolved == root or root in resolved.parents for root in allowed):
        raise CliError(f"{label} must stay within the allowed directories")
    if must_exist and not resolved.exists():
        raise CliError(f"{label} does not exist")
    if want_file and not resolved.is_file():
        raise CliError(f"{label} is not a file")
    if want_dir and not resolved.is_dir():
        raise CliError(f"{label} is not a directory")
    return resolved


def safe_ref(value, label):
    if not isinstance(value, str) or not value or CONTROL_CHARS.search(value) or value.startswith("-"):
        raise CliError(f"{label} is not a valid git ref")
    return value


def safe_repo(value, label="repository"):
    if not isinstance(value, str) or not REPO_PATTERN.fullmatch(value):
        raise CliError(f"{label} must use owner/repo form")
    return value


def safe_pr(value, label="pull request"):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise CliError(f"{label} must be a positive integer")
    if number <= 0:
        raise CliError(f"{label} must be a positive integer")
    return number


def safe_name(value, label="artifact name"):
    if not isinstance(value, str) or not NAME_PATTERN.fullmatch(value) or value.startswith("-"):
        raise CliError(f"{label} must contain only letters, digits, dots, underscores, or hyphens")
    return value


def safe_url(value, label="URL"):
    if not isinstance(value, str) or not URL_PATTERN.fullmatch(value) or CONTROL_CHARS.search(value):
        raise CliError(f"{label} must be an HTTPS GitHub URL")
    return value


def safe_sha(value, label="SHA"):
    if not isinstance(value, str) or not SHA_PATTERN.fullmatch(value):
        raise CliError(f"{label} must be a 40- or 64-character hexadecimal SHA")
    return value


def safe_now(value, label="timestamp"):
    if not isinstance(value, str) or not value:
        raise CliError(f"{label} is required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise CliError(f"{label} must be an ISO 8601 timestamp")
    if parsed.tzinfo is None:
        raise CliError(f"{label} must include a timezone")
    return value