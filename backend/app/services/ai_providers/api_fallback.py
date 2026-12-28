"""API-key fallback providers (Z.ai, OpenAI API, Anthropic API) via httpx."""
from __future__ import annotations

import json

import httpx

from app.config import settings
from app.services.ai_providers.base import AIProvider, AIProviderError, extract_json_object


class OpenAICompatProvider(AIProvider):
    kind = "api_key"

    def __init__(self, provider_id: str, label: str, base_url: str, api_key: str, default_model: str):
        self.provider_id = provider_id
        self.label = label
        self.base_url = base_url
        self.api_key = api_key.strip()
        self.default_model = default_model

    def status(self) -> tuple[bool, str, str]:
        if not self.api_key:
            return False, "API key não configurada no .env.", self.default_model
        return True, f"API key configurada ({self.default_model})", self.default_model

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict,
        model: str | None = None,
        effort: str | None = None,
    ) -> tuple[dict, str]:
        if not self.api_key:
            raise AIProviderError(f"{self.label}: API key não configurada no .env.")

        chosen_model = (model or self.default_model).strip()
        schema_str = json.dumps(json_schema, ensure_ascii=False)
        full_user = (
            f"{user_prompt}\n\n"
            f"Retorne EXCLUSIVAMENTE um objeto JSON válido seguindo estritamente este JSON Schema:\n"
            f"```json\n{schema_str}\n```"
        )

        async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
            resp = await client.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": chosen_model,
                    "temperature": 0.4,
                    "max_tokens": 4096,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": full_user},
                    ],
                },
            )

        if resp.status_code >= 400:
            raise AIProviderError(f"{self.label} HTTP {resp.status_code}: {resp.text[:500]}")

        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return extract_json_object(content), chosen_model


class AnthropicAPIProvider(AIProvider):
    provider_id = "anthropic_api"
    label = "Anthropic API (Fallback Key)"
    kind = "api_key"

    def status(self) -> tuple[bool, str, str]:
        if not settings.anthropic_api_key.strip():
            return False, "ANTHROPIC_API_KEY não configurada no .env.", settings.anthropic_model
        return True, f"API key configurada ({settings.anthropic_model})", settings.anthropic_model

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict,
        model: str | None = None,
        effort: str | None = None,
    ) -> tuple[dict, str]:
        api_key = settings.anthropic_api_key.strip()
        if not api_key:
            raise AIProviderError("ANTHROPIC_API_KEY não configurada no .env.")

        chosen_model = (model or settings.anthropic_model).strip()
        schema_str = json.dumps(json_schema, ensure_ascii=False)
        full_user = (
            f"{user_prompt}\n\n"
            f"Retorne EXCLUSIVAMENTE um objeto JSON válido seguindo este JSON Schema:\n{schema_str}"
        )

        async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": chosen_model,
                    "max_tokens": 4096,
                    "temperature": 0.4,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": full_user}],
                },
            )

        if resp.status_code >= 400:
            raise AIProviderError(f"Anthropic API HTTP {resp.status_code}: {resp.text[:500]}")

        data = resp.json()
        text_parts = [b["text"] for b in data.get("content", []) if b.get("type") == "text"]
        return extract_json_object("\n".join(text_parts)), chosen_model


def build_api_fallback_providers() -> dict[str, AIProvider]:
    return {
        "zai_api": OpenAICompatProvider(
            provider_id="zai_api",
            label="Z.ai GLM (Fallback API Key)",
            base_url="https://api.z.ai/api/paas/v4/chat/completions",
            api_key=settings.zai_api_key,
            default_model=settings.zai_model,
        ),
        "openai_api": OpenAICompatProvider(
            provider_id="openai_api",
            label="OpenAI API (Fallback Key)",
            base_url="https://api.openai.com/v1/chat/completions",
            api_key=settings.openai_api_key,
            default_model=settings.openai_model,
        ),
        "anthropic_api": AnthropicAPIProvider(),
    }
