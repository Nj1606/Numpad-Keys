"""Run the action attached to a key."""
import subprocess

from evdev import ecodes as e

ALIASES = {
    "ctrl": "LEFTCTRL", "control": "LEFTCTRL", "shift": "LEFTSHIFT", "alt": "LEFTALT",
    "altgr": "RIGHTALT", "super": "LEFTMETA", "meta": "LEFTMETA", "win": "LEFTMETA",
    "esc": "ESC", "return": "ENTER", "del": "DELETE", "pgup": "PAGEUP", "pgdn": "PAGEDOWN",
    "playpause": "PLAYPAUSE", "next": "NEXTSONG", "prev": "PREVIOUSSONG",
    "volumeup": "VOLUMEUP", "volumedown": "VOLUMEDOWN", "mute": "MUTE",
    "brightnessup": "BRIGHTNESSUP", "brightnessdown": "BRIGHTNESSDOWN",
}


def combo_codes(combo: str):
    codes = []
    for part in combo.lower().replace(" ", "").split("+"):
        name = "KEY_" + ALIASES.get(part, part.upper())
        code = e.ecodes.get(name)
        if not isinstance(code, int):
            raise ValueError(f"unknown key {part!r} in combo {combo!r}")
        codes.append(code)
    return codes


def send_combo(ui, combo: str):
    codes = combo_codes(combo)
    for c in codes:
        ui.write(e.EV_KEY, c, 1)
    ui.syn()
    for c in reversed(codes):
        ui.write(e.EV_KEY, c, 0)
    ui.syn()


def run(binding, ui, log=print):
    try:
        if binding.type == "command":
            subprocess.Popen(binding.value, shell=True, start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif binding.type == "url":
            subprocess.Popen(["xdg-open", binding.value], start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif binding.type == "keys":
            send_combo(ui, binding.value)
    except Exception as ex:  # never let a bad action kill the keyboard
        log(f"action failed ({binding.type}: {binding.value}): {ex}")
