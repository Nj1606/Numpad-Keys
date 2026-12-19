"""Grabs keyboards, applies the Engine, and re-emits events on a virtual keyboard."""
import os
import select
import signal
import struct
import time

import evdev
from evdev import InputDevice, UInput, ecodes as e

from . import actions, config
from .engine import Engine

UINPUT_NAME = "numpadkeys virtual keyboard"
EV_STRUCT = struct.Struct("llHHi")  # struct input_event on 64-bit Linux


def find_keyboards(name_filters):
    found = []
    for path in evdev.list_devices():
        try:
            d = InputDevice(path)
        except OSError:
            continue
        keys = d.capabilities().get(e.EV_KEY, [])
        by_name = any(f in d.name.lower() for f in name_filters)
        is_keyboard = e.KEY_A in keys and e.KEY_ENTER in keys
        if d.name != UINPUT_NAME and (by_name or (is_keyboard and not name_filters)):
            found.append(d)
        else:
            d.close()
    return found


def wait_for_release(devs, timeout=3.0):
    """Don't grab while keys are held, or the desktop would never see their release."""
    end = time.monotonic() + timeout
    while time.monotonic() < end and any(d.active_keys() for d in devs):
        time.sleep(0.05)


def drain_leds(ui, devs, engines):
    """Num Lock/Caps Lock LED changes made by the desktop go to the virtual keyboard; mirror them to the real one."""
    try:
        data = os.read(ui.fd, EV_STRUCT.size * 64)
    except (BlockingIOError, OSError):
        return
    for i in range(0, len(data) - EV_STRUCT.size + 1, EV_STRUCT.size):
        _, _, t, c, v = EV_STRUCT.unpack_from(data, i)
        if t != e.EV_LED:
            continue
        for d in devs:
            try:
                d.set_led(c, v)
            except OSError:
                pass
        if c == e.LED_NUML:
            for eng in engines.values():
                eng.numlock = bool(v)


def run(path=config.CONFIG_PATH, log=print):
    raw = config.load(path)
    bindings, copilot, opts = config.parse(raw)
    devs = find_keyboards(opts["devices"])
    if not devs:
        raise SystemExit("No keyboards found (are you in the 'input' group?). Try: numpadkeys devices")
    wait_for_release(devs)
    ui = UInput.from_device(*devs, name=UINPUT_NAME)
    os.set_blocking(ui.fd, False)

    engines = {d.fd: Engine(config.KEY_COPILOT) for d in devs}
    for d in devs:
        numl = e.LED_NUML in d.leds()
        engines[d.fd].numlock = numl
    def apply(bindings, copilot, opts):
        for eng in engines.values():
            eng.configure(bindings, copilot, opts["allow_modifiers"], opts["copilot_sequence"])
    apply(bindings, copilot, opts)

    by_fd = {d.fd: d for d in devs}
    for d in devs:
        d.grab()
    log("grabbed: " + ", ".join(d.name for d in devs))

    running = True
    def stop(*_):
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    mtime = os.path.getmtime(path)
    try:
        while running:
            deadlines = [x for x in (en.next_deadline() for en in engines.values()) if x is not None]
            timeout = 1.0 if not deadlines else max(0.0, min(min(deadlines) - time.monotonic(), 1.0))
            ready, _, _ = select.select(list(by_fd) + [ui.fd], [], [], timeout)
            now = time.monotonic()
            for fd in ready:
                if fd == ui.fd:
                    drain_leds(ui, devs, engines)
                    continue
                eng = engines[fd]
                for ev in by_fd[fd].read():
                    if ev.type == e.EV_KEY:
                        out, acts = eng.key(ev.code, ev.value, now)
                        for code, val in out:
                            ui.write(e.EV_KEY, code, val)
                        for b in acts:
                            actions.run(b, ui, log)
                    elif ev.type == e.EV_SYN:
                        ui.syn()
                    # EV_MSC scancodes are dropped on purpose; desktops don't need them
            for eng in engines.values():
                out = eng.tick(now)
                if out:
                    for code, val in out:
                        ui.write(e.EV_KEY, code, val)
                    ui.syn()
            try:  # hot-reload config when the GUI saves it
                m = os.path.getmtime(path)
                if m != mtime:
                    mtime = m
                    apply(*config.parse(config.load(path)))
                    log("config reloaded")
            except (config.ConfigError, OSError) as ex:
                log(f"config not reloaded: {ex}")
    finally:
        for d in devs:
            try:
                d.ungrab()
            except OSError:
                pass
        ui.close()
        log("released keyboards")
