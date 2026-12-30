import os
from pathlib import Path


def shared_checkout_status() -> Path:
    configured_home = os.environ.get("HERMES_HOME")
    home = (Path(configured_home).expanduser() if configured_home else Path.home() / ".hermes").resolve()
    root = home.parents[1] if home.parent.name == "profiles" else home
    shared = root / "shared"
    status_file = shared / "agent-customizations-checkout.json"
    if shared.resolve() != shared or status_file.is_symlink():
        raise ValueError("The shared checkout status must be stored outside symbolic links.")
    return status_file
