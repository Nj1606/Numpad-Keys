import argparse
import select
import sys

import evdev
from evdev import ecodes as e

from . import config, daemon


def cmd_devices(_):
    for path in evdev.list_devices():
        d = evdev.InputDevice(path)
        keys = d.capabilities().get(e.EV_KEY, [])
        kind = "keyboard" if e.KEY_A in keys else "other"
        print(f"{path:22} {kind:9} {d.name}")


def cmd_detect(_):
    """Print the name of each key you press (does not grab or log anything to disk)."""
    devs = [d for d in map(evdev.InputDevice, evdev.list_devices()) if e.KEY_A in d.capabilities().get(e.EV_KEY, [])
            or d.capabilities().get(e.EV_KEY)]
    print("Press keys to see their names for config.json (Ctrl+C to quit).")
    try:
        while True:
            r, _, _ = select.select(devs, [], [])
            for d in r:
                for ev in d.read():
                    if ev.type == e.EV_KEY and ev.value == 1:
                        name = e.KEY.get(ev.code) or e.BTN.get(ev.code) or ev.code
                        name = name[0] if isinstance(name, list) else name
                        print(f"{name:20} (code {ev.code}, from {d.name})")
    except KeyboardInterrupt:
        pass


def main():
    p = argparse.ArgumentParser(prog="numpadkeys", description="Turn the numpad (Num Lock off) and other keys into shortcuts.")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("run", help="run the daemon (default)")
    sub.add_parser("gui", help="open the settings editor")
    sub.add_parser("devices", help="list input devices")
    sub.add_parser("detect", help="show names of pressed keys")
    args = p.parse_args()
    cmd = args.cmd or "run"
    if cmd == "run":
        try:
            daemon.run()
        except config.ConfigError as ex:
            sys.exit(f"config error: {ex}")
    elif cmd == "gui":
        from . import gui
        gui.main()
    elif cmd == "devices":
        cmd_devices(args)
    elif cmd == "detect":
        cmd_detect(args)


if __name__ == "__main__":
    main()
