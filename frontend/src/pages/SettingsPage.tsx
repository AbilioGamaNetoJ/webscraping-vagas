import React, { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  CheckCircle2,
  Moon,
  Mountain,
  Palette,
  Save,
  Sun,
  Terminal,
  Type,
  XCircle,
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { SystemAIStatus } from "@/lib/types";
import {
  COLOR_PALETTES,
  FONT_FAMILIES,
  type ThemeMode,
  useAppearance,
} from "@/lib/appearance";
import { useSaveFeedback } from "@/lib/useSaveFeedback";
import {
  Badge,
  Button,
  Input,
  OperationProgressBar,
  Select,
  cn,
} from "@/components/ui/primitives";

interface SettingsPageProps {
  aiStatus?: SystemAIStatus;
}

const THEME_CARDS: {
  id: ThemeMode;
  label: string;
  description: string;
  icon: React.ComponentType<{ className?: string; strokeWidth?: number }>;
  previewCanvas: string;
  previewRail: string;
  previewCard: string;
  previewBorder: string;
  previewText: string;
}[] = [
  {
    id: "light",
    label: "Modo Claro",
    description: "Luminoso, nítido e confortável durante o dia",
    icon: Sun,
    previewCanvas: "#f5f6fa",
    previewRail: "#ffffff",
    previewCard: "#ffffff",
    previewBorder: "#e2e6f0",
    previewText: "#94a3b8",
  },
  {
    id: "semi-dark",
    label: "Modo Semi-escuro",
    description: "Ardósia suave de crepúsculo, menos contraste brusco",
    icon: Mountain,
    previewCanvas: "#232733",
    previewRail: "#1f232e",
    previewCard: "#2e3445",
    previewBorder: "#41485e",
    previewText: "#8b95ae",
  },
  {
    id: "dark",
    label: "Modo Escuro",
    description: "Obsidiana profundo para foco máximo à noite",
    icon: Moon,
    previewCanvas: "#0f1117",
    previewRail: "#0b0d12",
    previewCard: "#171b26",
    previewBorder: "#272d3f",
    previewText: "#64708c",
  },
];

export function SettingsPage({ aiStatus }: SettingsPageProps) {
  const qc = useQueryClient();
  const { theme, setTheme, palette, setPalette, font, setFont } = useAppearance();
  const { saved, triggerSaved } = useSaveFeedback();

  const [defaultProvider, setDefaultProvider] = useState("claude_cli");
  const [claudeModel, setClaudeModel] = useState("opus");
  const [claudeEffort, setClaudeEffort] = useState("high");
  const [codexModel, setCodexModel] = useState("gpt-6.1-terra");
  const [codexEffort, setCodexEffort] = useState("xhigh");
  const [testingId, setTestingId] = useState<string | null>(null);

  useEffect(() => {
    if (aiStatus?.settings) {
      setDefaultProvider(aiStatus.settings.default_provider);
      setClaudeModel(aiStatus.settings.default_claude_model || "opus");
      setClaudeEffort(aiStatus.settings.default_claude_effort || "high");
      setCodexModel(aiStatus.settings.default_codex_model || "gpt-6.1-terra");
      setCodexEffort(aiStatus.settings.default_codex_effort || "xhigh");
    }
  }, [aiStatus]);

  const saveMutation = useMutation({
    mutationFn: () =>
      api.saveAISettings({
        default_provider: defaultProvider,
        default_claude_model: claudeModel.trim() || "opus",
        default_claude_effort: claudeEffort,
        default_codex_model: codexModel.trim() || "gpt-6.1-terra",
        default_codex_effort: codexEffort,
      }),
    onSuccess: () => {
      triggerSaved();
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

  const isDarkSurface = theme !== "light";
  const activePaletteObj =
    COLOR_PALETTES.find((p) => p.id === palette) || COLOR_PALETTES[0];

  return (
    <div className="mx-auto max-w-[1040px] px-6 py-7 space-y-6">
      <header className="border-b border-[var(--border-hairline)] pb-4">
        <h1 className="font-display text-2xl font-bold tracking-[-0.025em] text-[var(--ink-primary)]">
          Aparência &amp; Sistema
        </h1>
        <p className="mt-1 text-xs text-[var(--ink-secondary)]">
          Personalize o tema, a paleta de cores e a tipografia do Vagas Hub, e gerencie seus provedores de IA e LaTeX.
        </p>
      </header>

      {/* =====================================================================
          APPEARANCE STUDIO (Mode + 10 Palettes + 4 Fonts)
         ===================================================================== */}
      <section className="rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] p-6 shadow-[var(--shadow-sm)] space-y-6">
        {/* 1. Theme Mode (Sun / Mountain / Moon) */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-[var(--ink-primary)]">
                Modo de exibição
              </h2>
              <p className="text-xs text-[var(--ink-secondary)]">
                Alterne entre Claro, Semi-escuro e Escuro a qualquer momento.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3" role="radiogroup" aria-label="Modo de exibição">
            {THEME_CARDS.map((card) => {
              const Icon = card.icon;
              const active = theme === card.id;
              return (
                <button
                  key={card.id}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => setTheme(card.id)}
                  className={cn(
                    "swatch-card group relative flex flex-col rounded-2xl border p-3.5 text-left cursor-pointer",
                    active
                      ? "border-[var(--accent-primary)] bg-[var(--accent-soft)]/50 ring-2 ring-[var(--accent-ring)]"
                      : "border-[var(--border-hairline)] bg-[var(--bg-canvas)]/60 hover:border-[var(--border-strong)]"
                  )}
                >
                  {/* Mini UI thumbnail */}
                  <div
                    className="mb-3 flex h-20 w-full overflow-hidden rounded-xl border p-1.5 gap-1.5"
                    style={{
                      backgroundColor: card.previewCanvas,
                      borderColor: card.previewBorder,
                    }}
                  >
                    <div
                      className="flex w-8 shrink-0 flex-col gap-1.5 rounded-lg p-1.5 border"
                      style={{
                        backgroundColor: card.previewRail,
                        borderColor: card.previewBorder,
                      }}
                    >
                      <span
                        className="h-2.5 w-2.5 rounded-md"
                        style={{
                          backgroundColor:
                            card.id === "light"
                              ? activePaletteObj.swatchLight
                              : activePaletteObj.swatchDark,
                        }}
                      />
                      <span
                        className="h-1.5 w-full rounded-full opacity-40"
                        style={{ backgroundColor: card.previewText }}
                      />
                      <span
                        className="h-1.5 w-3/4 rounded-full opacity-25"
                        style={{ backgroundColor: card.previewText }}
                      />
                    </div>
                    <div className="flex flex-1 flex-col gap-1.5">
                      <div
                        className="flex items-center justify-between rounded-lg border px-2 py-1.5"
                        style={{
                          backgroundColor: card.previewCard,
                          borderColor: card.previewBorder,
                        }}
                      >
                        <span
                          className="h-1.5 w-12 rounded-full opacity-55"
                          style={{ backgroundColor: card.previewText }}
                        />
                        <span
                          className="h-2.5 w-6 rounded-full"
                          style={{
                            backgroundColor:
                              card.id === "light"
                                ? activePaletteObj.swatchLight
                                : activePaletteObj.swatchDark,
                          }}
                        />
                      </div>
                      <div
                        className="flex-1 rounded-lg border p-2 space-y-1.5"
                        style={{
                          backgroundColor: card.previewCard,
                          borderColor: card.previewBorder,
                        }}
                      >
                        <span
                          className="block h-1.5 w-3/4 rounded-full opacity-45"
                          style={{ backgroundColor: card.previewText }}
                        />
                        <span
                          className="block h-1.5 w-1/2 rounded-full opacity-25"
                          style={{ backgroundColor: card.previewText }}
                        />
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-2">
                    <span className="flex items-center gap-2 text-[13px] font-semibold text-[var(--ink-primary)]">
                      <Icon
                        className={cn(
                          "h-4 w-4",
                          active ? "text-[var(--accent-primary)]" : "text-[var(--ink-secondary)]"
                        )}
                        strokeWidth={2}
                      />
                      {card.label}
                    </span>
                    {active && (
                      <span className="animate-check-pop flex h-5 w-5 items-center justify-center rounded-full bg-[var(--accent-primary)] text-[var(--ink-on-accent)]">
                        <Check className="h-3 w-3" strokeWidth={2.5} />
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-[11px] text-[var(--ink-secondary)] leading-relaxed">
                    {card.description}
                  </p>
                </button>
              );
            })}
          </div>
        </div>

        {/* 2. 10 Color Palettes */}
        <div className="border-t border-[var(--border-hairline)] pt-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="flex items-center gap-2 text-sm font-semibold text-[var(--ink-primary)]">
                <Palette className="h-4 w-4 text-[var(--accent-primary)]" strokeWidth={2} />
                Paleta de cores
              </h2>
              <p className="text-xs text-[var(--ink-secondary)]">
                Escolha entre 10 paletas equilibradas com contraste ajustado para cada modo.
              </p>
            </div>
            <Badge tone="accent">{activePaletteObj.name}</Badge>
          </div>

          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
            {COLOR_PALETTES.map((p) => {
              const active = palette === p.id;
              const swatch = isDarkSurface ? p.swatchDark : p.swatchLight;
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => setPalette(p.id)}
                  aria-pressed={active}
                  className={cn(
                    "swatch-card flex items-center gap-2.5 rounded-xl border p-2.5 text-left cursor-pointer",
                    active
                      ? "border-[var(--accent-primary)] bg-[var(--accent-soft)]/70 ring-2 ring-[var(--accent-ring)]"
                      : "border-[var(--border-hairline)] bg-[var(--bg-canvas)]/50 hover:border-[var(--border-strong)] hover:bg-[var(--bg-hover)]"
                  )}
                >
                  <span
                    className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg shadow-[var(--shadow-xs)]"
                    style={{ backgroundColor: swatch }}
                  >
                    {active && (
                      <Check
                        className="animate-check-pop h-3.5 w-3.5 text-white drop-shadow-[0_1px_2px_rgba(0,0,0,0.35)]"
                        strokeWidth={2.5}
                      />
                    )}
                  </span>
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-[var(--ink-primary)] truncate">
                      {p.name}
                    </div>
                    <div className="text-[10.5px] text-[var(--ink-muted)] truncate">
                      {p.description}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* 3. 4 Switchable Fonts */}
        <div className="border-t border-[var(--border-hairline)] pt-5 space-y-3">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-semibold text-[var(--ink-primary)]">
              <Type className="h-4 w-4 text-[var(--accent-primary)]" strokeWidth={2} />
              Fonte do sistema
            </h2>
            <p className="text-xs text-[var(--ink-secondary)]">
              Alterne instantaneamente entre 4 tipografias selecionadas para leitura prolongada.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            {FONT_FAMILIES.map((f) => {
              const active = font === f.id;
              return (
                <button
                  key={f.id}
                  type="button"
                  onClick={() => setFont(f.id)}
                  aria-pressed={active}
                  className={cn(
                    "swatch-card flex flex-col justify-between rounded-2xl border p-4 text-left cursor-pointer",
                    active
                      ? "border-[var(--accent-primary)] bg-[var(--accent-soft)]/60 ring-2 ring-[var(--accent-ring)]"
                      : "border-[var(--border-hairline)] bg-[var(--bg-canvas)]/50 hover:border-[var(--border-strong)] hover:bg-[var(--bg-hover)]"
                  )}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span
                      className="text-3xl font-bold tracking-tight text-[var(--ink-primary)] leading-none"
                      style={{ fontFamily: f.previewFont }}
                    >
                      Aa
                    </span>
                    {active && (
                      <span className="animate-check-pop flex h-5 w-5 items-center justify-center rounded-full bg-[var(--accent-primary)] text-[var(--ink-on-accent)]">
                        <Check className="h-3 w-3" strokeWidth={2.5} />
                      </span>
                    )}
                  </div>
                  <div className="mt-3">
                    <div
                      className="text-[13px] font-semibold text-[var(--ink-primary)]"
                      style={{ fontFamily: f.previewFont }}
                    >
                      {f.name}
                    </div>
                    <div className="mt-0.5 text-[11px] text-[var(--ink-muted)]">
                      {f.subtitle}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </section>

      {/* =====================================================================
          AI & LATEX SETTINGS
         ===================================================================== */}
      <section className="rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] p-6 shadow-[var(--shadow-sm)] space-y-4">
        <div>
          <h2 className="text-sm font-semibold text-[var(--ink-primary)]">
            Preferências de IA padrão
          </h2>
          <p className="mt-0.5 text-xs text-[var(--ink-secondary)]">
            Use suas assinaturas locais via CLI (Claude Code ou OpenAI Codex) sem custo extra por token, ou ative fallbacks por API key no arquivo .env.
          </p>
        </div>

        <OperationProgressBar
          active={saveMutation.isPending}
          label="Salvando preferências de IA no banco local..."
        />

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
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
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Modelo Claude CLI
            </label>
            <Input
              value={claudeModel}
              onChange={(e) => setClaudeModel(e.target.value)}
              placeholder="opus"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Effort Claude CLI
            </label>
            <Select
              value={claudeEffort}
              onChange={(e) => setClaudeEffort(e.target.value)}
              className="w-full"
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="xhigh">Extra High</option>
              <option value="max">Max</option>
            </Select>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Modelo Codex CLI
            </label>
            <Input
              value={codexModel}
              onChange={(e) => setCodexModel(e.target.value)}
              placeholder="gpt-6.1-terra"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Effort Codex CLI
            </label>
            <Select
              value={codexEffort}
              onChange={(e) => setCodexEffort(e.target.value)}
              className="w-full"
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="xhigh">Extra High</option>
            </Select>
          </div>
        </div>
        <div className="flex justify-end">
          <Button
            variant="primary"
            loading={saveMutation.isPending}
            loadingLabel="Salvando..."
            saved={saved}
            savedLabel="Salvo!"
            onClick={() => saveMutation.mutate()}
          >
            <Save className="h-4 w-4" strokeWidth={1.75} />
            Salvar padrão
          </Button>
        </div>
      </section>

      {/* Providers health table */}
      <section className="overflow-hidden rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] shadow-[var(--shadow-sm)]">
        <div className="border-b border-[var(--border-hairline)] px-6 py-4">
          <h2 className="text-sm font-semibold text-[var(--ink-primary)]">
            Diagnóstico dos provedores detectados
          </h2>
        </div>
        <div className="divide-y divide-[var(--border-hairline)]">
          {(aiStatus?.providers || []).map((p) => (
            <div
              key={p.id}
              className="flex flex-wrap items-center justify-between gap-3 px-6 py-4 transition-[background-color] duration-150 hover:bg-[var(--bg-row-hover)]"
            >
              <div>
                <div className="flex items-center gap-2">
                  {p.available ? (
                    <CheckCircle2
                      className="h-4 w-4 text-[var(--signal-success)]"
                      strokeWidth={2}
                    />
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
                disabled={!p.available || (testingId !== null && testingId !== p.id)}
                loading={testingId === p.id}
                loadingLabel="Testando..."
                onClick={() => handleTest(p.id)}
              >
                <Terminal className="h-3.5 w-3.5" strokeWidth={1.75} />
                Testar conexão
              </Button>
            </div>
          ))}
        </div>
      </section>

      {/* LaTeX engine status */}
      <section className="rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] p-6 shadow-[var(--shadow-sm)]">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              {aiStatus?.latex.available ? (
                <CheckCircle2 className="h-4 w-4 text-[var(--signal-success)]" strokeWidth={2} />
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
          <Badge tone={aiStatus?.latex.available ? "success" : "danger"}>
            {aiStatus?.latex.available
              ? "Pronto para PDF ATS"
              : "Offline — rode docker compose up -d"}
          </Badge>
        </div>
      </section>
    </div>
  );
}
