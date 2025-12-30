"""LLM client abstraction and types."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol, runtime_checkable


class ChatRole(str, Enum):
    """Role of a message in a conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass
class ChatMessage:
    """A message in a conversation."""

    role: ChatRole
    content: str
    name: str | None = None  # For multi-agent identification
    metadata: dict = field(default_factory=dict)


@dataclass
class TokenUsage:
    """Token usage statistics from an LLM response."""

    input_tokens: int
    output_tokens: int
    total_tokens: int


@dataclass
class LLMRequest:
    """Request to an LLM provider."""

    model: str
    messages: list[ChatMessage]
    system: list[str] = field(default_factory=list)
    max_tokens: int = 4096
    temperature: float = 0.7
    top_p: float = 1.0
    stop_sequences: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


@dataclass
class LLMResponse:
    """Response from an LLM provider."""

    text: str
    usage: TokenUsage
    stop_reason: str
    model: str
    request_id: str = ""
    latency_ms: float = 0.0


@runtime_checkable
class LLMClient(Protocol):
    """Protocol for LLM clients - allows swapping providers."""

    async def complete(self, request: LLMRequest) -> LLMResponse:
        """Execute a completion request."""
        ...

    @property
    def provider_name(self) -> str:
        """Return the provider identifier."""
        ...
