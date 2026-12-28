"""OpenAI Codex CLI provider using the user's local subscription (`codex exec`)."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile

from app.config import settings
from app.services.ai_providers.base import AIProvider, AIProviderError, extract_json_object


def _make_openai_strict_schema(schema: dict) -> dict:
    """OpenAI structured outputs require additionalProperties=false and all properties required."""
    schema = json.loads(json.dumps(schema))

    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "object" and "properties" in node:
                node["additionalProperties"] = False
                node["required"] = list(node["properties"].keys())
            for val in node.values():
                walk(val)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(schema)
    return schema


class CodexCLIProvider(AIProvider):
    provider_id = "codex_cli"
    label = "OpenAI Codex (Assinatura Local CLI)"
    kind = "cli_subscription"

    def _binary(self) -> str | None:
        return shutil.which("codex")

    def status(self) -> tuple[bool, str, str]:
        binary = self._binary()
        if not binary:
            return False, "Binário 'codex' não encontrado no PATH.", settings.default_codex_model
        return (
            True,
            f"CLI pronto em {binary} ({settings.default_codex_model} · effort {settings.default_codex_effort})",
            settings.default_codex_model or "gpt-6.1-terra",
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
            raise AIProviderError("OpenAI Codex CLI não encontrado no host.")

        chosen_model = (model or settings.default_codex_model or "gpt-6.1-terra").strip()
        chosen_effort = (effort or settings.default_codex_effort or "xhigh").strip()
        strict_schema = _make_openai_strict_schema(json_schema)

        with tempfile.TemporaryDirectory(prefix="codex_exec_") as tmpdir:
            schema_path = os.path.join(tmpdir, "schema.json")
            output_path = os.path.join(tmpdir, "output.json")
            with open(schema_path, "w", encoding="utf-8") as sf:
                json.dump(strict_schema, sf, ensure_ascii=False)

            cmd = [
                binary,
                "exec",
                "--ephemeral",
                "--skip-git-repo-check",
                "-s",
                "read-only",
                "--output-schema",
                schema_path,
                "-o",
                output_path,
            ]
            if chosen_model and chosen_model != "default":
                cmd.extend(["-m", chosen_model])
            if chosen_effort and chosen_effort != "default":
                cmd.extend(["--effort", chosen_effort])
            cmd.append("-")

            combined_prompt = (
                f"SYSTEM INSTRUCTIONS:\n{system_prompt}\n\n"
                f"USER TASK:\n{user_prompt}\n\n"
                "Return ONLY valid JSON matching the required output schema."
            )

            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout_b, stderr_b = await asyncio.wait_for(
                    proc.communicate(input=combined_prompt.encode("utf-8")),
                    timeout=settings.ai_timeout_seconds,
                )
            except asyncio.TimeoutError as exc:
                proc.kill()
                await proc.wait()
                raise AIProviderError(
                    f"Codex CLI excedeu timeout de {settings.ai_timeout_seconds}s."
                ) from exc

            if proc.returncode != 0:
                err_txt = (
                    stderr_b.decode("utf-8", errors="replace").strip()
                    or stdout_b.decode("utf-8", errors="replace").strip()
                )
                raise AIProviderError(f"Codex CLI falhou (exit {proc.returncode}): {err_txt[:600]}")

            if not os.path.exists(output_path):
                raise AIProviderError("Codex CLI finalizou sem gravar o arquivo de saída.")

            raw_output = open(output_path, encoding="utf-8").read()
            return extract_json_object(raw_output), chosen_model or "codex-cli"
