# numpadkeys

Use your laptop's numpad as shortcut keys **when Num Lock is off** (normal numpad when it's on),
and remap other keys such as the **Copilot** key. Everything not mapped passes through untouched.

## How it works
Works at the evdev layer, so it behaves the same on X11 and Wayland:
it grabs your keyboard, re-emits every event on a virtual keyboard, and only swallows keys you mapped.
If the program crashes or is stopped, the kernel releases the grab and your keyboard goes back to normal.

## Install
    ./install.sh          # then log out/in once (input group)
    sudo apt install python3-tk   # or your distro's equivalent, for the GUI only

## Use
    numpadkeys detect     # press keys to see their config names
    numpadkeys gui        # edit mappings (saved to ~/.config/numpadkeys/config.json)
    systemctl --user start numpadkeys

The daemon hot-reloads the config on save. First run writes an example config.

## Config
    {
      "devices": [],               // [] = all keyboards; or name substrings, e.g. ["asus wmi hotkeys"]
      "allow_modifiers": false,    // false: Ctrl/Alt/Shift/Super + numpad key keeps normal behaviour
      "copilot_sequence": true,    // detect Copilot key sent as Meta+Shift+F23
      "mappings": {
        "KP7": {"type": "command", "value": "firefox"},
        "KP8": {"type": "keys",    "value": "playpause"},
        "COPILOT": {"type": "url", "value": "https://claude.ai"},
        "F13": {"type": "none", "when": "always"}      // "none" disables a key
      }
    }
- **type**: `command` (shell), `keys` (send a combo like `ctrl+alt+t`, `volumeup`, `super+l`), `url`, `none`.
- **when**: `numlock_off` (default for KP0–KP9 and KPDOT), `numlock_on`, `always` (default for other keys).
- Key names are evdev names without `KEY_` (`numpadkeys detect` shows them).

## Notes
- Copilot key: kernels ≥ ~6.14 may report `KEY_COPILOT` directly; others send Meta+Shift+F23.
  Both are handled. When Copilot is mapped, a lone Super press is delayed ~40 ms to tell the two apart.
- If your Copilot/special keys come from a separate device (e.g. an "WMI hotkeys" device), add its name to `devices`
  (see `numpadkeys devices`).
- Keyboards plugged in after start need `systemctl --user restart numpadkeys`.
- Commands run as your user; if GUI apps don't launch from the service, run
  `systemctl --user import-environment DISPLAY WAYLAND_DISPLAY XDG_RUNTIME_DIR` from your session startup.
- Nothing is logged except start/stop and errors; `detect` prints keys to your terminal only.

## Tests
    python3 tests/test_engine.py
