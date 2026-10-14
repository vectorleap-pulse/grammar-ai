"""Local Claude backend: runs Polish/Translate prompts through the Claude Agent SDK,
driving the user's own installed and signed-in `claude` binary (Claude Code).

The app stores no key for this backend - the CLI uses whatever login it already
has (subscription or console key). Imported lazily by `llm.py`, so the SDK and its
dependencies only load once the user actually picks this method.
"""

import asyncio
import concurrent.futures
import shutil
import tempfile
import threading
from collections import OrderedDict
from collections.abc import Coroutine
from pathlib import Path
from typing import Any, Optional

import anyio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ClaudeSDKError,
    CLINotFoundError,
    ResultError,
    ResultMessage,
    TextBlock,
)
from claude_agent_sdk._internal.transport import subprocess_cli
from loguru import logger

from app.core.llm import Cancelled, CancelToken
from app.schemas.models import ClaudeErrorKind, ClaudeModel


class ClaudeLocalError(Exception):
    """A local Claude call that failed. `kind` says what went wrong when it is a
    known case, else None. `status_code` mirrors the failing API call's HTTP status when the
    CLI reported one, so the generic rate-limit/not-found mapping applies too.
    """

    def __init__(
        self,
        message: str,
        kind: Optional[ClaudeErrorKind] = None,
        status_code: Optional[int] = None,
    ) -> None:
        super().__init__(message)
        self.kind = kind
        self.status_code = status_code


# subprocess.CREATE_NO_WINDOW, spelled out: the stdlib only defines it on Windows, and
# CI type-checks on Linux.
_CREATE_NO_WINDOW = 0x08000000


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
        kwargs["creationflags"] = kwargs.get("creationflags", 0) | _CREATE_NO_WINDOW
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


def _options(system_prompt: str, model: ClaudeModel, cli_path: str) -> ClaudeAgentOptions:
    # A bare completion, one turn per request: no tools, no user/project settings, CLAUDE.md
    # or MCP servers, and a scratch working directory - the model only rewrites text.
    return ClaudeAgentOptions(
        cli_path=cli_path,
        system_prompt=system_prompt,
        model=model.value,
        tools=[],
        max_turns=1,
        setting_sources=[],
        strict_mcp_config=True,
        # Sentence polishing needs no reasoning: thinking off, lowest effort.
        thinking={"type": "disabled"},
        effort="low",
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
    return ClaudeLocalError(text, ClaudeErrorKind.AUTH if auth else None, status)


async def _ask(client: ClaudeSDKClient, prompt: str) -> str:
    await client.query(prompt)
    texts: list[str] = []
    result: Optional[str] = None
    async for message in client.receive_response():
        if isinstance(message, AssistantMessage):
            texts.extend(b.text for b in message.content if isinstance(b, TextBlock))
        elif isinstance(message, ResultMessage):
            if message.is_error:
                raise _error_from_result(message)
            result = message.result
    return result or "".join(texts)


async def _close(client: ClaudeSDKClient) -> None:
    try:
        await client.disconnect()
    except Exception as e:
        logger.debug(f"closing claude process failed: {e}")


# (cli_path, model, system_prompt): a warm process is only reusable for the exact
# options it was started with.
_Key = tuple[str, ClaudeModel, str]

# Idle processes kept warm - one each for Polish's and Translate's system prompt.
# Each holds a few hundred MB, so a third key evicts the least recently used.
_MAX_IDLE = 2

# Sent once to every new process before it goes idle. A /clear alone doesn't do:
# measured, the first real request on a process is still ~1s slower until one API
# round trip has gone through it (connection setup and lazy CLI init), so a tiny
# real request takes that hit up front, then /clear drops it from the history.
_PRIME_PROMPT = "Reply with exactly: OK"


def _log_prewarm_failure(task: "asyncio.Task[ClaudeSDKClient]") -> None:
    # Retrieving the exception also keeps asyncio from warning that it was never
    # retrieved, when no call ever comes to take this process.
    if not task.cancelled() and task.exception() is not None:
        logger.warning(f"Pre-warming claude failed: {task.exception()}")


class _Pool:
    """Keeps `claude.exe` processes started, primed and idle, so a call skips the
    CLI's startup (~2s) and first-request overhead (~1s) and pays only for the API
    round trip.

    Every process serves one call at a time and gets `/clear`ed before going back
    idle, so no call ever sees another's conversation (the CLI keeps history per
    process; the SDK's `session_id` does not separate it). The `/clear` runs in the
    background after the reply is returned, off the caller's critical path.

    All state lives on a private event loop in a daemon thread - an SDK client is
    bound to the loop it connected on - and is touched only from that loop.
    Callers submit coroutines from their own threads via `submit()`.
    """

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._loop.run_forever, name="claude-local", daemon=True).start()
        # Per key, a task resolving to an idle client once it has started and been
        # primed (or cleared after its last call).
        self._idle: OrderedDict[_Key, asyncio.Task[ClaudeSDKClient]] = OrderedDict()

    def submit(self, coro: Coroutine[Any, Any, str]) -> "concurrent.futures.Future[str]":
        return asyncio.run_coroutine_threadsafe(coro, self._loop)

    def prewarm(self, key: _Key) -> None:
        """Start an idle process for `key` in the background, if none is parked."""
        self._loop.call_soon_threadsafe(self._prewarm, key)

    def _prewarm(self, key: _Key) -> None:
        if key not in self._idle:
            ready = self._loop.create_task(self._start(key, prime=True))
            ready.add_done_callback(_log_prewarm_failure)
            self._park(key, ready)

    def _park(self, key: _Key, ready: "asyncio.Task[ClaudeSDKClient]") -> None:
        old = self._idle.pop(key, None)
        if old is not None:
            self._discard_when_ready(old)
        self._idle[key] = ready
        while len(self._idle) > _MAX_IDLE:
            _, evicted = self._idle.popitem(last=False)
            self._discard_when_ready(evicted)

    def _discard_when_ready(self, ready: "asyncio.Task[ClaudeSDKClient]") -> None:
        def done(task: "asyncio.Task[ClaudeSDKClient]") -> None:
            if not task.cancelled() and task.exception() is None:
                self._loop.create_task(_close(task.result()))

        ready.add_done_callback(done)

    async def _start(self, key: _Key, prime: bool) -> ClaudeSDKClient:
        cli_path, model, system_prompt = key
        client = ClaudeSDKClient(_options(system_prompt, model, cli_path))
        try:
            await client.connect()
            if prime:
                await _ask(client, _PRIME_PROMPT)
                await _ask(client, "/clear")
        except BaseException:
            await _close(client)
            raise
        return client

    async def _recycle(self, client: ClaudeSDKClient) -> ClaudeSDKClient:
        try:
            await _ask(client, "/clear")
        except BaseException:
            await _close(client)
            raise
        return client

    async def _take(self, key: _Key) -> Optional[ClaudeSDKClient]:
        """The idle client for `key`, or None if there is none or it failed."""
        ready = self._idle.pop(key, None)
        if ready is None:
            return None
        try:
            # shield: a cancelled call must not kill the warm process it waited on.
            return await asyncio.shield(ready)
        except asyncio.CancelledError:
            # Put it back unless it failed: a process that finished starting just as
            # the call was cancelled would otherwise never be closed.
            if not ready.done() or (not ready.cancelled() and ready.exception() is None):
                self._park(key, ready)
            raise
        except Exception as e:
            logger.info(f"warm claude process unusable, starting a new one: {e}")
            return None

    async def run(self, key: _Key, prompt: str, keep: bool = True, warm: bool = True) -> str:
        client = await self._take(key) if keep and warm else None
        reused = client is not None
        if client is None:
            # Cold path: priming here would only delay this call.
            client = await self._start(key, prime=False)
        try:
            text = await _ask(client, prompt)
        except asyncio.CancelledError:
            # Mid-reply: the process can't be cleanly reused - kill it, warm another.
            self._loop.create_task(_close(client))
            if keep:
                self._prewarm(key)
            raise
        except Exception as e:
            self._loop.create_task(_close(client))
            # A warm process that died while idle fails at the transport, not with
            # an error result: retry once on a fresh one.
            if reused and not isinstance(e, (ResultError, ClaudeLocalError)):
                logger.info(f"warm claude process failed ({e}), retrying on a new one")
                return await self.run(key, prompt, keep, warm=False)
            raise
        if keep:
            self._park(key, self._loop.create_task(self._recycle(client)))
        else:
            self._loop.create_task(_close(client))
        return text

    def close(self, timeout: float = 3.0) -> None:
        """Terminate every idle process; the pool stays usable. Needed at app
        shutdown, which hard-exits (`os._exit`) without running atexit, where the SDK
        would kill its children, and when Settings switch to the API key method."""

        async def close_all() -> str:
            idle = list(self._idle.values())
            self._idle.clear()
            for ready in idle:
                ready.cancel()
            for ready in idle:
                try:
                    await _close(await ready)
                except BaseException:
                    pass
            return ""

        try:
            self.submit(close_all()).result(timeout)
        except Exception as e:
            logger.debug(f"closing idle claude processes failed: {e}")


_pool: Optional[_Pool] = None
_pool_lock = threading.Lock()


def _get_pool() -> _Pool:
    global _pool
    with _pool_lock:
        if _pool is None:
            _pool = _Pool()
        return _pool


def _key(system_prompt: str, model: ClaudeModel) -> _Key:
    cli_path = find_claude_cli()
    if cli_path is None:
        raise ClaudeLocalError(
            "claude.exe was not found on PATH or in ~/.local/bin", ClaudeErrorKind.NOT_FOUND
        )
    return (cli_path, model, system_prompt)


def prewarm(system_prompt: str, model: ClaudeModel) -> None:
    """Start a process for this system prompt and model in the background, so the
    first call with them is already warm. No-op if Claude Code isn't installed."""
    try:
        _get_pool().prewarm(_key(system_prompt, model))
    except ClaudeLocalError:
        pass


def shutdown() -> None:
    if _pool is not None:
        _pool.close()


def complete(
    system_prompt: str,
    prompt: str,
    model: ClaudeModel,
    cancel: Optional[CancelToken] = None,
    keep: bool = True,
) -> str:
    """Run one prompt through the local `claude` binary and return its reply text.

    Blocking: the call runs on the pool's event loop while the calling (worker)
    thread waits. Raises `Cancelled` if `cancel` fires mid-call - that cancels the
    task, and the process it was using is terminated. `keep=False` uses a one-off
    process that is neither taken from nor returned to the pool.
    """
    pool = _get_pool()
    future = pool.submit(pool.run(_key(system_prompt, model), prompt, keep))
    try:
        if cancel is not None:

            def close() -> None:
                future.cancel()

            cancel.attach(close)
        result = future.result()
    except (concurrent.futures.CancelledError, asyncio.CancelledError) as e:
        raise Cancelled() from e
    except CLINotFoundError as e:
        raise ClaudeLocalError(str(e), ClaudeErrorKind.NOT_FOUND) from e
    except ResultError as e:
        raise _error_from_result(e) from e
    except ClaudeSDKError as e:
        raise ClaudeLocalError(str(e)) from e
    finally:
        if cancel is not None:
            cancel.detach()

    if cancel is not None and cancel.cancelled:
        raise Cancelled()
    return result


def check_connection(model: ClaudeModel) -> tuple[bool, str]:
    """Probe the binary and its login with a minimal prompt, on a one-off process
    so the probe's system prompt doesn't take a slot in the warm pool."""
    try:
        complete("Reply with exactly: OK", "ping", model, keep=False)
        return True, f"Connection OK ({find_claude_cli()})"
    except ClaudeLocalError as e:
        logger.warning(f"Local Claude check failed: {e}")
        return False, str(e)
    except Exception as e:
        return False, f"Unexpected error: {e}"
