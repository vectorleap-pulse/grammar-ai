"""Python <-> JS bridge exposed to the pywebview window as `pywebview.api`.

All methods here are called from app/ui/webview/web/app.js via the pywebview
js_api proxy, adapting business logic (LLM calls, storage, i18n, hotkey capture)
to a request/response + push-update shape a webview frontend can consume.
"""

import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any, Optional

import webview
from loguru import logger
from openai import APIConnectionError

from app.config import (
    APP_NAME,
    DEFAULT_TYPING_SPEED,
    GOALS,
    GOALS_PRESET_DEFAULT,
    GOALS_PRESET_MIN,
    HOTKEY,
    LOG_PATH,
    OUTPUT_LANGUAGES,
    TONES,
    TRANSLATE_HOTKEY,
    TYPING_SPEEDS,
    UI_LANGUAGES,
    UPDATE_CHECK_INTERVAL_MS,
)
from app.core import single_instance, updater
from app.core.autorun import configure_autorun
from app.core.focus import PasteOutcome, bring_to_foreground, restore_focus_and_paste
from app.core.hotkey import MOD_ALT, MOD_CONTROL, HotkeyManager
from app.core.llm import (
    Cancelled,
    CancelToken,
    check_connection,
    polish_text,
    prewarm,
    translate_text,
)
from app.core.llm import shutdown as shutdown_llm
from app.db.database import (
    clear_history,
    get_history_count,
    load_autorun,
    load_config,
    load_history,
    load_human_type,
    load_human_written,
    load_selected_goals,
    load_selected_tone,
    load_theme,
    load_translate_language,
    load_typing_speed,
    load_ui_language,
    save_autorun,
    save_config,
    save_history,
    save_human_type,
    save_human_written,
    save_selected_goals,
    save_selected_tone,
    save_theme,
    save_translate_language,
    save_typing_speed,
    save_ui_language,
)
from app.i18n import Msg, goal_description, goal_name, t, tone_name
from app.schemas.models import AppConfig, AuthMethod, ClaudeErrorKind, ClaudeModel, Goal, Tone

try:
    import pyperclip
except ImportError:  # pragma: no cover - Windows-only runtime dependency
    pyperclip = None  # type: ignore[assignment]


_TYPING_SPEED_LABELS = {
    "normal": Msg.TYPING_SPEED_NORMAL,
    "fast": Msg.TYPING_SPEED_FAST,
    "super_fast": Msg.TYPING_SPEED_SUPER_FAST,
}

_CLAUDE_MODEL_DESCRIPTIONS = {
    ClaudeModel.HAIKU: Msg.CLAUDE_MODEL_HAIKU,
    ClaudeModel.SONNET: Msg.CLAUDE_MODEL_SONNET,
    ClaudeModel.OPUS: Msg.CLAUDE_MODEL_OPUS,
}

# How long a hotkey capture waits for the page to finish loading before giving up.
_PAGE_READY_TIMEOUT_SECONDS = 15.0


def _llm_error_summary(exc: Exception) -> str:
    """What went wrong and what to do about it, in the UI language, or "" for a
    failure with no known cause."""
    status = getattr(exc, "status_code", None)
    # Local Claude errors carry a `kind` (see claude_local.ClaudeLocalError) - read
    # off the instance so this module never has to import the SDK.
    kind = getattr(exc, "kind", None)
    if isinstance(exc, json.JSONDecodeError):
        return t(Msg.ERR_BAD_RESPONSE)
    if kind == ClaudeErrorKind.NOT_FOUND:
        return t(Msg.ERR_CLAUDE_NOT_FOUND)
    if kind == ClaudeErrorKind.AUTH:
        return t(Msg.ERR_CLAUDE_AUTH)
    if status in (401, 403):
        return t(Msg.ERR_AUTH)
    if status == 404:
        return t(Msg.ERR_NOT_FOUND)
    if status == 429:
        return t(Msg.ERR_RATE_LIMIT)
    if isinstance(exc, APIConnectionError):
        return t(Msg.ERR_CONNECTION)
    return ""


def _describe_llm_error(exc: Exception) -> str:
    """Error text for the page: `_llm_error_summary()`, followed by the provider's
    own message when there is one.

    `str(exc)` alone is the SDK's debugging form (`Error code: 401 - {'error': ...}`)
    or, for a reply that isn't the JSON Polish asked for, a parser position.
    """
    if isinstance(exc, json.JSONDecodeError):
        return t(Msg.ERR_BAD_RESPONSE)
    summary = _llm_error_summary(exc)

    body = getattr(exc, "body", None)
    detail = ""
    if isinstance(body, dict):
        error = body.get("error")
        detail = (
            (error.get("message") if isinstance(error, dict) else None) or body.get("message") or ""
        )
    if not isinstance(detail, str) or not detail:
        detail = "" if isinstance(exc, APIConnectionError) and summary else str(exc)
    return "\n\n".join(part for part in (summary, detail) if part)


def _js(value: Any) -> str:
    """Safely embed a Python value as a JS expression argument."""
    return json.dumps(value)


class Api:
    def __init__(self, version: str) -> None:
        self._version = version
        self._window: Optional[webview.Window] = None
        self._tray_icon: Any = None
        self._config: AppConfig = load_config()
        self._downloaded_installer_path: Optional[Path] = None
        self._notified_update_version: Optional[str] = None
        self._update_check_stop = threading.Event()
        self._update_check_thread: Optional[threading.Thread] = None
        self._restarting = False
        # The one polish/translate call allowed to be in flight: its kind
        # ("polish"/"translate") and the token that terminates it.
        self._job_lock = threading.Lock()
        self._job: Optional[tuple[str, CancelToken]] = None
        self._polish_hotkey = HotkeyManager(
            self._on_polish_hotkey,
            modifiers=MOD_CONTROL | MOD_ALT,
            vk=ord("S"),
            description=HOTKEY,
        )
        self._translate_hotkey = HotkeyManager(
            self._on_translate_hotkey,
            modifiers=MOD_CONTROL | MOD_ALT,
            vk=ord("D"),
            description=TRANSLATE_HOTKEY,
        )

    def attach_window(self, window: webview.Window) -> None:
        self._window = window
        self._polish_hotkey.enable()
        self._translate_hotkey.enable()
        threading.Thread(target=self._poll_show_signal, daemon=True).start()
        self._prewarm_llm()

        if self._update_check_thread is not None and self._update_check_thread.is_alive():
            self._update_check_stop.set()

        self._update_check_stop = threading.Event()
        self._update_check_thread = threading.Thread(
            target=self._run_update_check_loop, daemon=True
        )
        self._update_check_thread.start()

    def shutdown(self) -> None:
        self._polish_hotkey.disable()
        self._translate_hotkey.disable()
        self._update_check_stop.set()
        shutdown_llm()

    def _prewarm_llm(self) -> None:
        """Warm local Claude's processes for the current settings (see llm.prewarm).
        On a thread: the first call imports the Claude Agent SDK, which takes a moment.
        """
        config = self._config
        lang_label = load_translate_language()
        threading.Thread(
            target=prewarm,
            args=(config, OUTPUT_LANGUAGES.get(lang_label, lang_label), load_human_written()),
            daemon=True,
        ).start()

    @property
    def is_restarting(self) -> bool:
        return self._restarting

    def attach_tray_icon(self, icon: Any) -> None:
        self._tray_icon = icon

    def stop_tray_icon(self) -> None:
        if self._tray_icon is None:
            return
        try:
            self._tray_icon.stop()
        except Exception as exc:
            logger.debug(f"tray icon stop failed: {exc}")
        finally:
            self._tray_icon = None

    def _notify(self, message: str) -> None:
        """Best-effort tray balloon, for news the user must get while the window is hidden."""
        if self._tray_icon is None:
            return
        try:
            self._tray_icon.notify(message, APP_NAME)
        except Exception as exc:
            logger.debug(f"tray notify failed: {exc}")

    def _eval(self, js: str) -> None:
        if self._window is None:
            return
        try:
            self._window.evaluate_js(js)
        except Exception as e:
            logger.debug(f"evaluate_js failed: {e}")

    # ------------------------------------------------------------------ jobs

    def _begin_job(self, kind: str) -> CancelToken:
        """Register a new polish/translate run, terminating whichever one is running.

        Only one run is ever in flight, across both kinds: a new Polish also ends a
        running Translate and vice versa. The run being replaced gets its request
        closed (see CancelToken) and never pushes a result. A replaced run of the
        *other* kind is reported to the page, since nothing else would take that
        tab out of its busy state; a same-kind one needs no report, as the new run
        has already reset that tab.
        """
        token = CancelToken()
        with self._job_lock:
            previous, self._job = self._job, (kind, token)
        if previous is not None:
            prev_kind, prev_token = previous
            prev_token.cancel()
            logger.info(f"Terminated running {prev_kind} for new {kind}")
            if prev_kind != kind:
                self._eval(f"window.onJobCancelled({_js(prev_kind)})")
        return token

    def cancel_job(self, kind: str) -> dict:
        """Terminate the running polish/translate of `kind`, if there is one (Clear)."""
        with self._job_lock:
            job = self._job
            if job is None or job[0] != kind:
                return {"ok": True}
            self._job = None
        job[1].cancel()
        logger.info(f"Terminated running {kind} on request")
        return {"ok": True}

    def _end_job(self, token: CancelToken) -> bool:
        """Retire a finished run. True if it was still the current one - only then
        may its outcome be pushed to the page.

        Deciding this under the same lock `_begin_job()` swaps jobs under is what
        keeps the two consistent: a run either retires here first (so a newer run
        finds nothing to terminate and sends no cancel notice) or is replaced first
        (so it returns False and pushes nothing). Checking `token.cancelled` and
        pushing as two separate steps would let a cancel land in between.
        """
        with self._job_lock:
            if self._job is not None and self._job[1] is token:
                self._job = None
                return True
        return False

    # ------------------------------------------------------------------ hotkeys

    def _on_polish_hotkey(self, text: str) -> None:
        self._deliver_capture("polish", text)

    def _on_translate_hotkey(self, text: str) -> None:
        self._deliver_capture("translate", text)

    def _deliver_capture(self, kind: str, text: str) -> None:
        """Hand a hotkey capture to the page and show the window.

        The hotkeys are live as soon as the window object exists, but the page
        only assigns `window.onHotkeyCapture` once React has mounted - a hotkey
        pressed in the first seconds after launch (routine with autorun's
        `--tray-only` start) would otherwise be dropped with nothing but an
        empty window to show for it. So wait for the handler before pushing.
        """
        self._show_window()
        if self._window is None:
            return
        deadline = time.monotonic() + _PAGE_READY_TIMEOUT_SECONDS
        while True:
            try:
                ready = self._window.evaluate_js("typeof window.onHotkeyCapture === 'function'")
            except Exception as e:
                logger.debug(f"page readiness check failed: {e}")
                ready = False
            if ready:
                break
            if time.monotonic() >= deadline:
                logger.warning(f"Page not ready - dropping {kind} hotkey capture")
                return
            time.sleep(0.2)
        self._eval(f"window.onHotkeyCapture({_js(kind)}, {_js(text)})")

    def _show_window(self) -> None:
        if self._window is None:
            return
        try:
            self._window.show()
            self._window.restore()
            # window.show()/restore() alone only un-hide/un-minimize - they don't
            # reliably grab OS foreground focus when called off the hotkey hook's
            # worker thread (see bring_to_foreground's docstring for why).
            bring_to_foreground(self._window.native.Handle.ToInt64())  # type: ignore[attr-defined]
        except Exception as e:
            logger.debug(f"show_window failed: {e}")
        self._focus_page()

    def _focus_page(self) -> None:
        """Put keyboard focus inside the page, not just on the window around it.

        pywebview focuses its WebView2 control once, when the window is first shown.
        After a hide/show (every hotkey use once the app lives in the tray) the
        window comes back as the foreground window but the page itself has no
        focus, so its key handlers - Alt+1..0 to Use a result, Escape to close -
        stay dead until the user clicks into it. Best-effort: this reaches into
        pywebview's WinForms form, which is not public API.
        """
        if self._window is None:
            return
        try:
            from System import Action  # type: ignore[import-not-found]

            form: Any = self._window.native  # type: ignore[attr-defined]

            def focus() -> None:
                form.browser.webview.Focus()

            form.Invoke(Action(focus))
        except Exception as e:
            logger.debug(f"focus_page failed: {e}")
            return
        # Focusing the control makes the browser focus the page's first focusable
        # element (a titlebar button), where a stray Space/Enter would press it.
        # Drop that, leaving the page focused with nothing in particular selected.
        self._eval(
            "(() => { const el = document.activeElement;"
            " if (el && el.tagName === 'BUTTON') el.blur(); })()"
        )

    def _poll_show_signal(self) -> None:
        while True:
            time.sleep(0.5)
            if single_instance.consume_show_signal():
                self._show_window()

    # ------------------------------------------------------------------ bootstrap

    def get_bootstrap(self) -> dict:
        strings = {m.name: t(m) for m in Msg}
        return {
            "version": self._version,
            "appName": APP_NAME,
            "strings": strings,
            "tones": [{"value": tn.value, "label": tone_name(tn)} for tn in TONES],
            "goals": [
                {"value": g.value, "label": goal_name(g), "description": goal_description(g)}
                for g in GOALS
            ],
            "goalPresets": {
                "minimum": [g.value for g in GOALS_PRESET_MIN],
                "default": [g.value for g in GOALS_PRESET_DEFAULT],
                "all": [g.value for g in GOALS],
            },
            "outputLanguages": list(OUTPUT_LANGUAGES.keys()),
            "outputLanguageMap": OUTPUT_LANGUAGES,
            "uiLanguages": list(UI_LANGUAGES.keys()),
            "uiLanguageMap": UI_LANGUAGES,
            "config": self._config.model_dump(mode="json"),
            "selectedTone": load_selected_tone().value,
            "selectedGoals": [g.value for g in load_selected_goals()],
            "translateLanguage": load_translate_language(),
            "uiLanguageCode": load_ui_language(),
            "autorun": load_autorun(),
            "humanType": load_human_type(),
            "humanWritten": load_human_written(),
            "typingSpeed": load_typing_speed(),
            "claudeModels": [
                {
                    "value": model.value,
                    "label": model.value.capitalize(),
                    "description": t(_CLAUDE_MODEL_DESCRIPTIONS[model]),
                }
                for model in ClaudeModel
            ],
            "typingSpeeds": [
                {"value": speed, "label": t(_TYPING_SPEED_LABELS[speed])} for speed in TYPING_SPEEDS
            ],
            "theme": load_theme(),
            "polishHotkey": HOTKEY,
            "translateHotkey": TRANSLATE_HOTKEY,
        }

    # ------------------------------------------------------------------ settings

    @staticmethod
    def _config_from_payload(payload: dict) -> AppConfig:
        label = (payload.get("outputLanguage") or "").strip()
        output_language = OUTPUT_LANGUAGES.get(label, label) or "English"
        return AppConfig(
            auth_method=AuthMethod.parse(payload.get("authMethod")),
            base_url=(payload.get("baseUrl") or "").strip(),
            model=(payload.get("model") or "").strip(),
            api_key=(payload.get("apiKey") or "").strip(),
            claude_model=ClaudeModel.parse(payload.get("claudeModel")),
            output_language=output_language,
            context=(payload.get("context") or "").strip(),
        )

    def save_settings(self, payload: dict) -> dict:
        try:
            config = self._config_from_payload(payload)
        except Exception as e:
            return {"ok": False, "error": str(e)}

        if config.missing_api_key:
            return {"ok": False, "error": t(Msg.API_KEY_REQUIRED)}
        if config.auth_method == AuthMethod.API_KEY and not config.model:
            return {"ok": False, "error": t(Msg.MODEL_REQUIRED)}

        goal_values = payload.get("goals") or []
        goals = [g for g in GOALS if g.value in goal_values]
        if not goals:
            return {"ok": False, "error": t(Msg.SELECT_AT_LEAST_ONE_GOAL)}

        save_config(config)
        save_selected_goals(goals)
        save_translate_language((payload.get("translateLanguage") or "").strip())
        self._config = config

        autorun = bool(payload.get("autorun"))
        save_autorun(autorun)
        configure_autorun(autorun)
        save_human_type(bool(payload.get("humanType")))
        save_human_written(bool(payload.get("humanWritten")))
        typing_speed = payload.get("typingSpeed")
        save_typing_speed(typing_speed if typing_speed in TYPING_SPEEDS else DEFAULT_TYPING_SPEED)

        prev_ui_lang = load_ui_language()
        ui_lang = UI_LANGUAGES.get(payload.get("uiLanguage", ""), "en")
        save_ui_language(ui_lang)

        self._prewarm_llm()
        logger.info("Settings saved and applied")
        return {"ok": True, "restartRequired": ui_lang != prev_ui_lang}

    def test_connection(self, payload: dict) -> dict:
        try:
            return {"ok": True, "message": check_connection(self._config_from_payload(payload))}
        except Exception as e:
            logger.warning(f"Connection test failed: {e}")
            # The same localized cause Polish/Translate show, but one line only: the
            # Settings status line doesn't wrap paragraphs.
            return {"ok": False, "message": _llm_error_summary(e) or str(e)}

    def save_theme_setting(self, theme: str) -> dict:
        try:
            save_theme(theme)
            return {"ok": True}
        except Exception as exc:
            logger.exception("theme save failed")
            return {"ok": False, "error": str(exc)}

    def restart_app(self) -> None:
        # Spawns the replacement process explicitly via subprocess.Popen rather than
        # os.execv: on Windows, os.execv is emulated by the CRT via spawn-and-wait
        # rather than true in-place process replacement (unlike on Unix), and that
        # emulation has been observed to silently fail to hand off to a new process
        # at all when the parent's console is a Git Bash/MSYS shell (a common
        # terminal on Windows dev machines) - the old process just exits and nothing
        # new ever starts, with no error anywhere. subprocess.Popen sidesteps that
        # fragility entirely.
        #
        # Popen happens BEFORE window.destroy(), not after: destroying the window
        # unblocks pywebview's blocking webview.start() call on the *main* thread,
        # letting main() reach its end and the whole process start shutting down
        # naturally - and this method itself normally runs on a background thread
        # (pywebview's JS-bridge dispatch), which Python kills mid-execution the
        # instant the main thread exits, without waiting for it. Spawning the
        # replacement first means it exists as an independent process before
        # anything here can race to end this one - confirmed via a live repro that
        # this ordering matters: with a tray-icon thread also present (as the real
        # app always has), destroy-then-Popen consistently lost that race and the
        # replacement was never created, even though it looked fine without a tray
        # icon. The new process's own webview init still won't happen until after
        # its own Python/import/DB startup, by which point the old window (destroyed
        # right after Popen returns, below) is long gone - so this doesn't reintroduce
        # the WebView2 user-data-folder lock contention that not destroying the
        # window at all originally caused.
        logger.info("restart_app: starting restart sequence")
        self._restarting = True
        self.shutdown()
        self.stop_tray_icon()
        single_instance.release_lock()
        # CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS: Git Bash/MSYS (a common
        # terminal on Windows dev machines) runs launched processes inside a Windows
        # Job Object and a shared console - a plain child inherits both, so it gets
        # silently killed when this parent process exits below (or when the parent
        # shell's console/pty tears down), even though the child is otherwise a fully
        # independent process. Breaking away from the job and detaching from the
        # console (this is a GUI app - it doesn't need one) is what makes it survive.
        # `sys.executable` (python.exe, for a from-source run) is a console-subsystem
        # binary, though - DETACHED_PROCESS only stops it inheriting *our* console, it
        # doesn't stop the CRT from auto-allocating a fresh one the moment anything
        # tries to write to stdout/stderr with no console attached (e.g. main.py's own
        # `logger.add(sys.stderr, ...)`), which is what caused an empty console window
        # to flash up. Redirecting all three standard streams to DEVNULL means that
        # write has somewhere to go that isn't "summon a console."
        try:
            proc = subprocess.Popen(
                [sys.executable, *sys.argv],
                creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB  # type: ignore[attr-defined]
                | subprocess.DETACHED_PROCESS,  # type: ignore[attr-defined]
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            logger.info(f"restart_app: replacement process spawned, pid={proc.pid}")
        except Exception:
            # Logged (not just debug) since this is the one failure mode that would
            # otherwise vanish silently: this runs on pywebview's JS-bridge dispatch,
            # entirely outside main.py's own startup try/except that writes
            # ERROR_LOG_PATH, so an uncaught exception here would never reach either
            # log - pywebview's own bridge dispatcher would catch and swallow it.
            logger.exception("restart_app: failed to spawn replacement process")
        if self._window is not None:
            try:
                self._window.destroy()
            except Exception as exc:
                logger.debug(f"window.destroy failed during restart: {exc}")
        logger.info("restart_app: window destroyed, exiting old process now")
        # Best-effort grace period for the old WebView2 host subprocess to actually
        # release its user-data-folder lock before os._exit (harmless now that Popen
        # already ran, but still avoids leaving the OS a fully torn-down window vs.
        # a still-finishing one to sort out at the same instant as process exit).
        time.sleep(0.3)
        os._exit(0)

    # ------------------------------------------------------------------ polish

    def set_selected_tone(self, tone_value: str) -> None:
        try:
            save_selected_tone(Tone(tone_value))
        except ValueError:
            logger.debug(f"Invalid tone from frontend: {tone_value!r}")

    def polish(self, text: str, tone_value: str) -> dict:
        if not text.strip():
            return {"ok": False, "error": "empty"}
        if self._config.missing_api_key:
            return {"ok": False, "error": "no_api_key"}

        try:
            tone = Tone(tone_value)
        except ValueError:
            tone = TONES[0]

        goals = load_selected_goals()
        config = self._config
        human_written = load_human_written()
        token = self._begin_job("polish")

        def on_result(result) -> None:
            if token.cancelled:
                return
            self._eval(
                f"window.onPolishResult({_js(text)}, "
                f"{_js({'goal': result.goal.value, 'text': result.text, 'tone': tone.value})})"
            )

        def worker() -> None:
            try:
                polish_text(
                    text,
                    tone,
                    config,
                    goals=goals,
                    on_result=on_result,
                    human_written=human_written,
                    cancel=token,
                )
                if self._end_job(token):
                    self._eval(f"window.onPolishDone({_js(text)})")
            except Cancelled:
                logger.info("Polish terminated")
            except Exception as exc:
                logger.error(f"LLM error: {exc}")
                if self._end_job(token):
                    self._eval(
                        f"window.onPolishError({_js(text)}, {_js(_describe_llm_error(exc))})"
                    )
            finally:
                self._end_job(token)

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True}

    def use_polished(self, original: str, tone_value: str, goal_value: str, text: str) -> dict:
        try:
            tone = Tone(tone_value)
            goal = Goal(goal_value)
        except ValueError:
            return {"ok": False}
        save_history(original, text, tone, goal)
        hwnd = self._polish_hotkey.last_hwnd
        # Typing takes a while and the user will want to watch it land, so get this
        # window out of the way as soon as typing is about to start.
        outcome = restore_focus_and_paste(
            hwnd,
            original,
            text,
            human_type=load_human_type(),
            typing_speed=TYPING_SPEEDS[load_typing_speed()],
            on_typing_start=self.hide_to_tray,
        )
        # Not for INTERRUPTED: focus.py already left the full intended field content
        # on the clipboard, which this would replace with just the polished part.
        if outcome is PasteOutcome.FAILED and pyperclip is not None:
            pyperclip.copy(text)
        if outcome is PasteOutcome.INTERRUPTED:
            # This window was hidden when typing started, so its status line alone
            # would leave the half-written field unexplained.
            self._notify(t(Msg.TYPING_INTERRUPTED))
        return {
            "ok": True,
            "pasted": outcome is PasteOutcome.PASTED,
            "interrupted": outcome is PasteOutcome.INTERRUPTED,
        }

    def copy_text(self, text: str) -> dict:
        if pyperclip is not None:
            pyperclip.copy(text)
        return {"ok": True}

    # ------------------------------------------------------------------ translate

    def translate(self, text: str) -> dict:
        if not text.strip():
            return {"ok": False, "error": "empty"}
        config = load_config()
        if config.missing_api_key:
            return {"ok": False, "error": "no_api_key"}

        lang_label = load_translate_language()
        lang = OUTPUT_LANGUAGES.get(lang_label, lang_label)
        human_written = load_human_written()
        token = self._begin_job("translate")

        def worker() -> None:
            try:
                result = translate_text(
                    text, lang, config, human_written=human_written, cancel=token
                )
                if self._end_job(token):
                    self._eval(f"window.onTranslateDone({_js(result)})")
            except Cancelled:
                logger.info("Translate terminated")
            except Exception as exc:
                logger.error(f"Translation error: {exc}")
                if self._end_job(token):
                    self._eval(f"window.onTranslateError({_js(_describe_llm_error(exc))})")
            finally:
                self._end_job(token)

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True}

    # ------------------------------------------------------------------ history

    def get_history(self, page: int, page_size: int) -> dict:
        offset = max(0, page) * page_size
        entries = load_history(limit=page_size, offset=offset)
        return {
            "entries": [
                {
                    "id": e.id,
                    "originalText": e.original_text,
                    "polishedText": e.polished_text,
                    "tone": tone_name(Tone(e.tone))
                    if e.tone in Tone._value2member_map_
                    else e.tone,
                    "goal": goal_name(Goal(e.goal))
                    if e.goal in Goal._value2member_map_
                    else e.goal,
                    "usedAt": e.used_at.strftime("%Y-%m-%d %H:%M"),
                }
                for e in entries
            ],
            "totalCount": get_history_count(),
        }

    def clear_history_action(self) -> dict:
        clear_history()
        return {"ok": True}

    # ------------------------------------------------------------------ updater

    def _run_update_check_loop(self) -> None:
        while not self._update_check_stop.is_set():
            self._check_update_worker()
            self._update_check_stop.wait(UPDATE_CHECK_INTERVAL_MS / 1000.0)

    def _check_update_worker(self) -> None:
        info = updater.check_for_update(self._version)
        if info is None:
            return
        if self._notified_update_version == info.version:
            return
        try:
            downloads_dir = updater.get_downloads_folder()
            path = updater.download_installer(
                info.download_url,
                downloads_dir,
                expected_size=info.size,
                expected_digest=info.digest,
            )
        except Exception as e:
            # Download failures aren't surfaced to the UI - just retried on the next
            # check, same as check_for_update() already does for its own failures.
            logger.warning(f"Update download failed: {e}")
            return
        self._downloaded_installer_path = path
        self._notified_update_version = info.version
        self._eval(f"window.onUpdateAvailable({_js(info.version)})")

    def open_installer_and_quit(self) -> dict:
        if self._downloaded_installer_path is None or not self._downloaded_installer_path.exists():
            # File may have been deleted, moved, or quarantined since the update banner
            # was shown - reset so the next background check re-downloads and
            # re-notifies instead of staying stuck believing this version was handled.
            self._downloaded_installer_path = None
            self._notified_update_version = None
            return {"ok": False}
        updater.open_containing_folder(self._downloaded_installer_path)
        # Deliberately not self.quit_app(): it also force-exits via os._exit() below,
        # but only after a best-effort self._window.destroy() first (which fires
        # pywebview's `closing` event, intercepted into a window.hide() by main.py's
        # handler when autorun is on, before the os._exit() cuts in anyway). Skipping
        # destroy() here avoids that pointless destroy()/hide() detour, since Explorer
        # is about to take focus regardless. os._exit() (not sys.exit()) is used since
        # a background thread calling sys.exit() would only terminate that thread, not
        # the process.
        self.shutdown()
        self.stop_tray_icon()
        single_instance.release_lock()
        os._exit(0)

    def open_url(self, url: str) -> None:
        webbrowser.open(url)

    def open_log(self) -> dict:
        try:
            os.startfile(str(LOG_PATH))  # type: ignore[attr-defined]
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ------------------------------------------------------------------ window / tray

    def close_window(self) -> None:
        if self._window is not None:
            self._window.destroy()

    def hide_to_tray(self) -> None:
        if self._window is not None:
            self._window.hide()

    def quit_app(self) -> None:
        self.shutdown()
        self.stop_tray_icon()
        single_instance.release_lock()
        if self._window is not None:
            try:
                self._window.destroy()
            except Exception as exc:
                logger.debug(f"window.destroy failed during quit: {exc}")
        os._exit(0)
