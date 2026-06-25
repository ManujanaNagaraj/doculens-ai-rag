"""GPT-4o-mini response generation service.

Handles async OpenAI API calls with streaming support and error handling.
"""

import logging
import asyncio
from typing import AsyncIterator, Optional

from openai import APIConnectionError, APIStatusError, AsyncOpenAI, RateLimitError

from app.core.config import Settings

logger = logging.getLogger(__name__)


class GPTServiceError(RuntimeError):
    """Base exception for GPT response generation failures."""


class GPTServiceRateLimitError(GPTServiceError):
    """Raised when OpenAI rate limits the request."""


class GPTServiceConnectionError(GPTServiceError):
    """Raised when OpenAI cannot be reached."""


class GPTServiceStatusError(GPTServiceError):
    """Raised when OpenAI returns an unsuccessful API status."""


class GPTServiceTimeoutError(GPTServiceError):
    """Raised when OpenAI response generation times out."""


class GPTService:
    """Service for generating responses using GPT-4o-mini.

    Provides both regular and streaming response generation with proper
    error handling and logging.
    """

    def __init__(self, settings: Settings) -> None:
        """Initialize the GPT service with OpenAI client.

        Args:
            settings: Application settings containing OpenAI configuration.

        Raises:
            ValueError: If OpenAI API key is not configured.
        """
        self.settings = settings
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key or "missing-openai-api-key"
        )
        self.model = settings.openai_model
        self.temperature = settings.openai_temperature
        self.max_tokens = settings.openai_max_tokens
        self.timeout_seconds = settings.openai_timeout_seconds

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate a single response from GPT-4o-mini.

        Args:
            system_prompt: The system prompt for the model.
            user_prompt: The user's prompt/question.
            temperature: Optional override for sampling temperature.
            max_tokens: Optional override for max tokens.

        Returns:
            The model's response text.

        Raises:
            APIConnectionError: If connection to OpenAI fails.
            RateLimitError: If rate limit is hit.
            Exception: For other unexpected errors.
        """
        try:
            self._ensure_api_key_configured()
            logger.debug(
                f"Generating response from {self.model}",
                extra={"temperature": temperature or self.temperature},
            )

            response = await asyncio.wait_for(
                self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=temperature or self.temperature,
                    max_tokens=max_tokens or self.max_tokens,
                ),
                timeout=self.timeout_seconds,
            )

            answer = response.choices[0].message.content or ""
            logger.debug(
                "Response generated successfully",
                extra={"tokens_used": response.usage.total_tokens if response.usage else 0},
            )
            return answer

        except RateLimitError as e:
            logger.error(f"OpenAI rate limit exceeded: {e}")
            raise GPTServiceRateLimitError("OpenAI rate limit exceeded") from e
        except APIConnectionError as e:
            logger.error(f"Failed to connect to OpenAI API: {e}")
            raise GPTServiceConnectionError("Failed to connect to OpenAI") from e
        except APIStatusError as e:
            logger.error(f"OpenAI API status error: {e}")
            raise GPTServiceStatusError("OpenAI API returned an error") from e
        except TimeoutError as e:
            logger.error("OpenAI response generation timed out")
            raise GPTServiceTimeoutError("OpenAI response generation timed out") from e
        except Exception as e:
            logger.error(f"Unexpected error generating response: {e}")
            raise GPTServiceError("Unexpected GPT response generation error") from e

    async def generate_response_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """Generate a streaming response from GPT-4o-mini.

        Yields chunks of text as they are received from the API.

        Args:
            system_prompt: The system prompt for the model.
            user_prompt: The user's prompt/question.
            temperature: Optional override for sampling temperature.
            max_tokens: Optional override for max tokens.

        Yields:
            Text chunks from the model's response.

        Raises:
            APIConnectionError: If connection to OpenAI fails.
            RateLimitError: If rate limit is hit.
            Exception: For other unexpected errors.
        """
        try:
            self._ensure_api_key_configured()
            logger.debug(
                f"Generating streaming response from {self.model}",
                extra={"temperature": temperature or self.temperature},
            )

            stream = await asyncio.wait_for(
                self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=temperature or self.temperature,
                    max_tokens=max_tokens or self.max_tokens,
                    stream=True,
                ),
                timeout=self.timeout_seconds,
            )

            async with asyncio.timeout(self.timeout_seconds):
                async for chunk in stream:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content

            logger.debug("Streaming response completed successfully")

        except RateLimitError as e:
            logger.error(f"OpenAI rate limit exceeded during streaming: {e}")
            raise GPTServiceRateLimitError("OpenAI rate limit exceeded") from e
        except APIConnectionError as e:
            logger.error(f"Failed to connect to OpenAI API during streaming: {e}")
            raise GPTServiceConnectionError("Failed to connect to OpenAI") from e
        except APIStatusError as e:
            logger.error(f"OpenAI API status error during streaming: {e}")
            raise GPTServiceStatusError("OpenAI API returned an error") from e
        except TimeoutError as e:
            logger.error("OpenAI streaming response timed out")
            raise GPTServiceTimeoutError("OpenAI streaming response timed out") from e
        except Exception as e:
            logger.error(f"Unexpected error during streaming response: {e}")
            raise GPTServiceError("Unexpected GPT streaming response error") from e

    def _ensure_api_key_configured(self) -> None:
        """Fail at generation time when OpenAI credentials are missing."""

        if not self.settings.openai_api_key:
            raise GPTServiceConnectionError(
                "OpenAI API key is not configured. Set OPENAI_API_KEY."
            )
