"""AI provider registry, settings resolution, and health listing."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import settings
from app.models import AppSetting
from app.schemas import AIProviderStatus, AISettingsPayload
from app.services.ai_providers.api_fallback import build_api_fallback_providers
from app.services.ai_providers.base import AIProvider, AIProviderError
from app.services.ai_providers.claude_cli import ClaudeCLIProvider
from app.services.ai_providers.codex_cli import CodexCLIProvider


def get_providers() -> dict[str, AIProvider]:
    providers: dict[str, AIProvider] = {
        "claude_cli": ClaudeCLIProvider(),
        "codex_cli": CodexCLIProvider(),
    }
    providers.update(build_api_fallback_providers())
    return providers


def list_provider_statuses() -> list[AIProviderStatus]:
    items: list[AIProviderStatus] = []
    for provider in get_providers().values():
        available, detail, default_model = provider.status()
        items.append(
            AIProviderStatus(
                id=provider.provider_id,
                label=provider.label,
                kind=provider.kind,  # type: ignore[arg-type]
                available=available,
                detail=detail,
                default_model=default_model,
            )
        )
    return items


def get_ai_settings(db: Session) -> AISettingsPayload:
    row = db.get(AppSetting, "ai_settings")
    if row and isinstance(row.value_json, dict):
        return AISettingsPayload(
            default_provider=row.value_json.get("default_provider") or settings.default_ai_provider,
            default_claude_model=row.value_json.get("default_claude_model") or settings.default_claude_model,
            default_claude_effort=row.value_json.get("default_claude_effort") or settings.default_claude_effort,
            default_codex_model=row.value_json.get("default_codex_model") or settings.default_codex_model,
            default_codex_effort=row.value_json.get("default_codex_effort") or settings.default_codex_effort,
        )
    return AISettingsPayload(
        default_provider=settings.default_ai_provider,
        default_claude_model=settings.default_claude_model,
        default_claude_effort=settings.default_claude_effort,
        default_codex_model=settings.default_codex_model,
        default_codex_effort=settings.default_codex_effort,
    )


def save_ai_settings(db: Session, payload: AISettingsPayload) -> AISettingsPayload:
    row = db.get(AppSetting, "ai_settings")
    if row:
        row.value_json = payload.model_dump()
    else:
        db.add(AppSetting(key="ai_settings", value_json=payload.model_dump()))
    db.commit()
    return payload


def resolve_provider(
    db: Session,
    requested_provider: str | None = None,
    requested_model: str | None = None,
) -> tuple[AIProvider, str | None, str | None]:
    providers = get_providers()
    saved = get_ai_settings(db)
    pid = (requested_provider or saved.default_provider or "claude_cli").strip()

    provider = providers.get(pid)
    if not provider:
        raise AIProviderError(f"Provedor de IA desconhecido: {pid}")

    available, detail, _ = provider.status()
    if not available:
        raise AIProviderError(f"Provedor '{provider.label}' indisponível: {detail}")

    model = (requested_model or "").strip() or None
    effort: str | None = None
    if pid == "claude_cli":
        model = model or saved.default_claude_model or settings.default_claude_model
        effort = saved.default_claude_effort or settings.default_claude_effort
    elif pid == "codex_cli":
        model = model or saved.default_codex_model or settings.default_codex_model
        effort = saved.default_codex_effort or settings.default_codex_effort
    return provider, model, effort
