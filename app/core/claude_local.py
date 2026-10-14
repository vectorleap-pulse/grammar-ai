"""Local Claude backend: runs Polish/Translate prompts through the Claude Agent SDK,
driving the user's own installed and signed-in `claude` binary (Claude Code).

The app stores no key for this backend - the CLI uses whatever login it already
has (subscription or console key). Imported lazily by `llm.py`, so the SDK and its
dependencies only load once the user actually picks this method.
"""

import asyncio
import shutil
import subprocess
import tempfile
from collections.abc import AsyncGenerator
from contextlib import aclosing
from pathlib import Path
from typing import Any, Optional, cast

import anyio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKError,
    CLINotFoundError,
    Message,
    ResultError,
    ResultMessage,
    TextBlock,
    query,
)
from claude_agent_sdk._internal.transport import subprocess_cli
from loguru import logger

from app.core.llm import Cancelled, CancelToken


class ClaudeLocalError(Exception):
    """A local Claude call that failed. `kind` is "not_found" (no usable `claude`
    binary), "auth" (the CLI is not signed in or its login was rejected) or "" for
    anything else. `status_code` mirrors the failing API call's HTTP status when the
    CLI reported one, so the generic rate-limit/not-found mapping applies too.
    """

    def __init__(self, message: str, kind: str = "", status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.kind = kind
        self.status_code = status_code


class _NoWindowAnyio:
    """Stand-in for the `anyio` module inside the SDK's subprocess transport that
    adds CREATE_NO_WINDOW to every process it opens.

    `claude.exe` is a console program. Spawned from the windowed (`--noconsole`)
    build, which has no console to share, Windows would open a fresh console window
    for it on every Polish/Translate. The SDK exposes no creation-flags option, so
    its one `anyio.open_process` call site is routed through here instead; every
    other attribute passes straight through to the real module.
    """

    def __getattr__(self, name: str) -> Any:
        return getattr(anyio, name)

    @staticmethod
    async def open_process(*args: Any, **kwargs: Any) -> Any:
        kwargs["creationflags"] = kwargs.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
        return await anyio.open_process(*args, **kwargs)


subprocess_cli.anyio = _NoWindowAnyio()  # type: ignore[assignment]


def find_claude_cli() -> Optional[str]:
    """Path of the locally installed `claude.exe`, or None.

    Deliberately not the SDK's own lookup, which prefers the CLI bundled inside its
    wheel - the point of this backend is the user's own install and its login. Only
    a native executable qualifies: npm's `claude.cmd` shim can't be spawned directly
    (the SDK refuses batch scripts). Falls back to the native installer's location,
    since a GUI app launched at logon may not see the PATH a terminal does.
    """
    for name in ("claude.exe", "claude"):
        found = shutil.which(name)
        if found and found.lower().endswith(".exe"):
            return found
    default = Path.home() / ".local" / "bin" / "claude.exe"
    return str(default) if default.is_file() else None


def _options(system_prompt: str, model: str, cli_path: str) -> ClaudeAgentOptions:
    # A bare single-turn completion: no tools, no user/project settings, CLAUDE.md
    # or MCP servers, and a scratch working directory - the model only rewrites text.
    return ClaudeAgentOptions(
        cli_path=cli_path,
        system_prompt=system_prompt,
        model=model.strip() or None,
        tools=[],
        max_turns=1,
        setting_sources=[],
        strict_mcp_config=True,
        thinking={"type": "disabled"},
        cwd=tempfile.gettempdir(),
        # The windowed build has no stderr; keep the CLI's diagnostics in the app log.
        stderr=lambda line: logger.debug(f"claude: {line.rstrip()}"),
    )


def _error_from_result(message: ResultMessage | ResultError) -> ClaudeLocalError:
    """Classify a failed run, whether it came back as an error result or the SDK
    raised it as `ResultError` - the same payload either way."""
    text = message.result or "; ".join(message.errors or []) or message.subtype or "error"
    status = message.api_error_status
    lowered = text.lower()
    auth = status in (401, 403) or "login" in lowered or "log in" in lowered
    return ClaudeLocalError(text, "auth" if auth else "", status)


async def _complete(prompt: str, options: ClaudeAgentOptions) -> str:
    texts: list[str] = []
    result: Optional[str] = None
    # aclosing: an error raised mid-stream must still close the SDK's generator (and
    # with it the CLI process) here, not whenever it is garbage-collected later.
    stream = cast(AsyncGenerator[Message, None], query(prompt=prompt, options=options))
    async with aclosing(stream) as messages:
        async for message in messages:
            if isinstance(message, AssistantMessage):
                texts.extend(b.text for b in message.content if isinstance(b, TextBlock))
            elif isinstance(message, ResultMessage):
                if message.is_error:
                    raise _error_from_result(message)
                result = message.result
    return result or "".join(texts)


async def _wait(task: "asyncio.Task[str]") -> str:
    return await task


def complete(
    system_prompt: str,
    prompt: str,
    model: str,
    cancel: Optional[CancelToken] = None,
) -> str:
    """Run one prompt through the local `claude` binary and return its reply text.

    Blocking: runs the SDK's async client on a private event loop in the calling
    (worker) thread. Raises `Cancelled` if `cancel` fires mid-call - cancelling the
    task closes the SDK's transport, which terminates the CLI process. The Runner
    also cancels and awaits anything left over before closing its loop, so no SDK
    cleanup is ever left to run against a closed loop.
    """
    cli_path = find_claude_cli()
    if cli_path is None:
        raise ClaudeLocalError("claude.exe was not found on PATH or in ~/.local/bin", "not_found")

    options = _options(system_prompt, model, cli_path)
    try:
        with asyncio.Runner() as runner:
            loop = runner.get_loop()
            task = loop.create_task(_complete(prompt, options))
            if cancel is not None:

                def close() -> None:
                    if not loop.is_closed():
                        loop.call_soon_threadsafe(task.cancel)

                cancel.attach(close)
            try:
                result = runner.run(_wait(task))
            finally:
                if cancel is not None:
                    cancel.detach()
    except asyncio.CancelledError as e:
        raise Cancelled() from e
    except CLINotFoundError as e:
        raise ClaudeLocalError(str(e), "not_found") from e
    except ResultError as e:
        raise _error_from_result(e) from e
    except ClaudeSDKError as e:
        raise ClaudeLocalError(str(e)) from e

    if cancel is not None and cancel.cancelled:
        raise Cancelled()
    return result


def check_connection(model: str) -> tuple[bool, str]:
    """Probe the binary and its login with a minimal prompt."""
    try:
        complete("Reply with exactly: OK", "ping", model)
        return True, f"Connection OK ({find_claude_cli()})"
    except ClaudeLocalError as e:
        logger.warning(f"Local Claude check failed: {e}")
        return False, str(e)
    except Exception as e:
        return False, f"Unexpected error: {e}"
