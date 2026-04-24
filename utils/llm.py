from __future__ import annotations

import json
import os
from typing import Any, Callable, Optional

from ai_multi_agent_task_automation_system.utils.logger import configure_logger, log_agent_step

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - handled at runtime
    OpenAI = None


class LLMGateway:
    def __init__(self, provider: str = "openai", model: Optional[str] = None) -> None:
        self.logger = configure_logger("multi_agent_system.llm")
        self.provider = provider
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(api_key=self.api_key) if self.api_key and OpenAI else None

    @property
    def is_enabled(self) -> bool:
        return self.client is not None

    def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        fallback: Callable[[], str],
    ) -> str:
        if not self.is_enabled:
            log_agent_step(self.logger, "LLM", "fallback", "OPENAI_API_KEY not found. Using local deterministic response.")
            return fallback()

        prompt = f"SYSTEM:\n{system_prompt}\n\nUSER:\n{user_prompt}"
        log_agent_step(self.logger, "LLM", "request", f"Calling {self.provider} model {self.model}")

        response = self.client.responses.create(
            model=self.model,
            input=prompt,
        )
        return response.output_text.strip()

    def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        fallback: Callable[[], Any],
    ) -> Any:
        raw_text = self.generate_text(
            system_prompt=system_prompt,
            user_prompt=f"{user_prompt}\n\nReturn valid JSON only.",
            fallback=lambda: json.dumps(fallback()),
        )
        try:
            return json.loads(self._strip_code_fence(raw_text))
        except json.JSONDecodeError:
            log_agent_step(self.logger, "LLM", "fallback", "Model output was not valid JSON. Using deterministic fallback.")
            return fallback()

    @staticmethod
    def _strip_code_fence(text: str) -> str:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
        return cleaned.strip()

