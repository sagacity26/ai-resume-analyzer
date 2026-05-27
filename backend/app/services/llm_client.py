"""LLM client.

We use Aliyun DashScope's OpenAI-compatible endpoint, which means we can
talk to Qwen models through the standard `openai` Python SDK. This keeps
the code portable — swap base_url + api_key + model and it runs against
OpenAI, OpenRouter, etc.

Why OpenAI-compatible:
  - One SDK to learn
  - JSON mode (`response_format={"type": "json_object"}`) supported
  - Easy to mock in tests
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional, Type, TypeVar

from openai import APIError, APITimeoutError, OpenAI, RateLimitError
from pydantic import BaseModel, ValidationError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import get_settings
from app.core.exceptions import LLMError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """Thin wrapper around the OpenAI-compatible client.

    Single responsibility: take a prompt + a Pydantic schema, return a
    validated model instance — or raise LLMError.
    """

    def __init__(self) -> None:
        s = get_settings()
        if not s.dashscope_api_key:
            logger.warning(
                "DASHSCOPE_API_KEY is empty — LLM calls will fail at request time"
            )
        self._client = OpenAI(
            api_key=s.dashscope_api_key or "missing",
            base_url=s.dashscope_base_url,
            timeout=s.llm_timeout_seconds,
            max_retries=0,  # we handle retries via tenacity for visibility
        )
        self._model = s.dashscope_model
        self._max_retries = s.llm_max_retries

    def extract_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_model: Type[T],
        temperature: float = 0.1,
    ) -> T:
        """Call the LLM in JSON mode and validate the response.

        - `system_prompt` describes the task and embeds the JSON schema.
        - `user_prompt` carries the actual content (resume / JD text).
        - `schema_model` is the Pydantic class the response must conform to.
        """
        raw = self._call_with_retry(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            logger.error("LLM returned non-JSON (first 200 chars): %s", raw[:200])
            raise LLMError(
                "LLM response was not valid JSON",
                detail={"raw_preview": raw[:200]},
            ) from exc

        try:
            return schema_model.model_validate(parsed)
        except ValidationError as exc:
            logger.error("LLM JSON failed schema validation: %s", exc)
            raise LLMError(
                "LLM JSON did not match expected schema",
                detail={"errors": exc.errors()[:5]},
            ) from exc

    def score_qualitatively(
        self, *, system_prompt: str, user_prompt: str
    ) -> Dict[str, Any]:
        """Ask the LLM for a qualitative match score; returns the parsed JSON."""
        raw = self._call_with_retry(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.error("Qualitative score response was not JSON: %s", raw[:200])
            return {}

    # ------------------------------------------------------------------ #
    # internals
    # ------------------------------------------------------------------ #

    def _call_with_retry(
        self, *, messages: List[Dict[str, str]], temperature: float
    ) -> str:
        attempts = self._max_retries + 1

        @retry(
            stop=stop_after_attempt(attempts),
            wait=wait_exponential(multiplier=1, min=1, max=8),
            retry=retry_if_exception_type(
                (APITimeoutError, RateLimitError, APIError)
            ),
            reraise=True,
        )
        def _do() -> str:
            try:
                resp = self._client.chat.completions.create(
                    model=self._model,
                    messages=messages,
                    temperature=temperature,
                    response_format={"type": "json_object"},
                )
            except (APITimeoutError, RateLimitError, APIError) as exc:
                logger.warning("LLM call failed (will retry): %s", exc)
                raise

            content: Optional[str] = resp.choices[0].message.content
            if not content:
                raise LLMError("LLM returned empty content")
            return content

        try:
            return _do()
        except (APITimeoutError, RateLimitError, APIError) as exc:
            logger.error("LLM call failed after %d attempts: %s", attempts, exc)
            raise LLMError(
                f"LLM provider error: {type(exc).__name__}",
                detail=str(exc)[:200],
            ) from exc


# Module-level singleton — cheap to keep, expensive to re-create
_client_instance: Optional[LLMClient] = None


def get_llm() -> LLMClient:
    global _client_instance
    if _client_instance is None:
        _client_instance = LLMClient()
    return _client_instance
