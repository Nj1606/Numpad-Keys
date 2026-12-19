"""Pure key-event logic (no hardware access), so it can be unit tested.

Feed it key events; it returns which events to forward to the virtual keyboard
and which actions to run. Anything it does not recognise is forwarded unchanged.
"""
from dataclasses import dataclass

from evdev import ecodes as e

MODIFIERS = {
    e.KEY_LEFTCTRL, e.KEY_RIGHTCTRL, e.KEY_LEFTSHIFT, e.KEY_RIGHTSHIFT,
    e.KEY_LEFTALT, e.KEY_RIGHTALT, e.KEY_LEFTMETA, e.KEY_RIGHTMETA,
}
SEQ_WINDOW = 0.04  # seconds to wait for Shift/F23 after a Meta press (Copilot key sequence)


@dataclass
class Binding:
    type: str            # command | keys | url | none
    value: str = ""
    when: str = "numlock_off"   # numlock_off | numlock_on | always


class Engine:
    def __init__(self, native_copilot_code=None):
        self.native_copilot = native_copilot_code
        self.numlock = False
        self.mods = set()        # physically held modifiers
        self.swallowed = set()   # keys whose press we ate; their repeat/release are eaten too
        self.pending = []        # buffered Meta/Shift presses while checking for the Copilot sequence
        self.deadline = None
        self.configure({}, None, False, True)

    def configure(self, bindings, copilot, allow_modifiers, copilot_sequence):
        self.bindings = bindings
        self.copilot = copilot
        self.allow_modifiers = allow_modifiers
        self.copilot_seq = copilot_sequence

    # -- public API ---------------------------------------------------------
    def key(self, code, value, now):
        """value: 1 press, 0 release, 2 repeat. Returns (events_to_forward, actions)."""
        out, acts = [], []
        if code in MODIFIERS:
            (self.mods.add if value else self.mods.discard)(code)
        if code == e.KEY_NUMLOCK and value == 1:
            self.numlock = not self.numlock
        if code in self.swallowed:
            if value == 0:
                self.swallowed.discard(code)
            return out, acts
        if self.copilot and self.copilot_seq and self._sequence(code, value, now, out, acts):
            return out, acts
        self._normal(code, value, out, acts)
        return out, acts

    def tick(self, now):
        """Flush buffered keys whose wait window expired."""
        if self.pending and now >= self.deadline:
            out, self.pending, self.deadline = list(self.pending), [], None
            return out
        return []

    def next_deadline(self):
        return self.deadline if self.pending else None

    # -- internals ----------------------------------------------------------
    def _sequence(self, code, value, now, out, acts):
        """Detect Left Meta + Left Shift + F23 (how most laptops send the Copilot key)."""
        if not self.pending:
            if code == e.KEY_LEFTMETA and value == 1 and self.mods <= {e.KEY_LEFTMETA}:
                self.pending = [(code, value)]
                self.deadline = now + SEQ_WINDOW
                return True
            return False
        if code == e.KEY_LEFTSHIFT and value == 1 and len(self.pending) == 1:
            self.pending.append((code, value))
            self.deadline = now + SEQ_WINDOW
            return True
        if code == e.KEY_F23 and value == 1 and len(self.pending) == 2:
            self.pending, self.deadline = [], None
            self.swallowed |= {e.KEY_LEFTMETA, e.KEY_LEFTSHIFT, e.KEY_F23}
            acts.append(self.copilot)
            return True
        # Not the Copilot sequence after all: release the buffered keys, in order.
        out.extend(self.pending)
        self.pending, self.deadline = [], None
        return False

    def _normal(self, code, value, out, acts):
        native = self.native_copilot is not None and code == self.native_copilot and self.copilot
        b = self.copilot if native else self.bindings.get(code)
        if b and value == 1 and self._active(b, skip_mods=bool(native)):
            self.swallowed.add(code)
            if b.type != "none":
                acts.append(b)
            return
        out.append((code, value))

    def _active(self, b, skip_mods=False):
        if not skip_mods and not self.allow_modifiers and self.mods:
            return False  # Ctrl+KP7, Shift+KP1 etc. keep their normal behaviour
        if b.when == "always":
            return True
        return self.numlock if b.when == "numlock_on" else not self.numlock
