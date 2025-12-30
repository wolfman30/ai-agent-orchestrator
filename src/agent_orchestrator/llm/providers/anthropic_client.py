"""Anthropic Claude API client implementation."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

import anthropic

from ..client import ChatMessage, ChatRole, LLMRequest, LLMResponse, TokenUsage
from ..retry import with_retry

if TYPE_CHECKING:
    pass


class AnthropicClient:
    """Direct Anthropic API client for Claude models."""

    def __init__(
        self,
        api_key: str,
        default_model: str = "claude-sonnet-4-20250514",
        timeout: float = 120.0,
    ):
        """
        Initialize the Anthropic client.

        Args:
            api_key: Anthropic API key.
            default_model: Default model to use for completions.
            timeout: Request timeout in seconds.
        """
        if not api_key:
            raise ValueError("Anthropic API key is required")

        self.client = anthropic.AsyncAnthropic(api_key=api_key, timeout=timeout)
        self.default_model = default_model

    @property
    def provider_name(self) -> str:
        """Return the provider identifier."""
        return "anthropic"

    @with_retry(max_attempts=3, base_delay=1.0, retryable_exceptions=(anthropic.APIError,))
    async def complete(self, request: LLMRequest) -> LLMResponse:
        """
        Execute a completion request.

        Args:
            request: The LLM request to execute.

        Returns:
            LLMResponse with the generated text and usage stats.
        """
        model = request.model or self.default_model
        start_time = time.time()

        # Build messages list, filtering out system messages
        messages = []
        for msg in request.messages:
            if msg.role == ChatRole.SYSTEM:
                continue  # System messages go in the system parameter
            messages.append({"role": msg.role.value, "content": msg.content})

        # Build system prompt
        system_parts = list(request.system)  # Explicit system prompts
        for msg in request.messages:
            if msg.role == ChatRole.SYSTEM:
                system_parts.append(msg.content)

        system = "\n\n".join(system_parts) if system_parts else None

        # Make the API call
        response = await self.client.messages.create(
            model=model,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            top_p=request.top_p if request.top_p != 1.0 else anthropic.NOT_GIVEN,
            system=system if system else anthropic.NOT_GIVEN,
            messages=messages,
            stop_sequences=request.stop_sequences if request.stop_sequences else anthropic.NOT_GIVEN,
        )

        latency_ms = (time.time() - start_time) * 1000

        # Extract text from response
        text = ""
        for block in response.content:
            if hasattr(block, "text"):
                text += block.text

        return LLMResponse(
            text=text,
            usage=TokenUsage(
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
                total_tokens=response.usage.input_tokens + response.usage.output_tokens,
            ),
            stop_reason=response.stop_reason or "",
            model=model,
            request_id=response.id,
            latency_ms=latency_ms,
        )
