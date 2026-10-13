"""Type text into the focused window one character at a time, the way a person does.

Used by focus.py's paste-back when the "type like a human" setting is on, in place
of a single Ctrl+V. Two halves:

- `plan_keystrokes()` turns the text into a sequence of keystrokes with a pause
  before each: randomized inter-key gaps, longer pauses after punctuation and now
  and then between words, and occasional typos (a neighbouring QWERTY key, sometimes
  noticed a character or two late) that get backspaced and retyped. It is pure, so
  the sequence can be checked without touching the keyboard.
- `type_text()` plays that sequence through Win32 `SendInput`. Characters go out as
  `KEYEVENTF_UNICODE` events rather than virtual-key presses, so any script types
  correctly regardless of the active keyboard layout (pyautogui's `write()` only
  knows the keys of a US layout and silently drops everything else).

Line breaks are typed as Shift+Enter, never a bare Enter: Enter sends the message
in most chat apps, where Shift+Enter is the line break - and plain text boxes and
editors take Shift+Enter as a line break too. (Pasting a lone line break instead
was tried and dropped: rich-text inputs, i.e. every web chat app, place it and the
caret inconsistently.)
"""

import ctypes
import ctypes.wintypes
import random
import sys
import threading
from dataclasses import dataclass
from typing import Callable, Iterator, Optional

from loguru import logger

from app.core.clipboard import VK_CONTROL, VK_MENU, wait_for_keys_released

_IS_WIN = sys.platform == "win32"

# Inter-key gap: log-normal, since real typing gaps are right-skewed (mostly quick,
# with a tail of slower ones). Median ~75ms, clamped so one draw can't stall typing.
_KEY_DELAY_MEDIAN_SECONDS = 0.075
_KEY_DELAY_SIGMA = 0.45
_KEY_DELAY_MIN_SECONDS = 0.025
_KEY_DELAY_MAX_SECONDS = 0.32

# Extra pause before the keystroke that follows these characters.
_SENTENCE_END_PAUSE_SECONDS = (0.22, 0.6)
_CLAUSE_PAUSE_SECONDS = (0.09, 0.26)
_NEWLINE_PAUSE_SECONDS = (0.3, 0.8)
# Chance of a longer "thinking" pause after any given space, and its length.
_WORD_PAUSE_CHANCE = 0.07
_WORD_PAUSE_SECONDS = (0.25, 0.7)

# Chance that a letter is first typed as a neighbouring key.
_TYPO_CHANCE = 0.025
# Chance the typo is only noticed after typing on, and how many characters on.
_TYPO_LATE_NOTICE_CHANCE = 0.35
_TYPO_LATE_NOTICE_MAX_CHARS = 2
# Pause between the wrong key and the first backspace, then between backspaces.
_TYPO_NOTICE_PAUSE_SECONDS = (0.2, 0.55)
_BACKSPACE_DELAY_SECONDS = (0.06, 0.14)
# Pause after the last backspace before typing the right key.
_TYPO_RESUME_PAUSE_SECONDS = (0.08, 0.25)

# How long typing waits for the user to let go of a modifier before giving up.
_MODIFIER_RELEASE_TIMEOUT_SECONDS = 5.0

_QWERTY_NEIGHBORS: dict[str, str] = {
    "q": "wa",
    "w": "qes",
    "e": "wrd",
    "r": "etf",
    "t": "ryg",
    "y": "tuh",
    "u": "yij",
    "i": "uok",
    "o": "ipl",
    "p": "ol",
    "a": "qsz",
    "s": "awdx",
    "d": "sefc",
    "f": "drgv",
    "g": "fthb",
    "h": "gyjn",
    "j": "hukm",
    "k": "jil",
    "l": "kop",
    "z": "asx",
    "x": "zsdc",
    "c": "xdfv",
    "v": "cfgb",
    "b": "vghn",
    "n": "bhjm",
    "m": "njk",
}

# Set to make type_text() stop before its next keystroke. Armed (cleared) by the
# caller at the start of its whole paste-back, not by type_text() itself, so a stop
# that arrives in the gap before typing begins is still seen.
_stop = threading.Event()

BACKSPACE = "backspace"
CHAR = "char"


@dataclass(frozen=True)
class Keystroke:
    kind: str  # CHAR or BACKSPACE
    char: str  # the character to type; "" for BACKSPACE
    delay: float  # seconds to wait before sending it


def _key_delay(rng: random.Random) -> float:
    delay = _KEY_DELAY_MEDIAN_SECONDS * rng.lognormvariate(0.0, _KEY_DELAY_SIGMA)
    return min(max(delay, _KEY_DELAY_MIN_SECONDS), _KEY_DELAY_MAX_SECONDS)


def _pause_after(prev: str, rng: random.Random) -> float:
    if prev == "\n":
        return rng.uniform(*_NEWLINE_PAUSE_SECONDS)
    if prev in ".!?":
        return rng.uniform(*_SENTENCE_END_PAUSE_SECONDS)
    if prev in ",;:":
        return rng.uniform(*_CLAUSE_PAUSE_SECONDS)
    if prev == " " and rng.random() < _WORD_PAUSE_CHANCE:
        return rng.uniform(*_WORD_PAUSE_SECONDS)
    return 0.0


def _wrong_key(ch: str, rng: random.Random) -> Optional[str]:
    neighbors = _QWERTY_NEIGHBORS.get(ch.lower())
    if not neighbors:
        return None
    wrong = rng.choice(neighbors)
    return wrong.upper() if ch.isupper() else wrong


def plan_keystrokes(
    text: str, rng: Optional[random.Random] = None, speed: float = 1.0
) -> Iterator[Keystroke]:
    """Yield the keystrokes that type `text`, typos and corrections included.

    `speed` scales every pause (see `TYPING_SPEEDS` in app/config.py): 0.5 types
    twice as fast. The keystrokes themselves, typos included, don't depend on it.

    Replaying the sequence into an empty buffer always ends with exactly `text`:
    every wrong character is backspaced before the right one is typed.
    """
    rng = rng or random.Random()
    for key in _plan(text, rng):
        yield Keystroke(key.kind, key.char, key.delay * speed)


def _plan(text: str, rng: random.Random) -> Iterator[Keystroke]:
    prev = ""
    for i, ch in enumerate(text):
        delay = _key_delay(rng) + _pause_after(prev, rng)

        wrong = _wrong_key(ch, rng) if rng.random() < _TYPO_CHANCE else None
        if wrong is not None:
            yield Keystroke(CHAR, wrong, delay)
            typed = 1
            if rng.random() < _TYPO_LATE_NOTICE_CHANCE:
                # Carry on with the next few characters before noticing. Stops at a
                # line break: a backspace doesn't undo one the same way in every app.
                for follow in text[i + 1 : i + 1 + rng.randint(1, _TYPO_LATE_NOTICE_MAX_CHARS)]:
                    if follow == "\n":
                        break
                    yield Keystroke(CHAR, follow, _key_delay(rng))
                    typed += 1
            for n in range(typed):
                pause = _TYPO_NOTICE_PAUSE_SECONDS if n == 0 else _BACKSPACE_DELAY_SECONDS
                yield Keystroke(BACKSPACE, "", rng.uniform(*pause))
            delay = rng.uniform(*_TYPO_RESUME_PAUSE_SECONDS)

        yield Keystroke(CHAR, ch, delay)
        prev = ch


# ---------------------------------------------------------------- SendInput

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_BACK = 0x08
VK_RETURN = 0x0D
VK_SHIFT = 0x10
VK_LWIN = 0x5B
VK_RWIN = 0x5C

_ULONG_PTR = ctypes.c_size_t


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.wintypes.LONG),
        ("dy", ctypes.wintypes.LONG),
        ("mouseData", ctypes.wintypes.DWORD),
        ("dwFlags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("dwExtraInfo", _ULONG_PTR),
    ]


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.wintypes.WORD),
        ("wScan", ctypes.wintypes.WORD),
        ("dwFlags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("dwExtraInfo", _ULONG_PTR),
    ]


class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.wintypes.DWORD),
        ("wParamL", ctypes.wintypes.WORD),
        ("wParamH", ctypes.wintypes.WORD),
    ]


class _INPUTUNION(ctypes.Union):
    # MOUSEINPUT is the largest member - it has to be declared even though only
    # keyboard input is sent, or sizeof(INPUT) comes out too small and SendInput
    # rejects every call.
    _fields_ = [("mi", _MOUSEINPUT), ("ki", _KEYBDINPUT), ("hi", _HARDWAREINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.wintypes.DWORD), ("u", _INPUTUNION)]


def _key_event(vk: int, scan: int, flags: int) -> _INPUT:
    return _INPUT(type=INPUT_KEYBOARD, u=_INPUTUNION(ki=_KEYBDINPUT(vk, scan, flags, 0, 0)))


def _send(events: list[_INPUT]) -> bool:
    """Send `events` as one batch. False if Windows accepted fewer than all of them
    (e.g. UIPI blocking input into an elevated window)."""
    array = (_INPUT * len(events))(*events)
    sent = ctypes.windll.user32.SendInput(  # type: ignore[attr-defined]
        len(events), array, ctypes.sizeof(_INPUT)
    )
    return sent == len(events)


def _send_char(ch: str) -> bool:
    # One event pair per UTF-16 code unit: a character outside the BMP (most emoji)
    # is sent as its surrogate pair, both halves down before either goes up.
    data = ch.encode("utf-16-le")
    units = [int.from_bytes(data[i : i + 2], "little") for i in range(0, len(data), 2)]
    downs = [_key_event(0, unit, KEYEVENTF_UNICODE) for unit in units]
    ups = [_key_event(0, unit, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP) for unit in units]
    return _send(downs + ups)


def _send_backspace() -> bool:
    return _send([_key_event(VK_BACK, 0, 0), _key_event(VK_BACK, 0, KEYEVENTF_KEYUP)])


def _send_newline() -> bool:
    return _send(
        [
            _key_event(VK_SHIFT, 0, 0),
            _key_event(VK_RETURN, 0, 0),
            _key_event(VK_RETURN, 0, KEYEVENTF_KEYUP),
            _key_event(VK_SHIFT, 0, KEYEVENTF_KEYUP),
        ]
    )


def stop_typing() -> None:
    """Make `type_text()` stop before its next keystroke."""
    _stop.set()


def arm_typing() -> None:
    """Forget any earlier stop request. Call once, before the steps leading up to
    `type_text()`."""
    _stop.clear()


def stop_requested() -> bool:
    return _stop.is_set()


def type_text(text: str, *, still_focused: Callable[[], bool], speed: float = 1.0) -> bool:
    """Type `text` into the focused window. Returns False if typing stopped early.

    `still_focused` is checked before every keystroke - typing takes a while, and a
    keystroke sent after the user switched windows would land in the wrong one.
    Typing also holds off while Ctrl, Alt or Win is physically down, so a shortcut
    the user presses mid-way can't combine with a typed character, and stops if the
    key isn't released in time, or on `stop_typing()`.
    """
    if not _IS_WIN:
        return False
    for key in plan_keystrokes(text, speed=speed):
        if _stop.wait(key.delay):
            logger.info("Human typing stopped on request")
            return False
        if not wait_for_keys_released(
            [VK_CONTROL, VK_MENU, VK_LWIN, VK_RWIN], timeout=_MODIFIER_RELEASE_TIMEOUT_SECONDS
        ):
            logger.warning("Modifier key held during human typing - stopping")
            return False
        if _stop.is_set():
            logger.info("Human typing stopped on request")
            return False
        if not still_focused():
            logger.warning("Target window lost focus during human typing - stopping")
            return False
        if key.kind == BACKSPACE:
            ok = _send_backspace()
        elif key.char == "\n":
            ok = _send_newline()
        else:
            ok = _send_char(key.char)
        if not ok:
            logger.warning("SendInput rejected a keystroke during human typing - stopping")
            return False
    return True
