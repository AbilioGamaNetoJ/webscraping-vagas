import React, { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Loader2, Save, Terminal, XCircle } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { SystemAIStatus } from "@/lib/types";
import { Badge, Button, Input, Select } from "@/components/ui/primitives";

interface SettingsPageProps {
  aiStatus?: SystemAIStatus;
}

export function SettingsPage({ aiStatus }: SettingsPageProps) {
  const qc = useQueryClient();
  const [defaultProvider, setDefaultProvider] = useState("claude_cli");
  const [claudeModel, setClaudeModel] = useState("");
  const [codexModel, setCodexModel] = useState("");
  const [testingId, setTestingId] = useState<string | null>(null);

  useEffect(() => {
    if (aiStatus?.settings) {
      setDefaultProvider(aiStatus.settings.default_provider);
      setClaudeModel(aiStatus.settings.default_claude_model || "");
      setCodexModel(aiStatus.settings.default_codex_model || "");
    }
  }, [aiStatus]);

  const saveMutation = useMutation({
    mutationFn: () =>
      api.saveAISettings({
        default_provider: defaultProvider,
        default_claude_model: claudeModel.trim(),
        default_codex_model: codexModel.trim(),
      }),
    onSuccess: () => {
      toast.success("Configurações de IA salvas no banco local.");
      qc.invalidateQueries({ queryKey: ["ai-status"] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const handleTest = async (providerId: string) => {
    setTestingId(providerId);
    try {
      const res = await api.testAIProvider(providerId);
      toast.success(`${res.provider} (${res.model}): ${res.result.message || "OK"}`);
    } catch (err) {
      toast.error((err as Error).message, { duration: 8000 });
    } finally {
      setTestingId(null);
    }
  };

  return (
    <div className="mx-auto max-w-[960px] px-6 py-6 space-y-6">
      <header className="border-b border-[var(--border-hairline)] pb-4">
        <h1 className="font-display text-2xl font-semibold tracking-[-0.02em] text-[var(--ink-primary)]">
          Provedores de IA &amp; Compilador LaTeX
        </h1>
        <p className="mt-1 text-xs text-[var(--ink-secondary)]">
          Use suas assinaturas locais via CLI (Claude Code ou OpenAI Codex) sem custo extra por token, ou ative fallbacks por API key no arquivo .env.
        </p>
      </header>

      {/* Default provider settings */}
      <section className="rounded-[2px] border border-[var(--border-hairline)] bg-[var(--bg-surface)] p-5 space-y-4">
        <h2 className="text-sm font-semibold text-[var(--ink-primary)]">Preferências padrão</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
              Provedor padrão
            </label>
            <Select
              value={defaultProvider}
              onChange={(e) => setDefaultProvider(e.target.value)}
              className="w-full"
            >
              {(aiStatus?.providers || []).map((p) => (
                <option key={p.id} value={p.id}>
                  {p.label}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
              Modelo Claude CLI (opcional)
            </label>
            <Input
              value={claudeModel}
              onChange={(e) => setClaudeModel(e.target.value)}
              placeholder="vazio = padrão da assinatura (ex.: sonnet)"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
              Modelo Codex CLI (opcional)
            </label>
            <Input
              value={codexModel}
              onChange={(e) => setCodexModel(e.target.value)}
              placeholder="vazio = padrão da assinatura"
            />
          </div>
        </div>
        <div className="flex justify-end">
          <Button
            variant="primary"
            disabled={saveMutation.isPending}
            onClick={() => saveMutation.mutate()}
          >
            <Save className="h-4 w-4" strokeWidth={1.75} />
            Salvar padrão
          </Button>
        </div>
      </section>

      {/* Providers health table */}
      <section className="rounded-[2px] border border-[var(--border-hairline)] bg-[var(--bg-surface)]">
        <div className="border-b border-[var(--border-hairline)] px-5 py-3.5">
          <h2 className="text-sm font-semibold text-[var(--ink-primary)]">
            Diagnóstico dos provedores detectados
          </h2>
        </div>
        <div className="divide-y divide-[var(--border-hairline)]">
          {(aiStatus?.providers || []).map((p) => (
            <div key={p.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5">
              <div>
                <div className="flex items-center gap-2">
                  {p.available ? (
                    <CheckCircle2 className="h-4 w-4 text-[var(--accent-primary)]" strokeWidth={1.75} />
                  ) : (
                    <XCircle className="h-4 w-4 text-[var(--ink-muted)]" strokeWidth={1.75} />
                  )}
                  <span className="text-sm font-medium text-[var(--ink-primary)]">{p.label}</span>
                  <Badge tone={p.kind === "cli_subscription" ? "accent" : "neutral"}>
                    {p.kind === "cli_subscription" ? "Assinatura Local" : "API Key"}
                  </Badge>
                </div>
                <p className="mt-0.5 pl-6 font-mono-data text-xs text-[var(--ink-secondary)]">
                  {p.detail}
                </p>
              </div>

              <Button
                size="sm"
                variant="secondary"
                disabled={!p.available || testingId !== null}
                onClick={() => handleTest(p.id)}
              >
                {testingId === p.id ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" strokeWidth={1.75} />
                ) : (
                  <Terminal className="h-3.5 w-3.5" strokeWidth={1.75} />
                )}
                {testingId === p.id ? "Testando..." : "Testar conexão"}
              </Button>
            </div>
          ))}
        </div>
      </section>

      {/* LaTeX engine status */}
      <section className="rounded-[2px] border border-[var(--border-hairline)] bg-[var(--bg-surface)] p-5">
        <div className="flex items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              {aiStatus?.latex.available ? (
                <CheckCircle2 className="h-4 w-4 text-[var(--accent-primary)]" strokeWidth={1.75} />
              ) : (
                <XCircle className="h-4 w-4 text-[var(--signal-danger)]" strokeWidth={1.75} />
              )}
              <h2 className="text-sm font-semibold text-[var(--ink-primary)]">
                Compilador LaTeX ATS (Docker Sidecar)
              </h2>
            </div>
            <p className="mt-1 pl-6 font-mono-data text-xs text-[var(--ink-secondary)]">
              {aiStatus?.latex.detail || "Verificando..."}
            </p>
          </div>
          <Badge tone={aiStatus?.latex.available ? "accent" : "danger"}>
            {aiStatus?.latex.available ? "Pronto para PDF ATS" : "Offline — rode docker compose up -d"}
          </Badge>
        </div>
      </section>
    </div>
  );
}
