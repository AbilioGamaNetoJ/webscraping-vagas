"""Claude Code CLI provider using the user's local subscription (`claude -p`)."""
from __future__ import annotations

import asyncio
import json
import os
import shutil

from app.config import settings
from app.services.ai_providers.base import AIProvider, AIProviderError, extract_json_object


class ClaudeCLIProvider(AIProvider):
    provider_id = "claude_cli"
    label = "Claude Code (Assinatura Local CLI)"
    kind = "cli_subscription"

    def _binary(self) -> str | None:
        return shutil.which("claude")

    def status(self) -> tuple[bool, str, str]:
        binary = self._binary()
        if not binary:
            return False, "Binário 'claude' não encontrado no PATH.", settings.default_claude_model
        return (
            True,
            f"CLI pronto em {binary} ({settings.default_claude_model} · effort {settings.default_claude_effort})",
            settings.default_claude_model or "opus",
        )

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict,
        model: str | None = None,
        effort: str | None = None,
    ) -> tuple[dict, str]:
        binary = self._binary()
        if not binary:
            raise AIProviderError("Claude Code CLI não encontrado no host.")

        chosen_model = (model or settings.default_claude_model or "opus").strip()
        chosen_effort = (effort or settings.default_claude_effort or "high").strip()
        cmd = [
            binary,
            "-p",
            "--output-format",
            "json",
            "--json-schema",
            json.dumps(json_schema, ensure_ascii=False),
            "--no-session-persistence",
            "--disable-slash-commands",
            "--tools",
            "",
            "--strict-mcp-config",
            "--system-prompt",
            system_prompt,
        ]
        if chosen_model and chosen_model != "default":
            cmd.extend(["--model", chosen_model])
        if chosen_effort and chosen_effort != "default":
            cmd.extend(["--effort", chosen_effort])

        env = os.environ.copy()
        env.pop("CLAUDECODE", None)

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )

        try:
            stdout_b, stderr_b = await asyncio.wait_for(
                proc.communicate(input=user_prompt.encode("utf-8")),
                timeout=settings.ai_timeout_seconds,
            )
        except asyncio.TimeoutError as exc:
            proc.kill()
            await proc.wait()
            raise AIProviderError(
                f"Claude Code CLI excedeu timeout de {settings.ai_timeout_seconds}s."
            ) from exc

        stdout = stdout_b.decode("utf-8", errors="replace").strip()
        stderr = stderr_b.decode("utf-8", errors="replace").strip()

        if proc.returncode != 0:
            raise AIProviderError(
                f"Claude Code CLI falhou (exit {proc.returncode}): {(stderr or stdout)[:600]}"
            )

        try:
            envelope = json.loads(stdout)
        except json.JSONDecodeError:
            return extract_json_object(stdout), chosen_model or "claude-cli"

        if isinstance(envelope, dict):
            if envelope.get("is_error"):
                raise AIProviderError(f"Claude Code erro: {envelope.get('result') or envelope}")
            if isinstance(envelope.get("structured_output"), dict):
                return envelope["structured_output"], chosen_model or "claude-cli"
            result_val = envelope.get("result")
            if isinstance(result_val, dict):
                return result_val, chosen_model or "claude-cli"
            if isinstance(result_val, str) and result_val.strip():
                return extract_json_object(result_val), chosen_model or "claude-cli"

        raise AIProviderError("Claude Code não retornou structured_output nem result JSON.")
