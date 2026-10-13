"""Write polished text back into the originating window via clipboard + simulated paste.

Blanks the clipboard, selects all and copies to read the control's *current* full
content (which may have changed since capture), replaces the captured `original`
substring within that live text with the polished result, writes the merged text
back to the clipboard, then selects all and pastes - restoring the user's prior
clipboard contents afterward. This mirrors hotkey.py's capture mechanism (same
clipboard-blank/simulate-keys/poll/restore family, applied to writing instead of
reading), trading the same AV-heuristic risk for compatibility with apps where a
real simulated paste succeeds but direct UI Automation writes don't.

With the "type like a human" setting on, the final paste is replaced by typing the
polished text character by character (see humantype.py); the text around it is
still pasted.
"""

import ctypes
import re
import sys
import threading
import time
from enum import StrEnum
from typing import Callable, Optional

from loguru import logger

from app.core.clipboard import (
    SELECT_ALL_SETTLE_SECONDS,
    VK_MENU,
    poll_clipboard,
    wait_for_keys_released,
)
from app.core.humantype import arm_typing, stop_requested, type_text

# Given to the target app to read the clipboard after a simulated Ctrl+V that is
# followed by more input (human typing pastes the text before the selection, then
# types) - without it the first keystrokes can overtake a paste the app hasn't
# processed yet.
_PASTE_SETTLE_SECONDS = 0.12


class PasteOutcome(StrEnum):
    PASTED = "pasted"
    # Nothing was written to the target field; the caller should fall back to a
    # plain clipboard copy.
    FAILED = "failed"
    # Human typing stopped part-way, leaving the field half-written. The full
    # intended field content is on the clipboard (not the user's previous
    # clipboard contents), so one select-all + paste finishes the job.
    INTERRUPTED = "interrupted"


# Best-effort buffer given to the target app to finish reading the clipboard after
# a simulated Ctrl+V before the original clipboard contents are restored over it -
# restoring too early risks the app instead pasting the stale original content it
# hasn't read past yet (see restore_focus_and_paste). Applied on a background
# timer so it doesn't add latency to the (synchronous) caller.
_CLIPBOARD_RESTORE_DELAY_SECONDS = 0.4

# Serializes paste-back calls end-to-end, including the deferred restore above -
# two calls racing over the same physical clipboard is exactly how one call's
# restore could clobber another's in-flight read/write. A bounded timeout means a
# stuck holder degrades to "abort this call" rather than an indefinite UI hang.
_paste_lock = threading.Lock()
_PASTE_LOCK_TIMEOUT_SECONDS = 3.0

_IS_WIN = sys.platform == "win32"

try:
    import pyautogui
except ImportError:  # pragma: no cover - Windows-only runtime dependency
    pyautogui = None  # type: ignore[assignment]

try:
    import pyperclip
except ImportError:  # pragma: no cover - Windows-only runtime dependency
    pyperclip = None  # type: ignore[assignment]


def _normalize_newlines(text: str) -> str:
    """Collapse \\r\\n and \\r to \\n so a partial-selection copy and a Ctrl+A
    whole-buffer copy of the same text compare equal regardless of which
    line-ending convention the target app used for each.
    """
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _find_normalized(haystack: str, needle: str) -> tuple[int, int] | None:
    """Find `needle` inside `haystack`, treating any of \\r\\n, \\r, or \\n in
    `needle` as equivalent to any of those in `haystack` (a partial-selection
    copy and a Ctrl+A whole-buffer copy of the same text can report different
    line-ending conventions for the same underlying content - see
    _normalize_newlines). Returns the matched span in `haystack`'s own
    unmodified coordinates, so the caller can splice around it without
    altering any of `haystack`'s original text (including its line endings)
    outside the match.
    """
    if not needle:
        return None
    pattern = "".join(
        r"(?:\r\n|\r|\n)" if ch == "\n" else re.escape(ch) for ch in _normalize_newlines(needle)
    )
    match = re.search(pattern, haystack)
    return match.span() if match else None


def bring_to_foreground(hwnd: int) -> None:
    """Force `hwnd` (one of Grammar AI's own windows) to the OS foreground.

    Plain SetForegroundWindow/pywebview's window.show()+restore() aren't enough when
    called off the back of a global RegisterHotKey combo: WM_HOTKEY lands on a
    background thread of this process (see hotkey.py), not on the window belonging
    to whatever app the user was actually typing into, and Windows doesn't treat
    "this process just handled a global hotkey" as automatic license to steal
    foreground focus from it. Windows denies a foreground-switch
    request from any process that isn't the current foreground process, wasn't
    launched by it, or didn't generate the last input event, and flashes the taskbar
    button instead. AttachThreadInput temporarily shares the calling thread's input
    state with the foreground thread, which is the standard, documented way to
    legitimately grant a background process that eligibility for one call.
    """
    if not _IS_WIN or not hwnd:
        return
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    fg_hwnd = user32.GetForegroundWindow()
    if fg_hwnd == hwnd:
        return
    fg_thread = user32.GetWindowThreadProcessId(fg_hwnd, None)
    cur_thread = ctypes.windll.kernel32.GetCurrentThreadId()  # type: ignore[attr-defined]
    attached = False
    try:
        if fg_thread and fg_thread != cur_thread:
            attached = bool(user32.AttachThreadInput(cur_thread, fg_thread, True))
        user32.SetForegroundWindow(hwnd)
    except Exception as e:
        logger.debug(f"bring_to_foreground failed: {e}")
    finally:
        if attached:
            user32.AttachThreadInput(cur_thread, fg_thread, False)


def _finish_restore(value: str, *, delayed: bool) -> None:
    """Restore `value` to the clipboard and release `_paste_lock` - exactly once.

    Runs on a delayed background timer when `delayed` is True (a paste was
    actually sent and the target app needs time to read it before the clipboard
    changes again - see _CLIPBOARD_RESTORE_DELAY_SECONDS), or immediately
    otherwise (nothing was pasted, so there's nothing to wait for).
    """
    assert pyperclip is not None

    def restore() -> None:
        try:
            pyperclip.copy(value)
        finally:
            _paste_lock.release()

    if delayed:
        try:
            timer = threading.Timer(_CLIPBOARD_RESTORE_DELAY_SECONDS, restore)
            timer.daemon = True
            timer.start()
            return
        except Exception as e:
            logger.warning(f"Failed to schedule delayed clipboard restore, restoring now: {e}")
    restore()


def _type_replacement(hwnd: int, prefix: str, polished: str, suffix: str, speed: float) -> bool:
    """Human-typing counterpart of the select-all + paste: with the whole field
    selected, paste `prefix`, type `polished`, then paste `suffix`. Only the
    polished text is typed - retyping the untouched text around it would be slow
    and pointless. Returns False if it stopped before the field was complete.
    """
    assert pyautogui is not None and pyperclip is not None
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]

    def still_focused() -> bool:
        return user32.GetForegroundWindow() == hwnd

    def paste(value: str) -> None:
        pyperclip.copy(value)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(_PASTE_SETTLE_SECONDS)

    if prefix:
        paste(prefix)
    else:
        # Nothing to paste over the selection, so clear it - otherwise a typo on
        # the very first character would leave the old content in place of it.
        pyautogui.press("backspace")

    if not type_text(_normalize_newlines(polished), still_focused=still_focused, speed=speed):
        return False

    if suffix:
        if not still_focused():
            return False
        paste(suffix)
    return True


def wait_for_paste_idle(timeout: float = 2.5) -> None:
    """Block until no paste-back is in flight - its deferred clipboard restore
    included - or `timeout` elapses.

    For hotkey capture, which works the same physical clipboard: started while a
    paste-back still holds it, the capture would read that call's text as the
    captured selection, or have its own restore overwritten by the other's.
    """
    if _paste_lock.acquire(timeout=timeout):
        _paste_lock.release()


def restore_focus_and_paste(
    hwnd: int,
    original: str,
    polished: str,
    *,
    human_type: bool = False,
    typing_speed: float = 1.0,
    on_typing_start: Optional[Callable[[], None]] = None,
) -> PasteOutcome:
    """Replace `original` with `polished` in whatever window `hwnd` refers to.

    With `human_type`, the polished text is typed in character by character
    instead of pasted, with every pause scaled by `typing_speed` (a multiplier
    from `TYPING_SPEEDS`); `on_typing_start` runs once the field's content has been
    verified, right before typing begins.

    Restores the user's clipboard contents afterward, except for
    `PasteOutcome.INTERRUPTED` (see there).
    """
    if not _IS_WIN or not hwnd or pyautogui is None or pyperclip is None:
        return PasteOutcome.FAILED

    # The in-app Alt+Number "Use" shortcut fires on key-down, while Alt may still be
    # physically held - simulating Ctrl+A/C/V before that clears risks it combining
    # into Ctrl+Alt+<key> (see wait_for_keys_released's docstring). A mouse-clicked
    # "Use" holds no key, so this is a no-op there. If Alt is still held once the
    # wait times out, proceeding would risk exactly that corruption, so bail out
    # to the caller's plain-clipboard-copy fallback instead of pasting.
    if not wait_for_keys_released([VK_MENU]):
        logger.warning(
            "Alt still held after timeout - aborting paste-back to avoid corrupting target field"
        )
        return PasteOutcome.FAILED

    if not _paste_lock.acquire(timeout=_PASTE_LOCK_TIMEOUT_SECONDS):
        logger.warning("Another paste-back is still in progress - aborting")
        return PasteOutcome.FAILED

    arm_typing()
    bring_to_foreground(hwnd)
    time.sleep(0.05)
    if ctypes.windll.user32.GetForegroundWindow() != hwnd:  # type: ignore[attr-defined]
        logger.warning("Could not bring original window to foreground for paste-back")
        _paste_lock.release()
        return PasteOutcome.FAILED

    try:
        original_clipboard = pyperclip.paste()
    except Exception as e:
        logger.warning(f"Failed to read clipboard before paste-back - aborting: {e}")
        _paste_lock.release()
        return PasteOutcome.FAILED

    paste_sent = False
    # What the clipboard is left holding once this call is done.
    final_clipboard = original_clipboard or ""
    try:
        pyperclip.copy("")
        pyautogui.hotkey("ctrl", "a")
        # Give the target app time to finish updating its selection before the
        # copy, same as hotkey.py's select-all capture fallback - firing Ctrl+C
        # immediately risks racing an app that processes the select-all
        # asynchronously, returning stale/incomplete clipboard content.
        time.sleep(SELECT_ALL_SETTLE_SECONDS)
        pyautogui.hotkey("ctrl", "c")
        current = poll_clipboard(timeout=0.4)

        match = _find_normalized(current, original)

        if match is None:
            # Can't verify the originally-selected text is still there unchanged
            # (user edited the field, app auto-reformatted it, or the read above
            # timed out) - abort rather than overwrite the whole field with just
            # the polished text. Caller falls back to a plain clipboard copy.
            logger.warning(
                "Original selection no longer found in the field's live text - "
                "aborting paste-back to avoid overwriting unrelated content"
            )
            if ctypes.windll.user32.GetForegroundWindow() == hwnd:  # type: ignore[attr-defined]
                # The Ctrl+A above left the whole field selected - collapse
                # that selection so a stray keystroke afterward doesn't wipe
                # the field, rather than leaving everything highlighted with
                # no indication the paste-back was aborted.
                pyautogui.press("home")
            return PasteOutcome.FAILED

        # Splice around the matched span in `current`'s own, unmodified
        # coordinates so any text outside the match - including its original
        # line-ending convention - is preserved exactly, not just the parts
        # normalization happened to leave alone.
        start, end = match
        replacement = current[:start] + polished + current[end:]

        # Focus may have drifted away from hwnd during the read above (another
        # window stealing foreground, a notification, etc.) - re-check right
        # before the destructive select-all+paste rather than trusting the
        # foreground check from ~half a second earlier.
        if ctypes.windll.user32.GetForegroundWindow() != hwnd:  # type: ignore[attr-defined]
            logger.warning("Foreground window changed before paste-back - aborting")
            return PasteOutcome.FAILED

        if human_type:
            if stop_requested():
                # A hotkey fired while the field was being read: its capture is
                # about to work this same window, so don't start rewriting it.
                logger.info("Stop requested before human typing began - aborting")
                return PasteOutcome.FAILED
            if on_typing_start is not None:
                on_typing_start()
            pyautogui.hotkey("ctrl", "a")
            # From here on the field is being rewritten piece by piece, so the
            # clipboard restore is always the delayed kind, and stopping early -
            # an exception included (e.g. pyautogui's mouse-in-corner fail-safe,
            # which a typing run is long enough to trip) - leaves it incomplete.
            paste_sent = True
            try:
                completed = _type_replacement(
                    hwnd, current[:start], polished, current[end:], typing_speed
                )
            except Exception as e:
                logger.warning(f"Human typing failed part-way: {type(e).__name__}: {e}")
                completed = False
            if not completed:
                final_clipboard = replacement
                return PasteOutcome.INTERRUPTED
            logger.debug("Typed via simulated keystrokes")
            return PasteOutcome.PASTED

        pyperclip.copy(replacement)
        pyautogui.hotkey("ctrl", "a")
        pyautogui.hotkey("ctrl", "v")
        paste_sent = True
        logger.debug("Pasted via clipboard/simulated Ctrl+V")
        return PasteOutcome.PASTED
    finally:
        _finish_restore(final_clipboard, delayed=paste_sent)
