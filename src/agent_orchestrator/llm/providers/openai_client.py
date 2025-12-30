"""OpenAI GPT API client implementation."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

import openai

from ..client import ChatMessage, ChatRole, LLMRequest, LLMResponse, TokenUsage
from ..retry import with_retry

if TYPE_CHECKING:
    pass


class OpenAIClient:
    """OpenAI GPT client for GPT-4, GPT-4o, and future models."""

    def __init__(
        self,
        api_key: str,
        default_model: str = "gpt-4o",
        timeout: float = 120.0,
    ):
        """
        Initialize the OpenAI client.

        Args:
            api_key: OpenAI API key.
            default_model: Default model to use for completions.
            timeout: Request timeout in seconds.
        """
        if not api_key:
            raise ValueError("OpenAI API key is required")

        self.client = openai.AsyncOpenAI(api_key=api_key, timeout=timeout)
        self.default_model = default_model

    @property
    def provider_name(self) -> str:
        """Return the provider identifier."""
        return "openai"

    @with_retry(max_attempts=3, base_delay=1.0, retryable_exceptions=(openai.APIError,))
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

        # Build messages list
        messages = []

        # Add system messages first
        system_parts = list(request.system)
        for msg in request.messages:
            if msg.role == ChatRole.SYSTEM:
                system_parts.append(msg.content)

        if system_parts:
            messages.append({"role": "system", "content": "\n\n".join(system_parts)})

        # Add conversation messages
        for msg in request.messages:
            if msg.role == ChatRole.SYSTEM:
                continue  # Already handled above
            messages.append({"role": msg.role.value, "content": msg.content})

        # Make the API call
        kwargs = {
            "model": model,
            "messages": messages,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
        }

        if request.top_p != 1.0:
            kwargs["top_p"] = request.top_p

        if request.stop_sequences:
            kwargs["stop"] = request.stop_sequences

        response = await self.client.chat.completions.create(**kwargs)

        latency_ms = (time.time() - start_time) * 1000

        choice = response.choices[0]
        text = choice.message.content or ""

        # Handle usage - may be None for some responses
        usage = response.usage
        if usage:
            token_usage = TokenUsage(
                input_tokens=usage.prompt_tokens,
                output_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens,
            )
        else:
            token_usage = TokenUsage(input_tokens=0, output_tokens=0, total_tokens=0)

        return LLMResponse(
            text=text,
            usage=token_usage,
            stop_reason=choice.finish_reason or "",
            model=model,
            request_id=response.id,
            latency_ms=latency_ms,
        )
