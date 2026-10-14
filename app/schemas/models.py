from datetime import datetime
from enum import StrEnum
from typing import Literal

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


# "api_key": an OpenAI-compatible endpoint (base URL + key + model).
# "claude_local": the locally installed, signed-in `claude` binary via the Claude Agent SDK.
AuthMethod = Literal["api_key", "claude_local"]


class AppConfig(BaseModel):
    auth_method: AuthMethod = "api_key"
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    api_key: str = ""
    claude_model: str = "haiku"
    output_language: str = "English"
    context: str = ""

    @property
    def missing_api_key(self) -> bool:
        """True when the chosen method needs an API key and none is set."""
        return self.auth_method == "api_key" and not self.api_key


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
