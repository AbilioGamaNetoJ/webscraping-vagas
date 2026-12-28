"""Abstract base interface for AI providers."""
from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod


class AIProviderError(RuntimeError):
    """Raised when an AI provider fails or returns invalid structured output."""


def extract_json_object(raw_text: str) -> dict:
    """Parse JSON object from raw model output, stripping markdown fences if present."""
    text = (raw_text or "").strip()
    if not text:
        raise AIProviderError("Resposta vazia do provedor de IA.")

    # Strip ```json ... ``` fences
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Fallback: locate outermost braces
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError as exc:
            raise AIProviderError(f"JSON inválido retornado pela IA: {exc}") from exc

    raise AIProviderError("A IA não retornou um objeto JSON válido.")


class AIProvider(ABC):
    provider_id: str
    label: str
    kind: str  # "cli_subscription" | "api_key"

    @abstractmethod
    def status(self) -> tuple[bool, str, str]:
        """Return (available, detail_message, default_model)."""

    @abstractmethod
    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict,
        model: str | None = None,
        effort: str | None = None,
    ) -> tuple[dict, str]:
        """Return (parsed_json_dict, resolved_model_name)."""
