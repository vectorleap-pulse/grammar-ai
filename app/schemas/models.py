from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class Tone(StrEnum):
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    CHATTING = "chatting"
    FORMAL = "formal"
    FRIENDLY = "friendly"
    EMPATHETIC = "empathetic"
    ASSERTIVE = "assertive"
    DIPLOMATIC = "diplomatic"


class Goal(StrEnum):
    INFORM = "inform"
    PERSUADE = "persuade"
    REASSURE = "reassure"
    MOTIVATE = "motivate"
    CLARIFY = "clarify"
    APOLOGIZE = "apologize"
    REQUEST = "request"
    ACKNOWLEDGE = "acknowledge"
    ENGAGE = "engage"
    REVIEW = "review"
    CLEAN = "clean"


class AuthMethod(StrEnum):
    # An OpenAI-compatible endpoint (base URL + key + model).
    API_KEY = "api_key"
    # The locally installed, signed-in `claude` binary via the Claude Agent SDK.
    CLAUDE_LOCAL = "claude_local"

    @classmethod
    def parse(cls, value: object) -> "AuthMethod":
        """`value` as a member; unknown or missing (an older DB, a stale page's payload)
        falls back to the default."""
        return cls(value) if isinstance(value, str) and value in cls else cls.API_KEY


class ClaudeModel(StrEnum):
    """Local Claude models offered in Settings: Claude Code aliases, which the CLI
    resolves to the current model of each family. Fastest first."""

    HAIKU = "haiku"
    SONNET = "sonnet"
    OPUS = "opus"

    @classmethod
    def parse(cls, value: object) -> "ClaudeModel":
        """`value` as a member; unknown or missing falls back to the default."""
        return cls(value) if isinstance(value, str) and value in cls else cls.HAIKU


class ClaudeErrorKind(StrEnum):
    """What went wrong in a failed local Claude call (see claude_local.ClaudeLocalError)."""

    # No usable `claude.exe`.
    NOT_FOUND = "not_found"
    # The CLI is not signed in, or its login was rejected.
    AUTH = "auth"


class AppConfig(BaseModel):
    auth_method: AuthMethod = AuthMethod.API_KEY
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    api_key: str = ""
    claude_model: ClaudeModel = ClaudeModel.HAIKU
    output_language: str = "English"
    context: str = ""

    @property
    def missing_api_key(self) -> bool:
        """True when the chosen method needs an API key and none is set."""
        return self.auth_method == AuthMethod.API_KEY and not self.api_key


class PolishedText(BaseModel):
    tone: Tone
    goal: Goal
    text: str


class HistoryEntry(BaseModel):
    id: int
    original_text: str
    polished_text: str
    tone: str
    goal: str = ""
    used_at: datetime
