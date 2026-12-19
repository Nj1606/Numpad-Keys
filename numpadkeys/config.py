"""Config loading. Config lives at ~/.config/numpadkeys/config.json."""
import json
import os
from pathlib import Path

from evdev import ecodes as e

from .engine import Binding

CONFIG_PATH = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "numpadkeys" / "config.json"

# Newer kernels report the Copilot key as KEY_COPILOT (0x212). Older ones send Meta+Shift+F23.
KEY_COPILOT = getattr(e, "KEY_COPILOT", 0x212)

ACTION_TYPES = ("command", "keys", "url", "none")
WHEN_VALUES = ("numlock_off", "numlock_on", "always")
NUMLOCK_DEPENDENT = {f"KP{i}" for i in range(10)} | {"KPDOT"}

DEFAULT_CONFIG = {
    "devices": [],
    "allow_modifiers": False,
    "copilot_sequence": True,
    "mappings": {
        "KP7": {"type": "command", "value": "xdg-open https://claude.ai"},
        "KP8": {"type": "keys", "value": "playpause"},
        "KP9": {"type": "keys", "value": "mute"},
        "KP4": {"type": "keys", "value": "ctrl+alt+t"},
        "KP5": {"type": "keys", "value": "volumedown"},
        "KP6": {"type": "keys", "value": "volumeup"},
        "COPILOT": {"type": "command", "value": "notify-send 'Copilot key pressed'"},
    },
}


class ConfigError(Exception):
    pass


def key_code(name: str) -> int:
    n = name.strip().upper()
    if n == "COPILOT":
        return KEY_COPILOT
    n = n if n.startswith("KEY_") else "KEY_" + n
    code = e.ecodes.get(n)
    if not isinstance(code, int):
        raise ConfigError(f"unknown key name: {name!r} (run `numpadkeys detect` to see names)")
    return code


def parse(raw: dict):
    """Return (bindings, copilot_binding, options). Raises ConfigError on bad input."""
    bindings, copilot = {}, None
    for name, m in (raw.get("mappings") or {}).items():
        typ = m.get("type", "none")
        if typ not in ACTION_TYPES:
            raise ConfigError(f"{name}: type must be one of {ACTION_TYPES}")
        upper = name.strip().upper().removeprefix("KEY_")
        default_when = "numlock_off" if upper in NUMLOCK_DEPENDENT else "always"
        when = m.get("when", default_when)
        if when not in WHEN_VALUES:
            raise ConfigError(f"{name}: when must be one of {WHEN_VALUES}")
        b = Binding(typ, m.get("value", ""), when)
        if upper == "COPILOT":
            copilot = b
        else:
            bindings[key_code(name)] = b
    opts = {
        "devices": [d.lower() for d in raw.get("devices", [])],
        "allow_modifiers": bool(raw.get("allow_modifiers", False)),
        "copilot_sequence": bool(raw.get("copilot_sequence", True)),
    }
    return bindings, copilot, opts


def load(path: Path = CONFIG_PATH) -> dict:
    if not path.exists():
        save(DEFAULT_CONFIG, path)
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as ex:
        raise ConfigError(f"{path}: invalid JSON ({ex})")


def save(raw: dict, path: Path = CONFIG_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(raw, indent=2) + "\n")
    tmp.replace(path)  # atomic, so the daemon never reads a half-written file
