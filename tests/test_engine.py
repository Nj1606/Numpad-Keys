"""Run: python3 tests/test_engine.py"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from evdev import ecodes as e
from numpadkeys.engine import Engine, Binding

KP7, KP8, HOME, UP, A = e.KEY_KP7, e.KEY_KP8, e.KEY_HOME, e.KEY_UP, e.KEY_A
M, S, F23, CTRL = e.KEY_LEFTMETA, e.KEY_LEFTSHIFT, e.KEY_F23, e.KEY_LEFTCTRL
NATIVE = 0x212

def make(numlock=False, copilot=True, **kw):
    eng = Engine(NATIVE)
    eng.numlock = numlock
    cb = Binding("command", "copilot", "always") if copilot else None
    eng.configure({KP7: Binding("command", "k7"), KP8: Binding("keys", "mute"),
                   e.KEY_F13: Binding("command", "f13", "always")}, cb, kw.get("allow_modifiers", False), True)
    return eng

def tap(eng, code, t=0.0):
    a = eng.key(code, 1, t); b = eng.key(code, 0, t + 0.01)
    return a, b

# Num Lock OFF: mapped numpad key is swallowed (press and release), action fires once
eng = make(numlock=False)
out, acts = eng.key(KP7, 1, 0)
assert out == [] and [a.value for a in acts] == ["k7"]
assert eng.key(KP7, 2, .1) == ([], [])            # autorepeat swallowed
assert eng.key(KP7, 0, .2) == ([], [])            # release swallowed -> no stuck key
# Num Lock ON: behaves as a normal numpad
eng = make(numlock=True)
assert eng.key(KP7, 1, 0) == ([(KP7, 1)], [])
assert eng.key(KP7, 0, 0) == ([(KP7, 0)], [])
# Toggling via the Num Lock key itself
eng = make(numlock=True)
eng.key(e.KEY_NUMLOCK, 1, 0); eng.key(e.KEY_NUMLOCK, 0, 0)
assert eng.numlock is False
assert eng.key(KP8, 1, 1)[1][0].value == "mute"
# Dedicated nav keys and letters are never touched
eng = make(numlock=False)
for k in (HOME, UP, A, e.KEY_ENTER):
    assert eng.key(k, 1, 0) == ([(k, 1)], []), k
    assert eng.key(k, 0, 0) == ([(k, 0)], []), k
# Modifiers held -> pass through (Ctrl+KP7 unchanged)
eng = make(numlock=False)
eng.key(CTRL, 1, 0)
assert eng.key(KP7, 1, 0) == ([(KP7, 1)], [])
# 'always' binding works regardless of Num Lock
eng = make(numlock=True)
assert eng.key(e.KEY_F13, 1, 0)[1][0].value == "f13"
# Key held across a Num Lock toggle: press forwarded, release must be forwarded too
eng = make(numlock=True)
assert eng.key(KP7, 1, 0)[0] == [(KP7, 1)]
eng.numlock = False
assert eng.key(KP7, 0, 0)[0] == [(KP7, 0)]

# Copilot key as Meta+Shift+F23: everything swallowed, action fires once
eng = make()
assert eng.key(M, 1, 0.000) == ([], [])
assert eng.key(S, 1, 0.001) == ([], [])
out, acts = eng.key(F23, 1, 0.002)
assert out == [] and [a.value for a in acts] == ["copilot"]
for code in (F23, S, M):
    assert eng.key(code, 0, 0.05) == ([], [])
assert not eng.swallowed and not eng.pending
# A plain Super tap is delayed at most SEQ_WINDOW then delivered intact
eng = make()
assert eng.key(M, 1, 0) == ([], [])
assert eng.tick(0.01) == []
assert eng.tick(0.05) == [(M, 1)]
assert eng.key(M, 0, 0.2) == ([(M, 0)], [])
# Super+Shift+S (screenshot) etc. is flushed in order, not swallowed
eng = make()
eng.key(M, 1, 0); eng.key(S, 1, 0.001)
out, acts = eng.key(e.KEY_S, 1, 0.002)
assert out == [(M, 1), (S, 1), (e.KEY_S, 1)] and acts == []
# Super+T flushed immediately
eng = make()
eng.key(M, 1, 0)
assert eng.key(e.KEY_T, 1, 0.001)[0] == [(M, 1), (e.KEY_T, 1)]
# No copilot mapping -> Super is never buffered
eng = make(copilot=False)
assert eng.key(M, 1, 0) == ([(M, 1)], [])
# Native KEY_COPILOT code
eng = make()
assert eng.key(NATIVE, 1, 0)[1][0].value == "copilot"
assert eng.key(NATIVE, 0, 0) == ([], [])
print("all engine tests passed")
