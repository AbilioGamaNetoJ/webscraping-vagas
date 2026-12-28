import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Play, Save, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { ScrapeFilters, SourceName } from "@/lib/types";
import { Badge, Button, Input, Modal, Textarea } from "@/components/ui/primitives";

const ALL_SOURCES: SourceName[] = ["LinkedIn", "Vagas.com.br", "Catho", "Indeed", "Glassdoor"];
const ALL_LEVELS = ["Júnior", "Pleno", "Não especificado", "Sênior", "Estágio/Trainee"];
const ALL_MODALITIES = ["Remota", "Híbrida", "Presencial"];

interface ScrapeLauncherModalProps {
  open: boolean;
  onClose: () => void;
  onStarted: (runId: string) => void;
}

export function ScrapeLauncherModal({ open, onClose, onStarted }: ScrapeLauncherModalProps) {
  const qc = useQueryClient();
  const { data: defaultFilters } = useQuery({
    queryKey: ["default-filters"],
    queryFn: api.getDefaultFilters,
    enabled: open,
  });
  const { data: presets = [] } = useQuery({
    queryKey: ["presets"],
    queryFn: api.listPresets,
    enabled: open,
  });

  const [filters, setFilters] = useState<ScrapeFilters | null>(null);
  const [keywordsText, setKeywordsText] = useState("");
  const [locationTermsText, setLocationTermsText] = useState("");
  const [relevantText, setRelevantText] = useState("");
  const [excludedText, setExcludedText] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [presetName, setPresetName] = useState("");

  const applyFilterState = (f: ScrapeFilters) => {
    setFilters(f);
    setKeywordsText(f.keywords.join(", "));
    setLocationTermsText(f.location_terms.join(", "));
    setRelevantText(f.relevant_terms.join(", "));
    setExcludedText(f.excluded_terms.join(", "));
  };

  useEffect(() => {
    if (!open || filters) return;
    const defPreset = presets.find((p) => p.is_default);
    if (defPreset) {
      applyFilterState(defPreset.filters_json);
    } else if (defaultFilters) {
      applyFilterState(defaultFilters);
    }
  }, [open, presets, defaultFilters, filters]);

  const splitCsv = (txt: string) =>
    txt
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const buildPayload = (): ScrapeFilters => {
    const base = filters || defaultFilters!;
    return {
      ...base,
      keywords: splitCsv(keywordsText),
      location_terms: splitCsv(locationTermsText),
      relevant_terms: splitCsv(relevantText),
      excluded_terms: splitCsv(excludedText),
    };
  };

  const startMutation = useMutation({
    mutationFn: () => api.startScrape(buildPayload()),
    onSuccess: (run) => {
      toast.success("Coleta iniciada em segundo plano.");
      qc.invalidateQueries({ queryKey: ["scrapes"] });
      qc.invalidateQueries({ queryKey: ["active-scrape"] });
      onStarted(run.id);
      onClose();
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const savePresetMutation = useMutation({
    mutationFn: () => api.createPreset(presetName.trim(), buildPayload(), false),
    onSuccess: () => {
      toast.success("Preset de filtros salvo.");
      setPresetName("");
      qc.invalidateQueries({ queryKey: ["presets"] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const deletePresetMutation = useMutation({
    mutationFn: (id: string) => api.deletePreset(id),
    onSuccess: () => {
      toast.success("Preset removido.");
      qc.invalidateQueries({ queryKey: ["presets"] });
    },
  });

  if (!filters) {
    return (
      <Modal open={open} onClose={onClose} title="Nova Coleta de Vagas">
        <p className="py-8 text-center text-sm text-[var(--ink-muted)]">Carregando filtros...</p>
      </Modal>
    );
  }

  const toggleItem = <T extends string>(arr: T[], item: T): T[] =>
    arr.includes(item) ? arr.filter((x) => x !== item) : [...arr, item];

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Configurar e Iniciar Web Scraping"
      description="Defina fontes, palavras-chave e filtros antes de rodar a coleta. Todas as vagas vão direto para o banco local."
      maxWidth="max-w-3xl"
    >
      <div className="space-y-5">
        {/* Saved presets */}
        {presets.length > 0 && (
          <div>
            <div className="mb-2 text-xs font-medium text-[var(--ink-secondary)]">
              Presets salvos
            </div>
            <div className="flex flex-wrap gap-1.5">
              {presets.map((p) => (
                <div
                  key={p.id}
                  className="inline-flex items-center rounded-[2px] border border-[var(--border-strong)] bg-[var(--bg-canvas)] text-xs"
                >
                  <button
                    type="button"
                    onClick={() => {
                      applyFilterState(p.filters_json);
                      toast.info(`Preset "${p.name}" carregado.`);
                    }}
                    className="px-2.5 py-1 hover:bg-[var(--bg-subtle)] cursor-pointer font-medium"
                  >
                    {p.name}
                    {p.is_default && <span className="ml-1.5 text-[var(--accent-primary)]">(padrão)</span>}
                  </button>
                  {!p.is_default && (
                    <button
                      type="button"
                      onClick={() => deletePresetMutation.mutate(p.id)}
                      className="border-l border-[var(--border-hairline)] px-1.5 py-1 text-[var(--ink-muted)] hover:text-[var(--signal-danger)] cursor-pointer"
                      aria-label={`Remover preset ${p.name}`}
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Sources */}
        <div>
          <label className="mb-2 block text-xs font-medium text-[var(--ink-secondary)]">
            Portais de busca
          </label>
          <div className="flex flex-wrap gap-2">
            {ALL_SOURCES.map((src) => {
              const checked = filters.sources.includes(src);
              return (
                <button
                  key={src}
                  type="button"
                  onClick={() =>
                    setFilters({ ...filters, sources: toggleItem(filters.sources, src) })
                  }
                  className={`btn-tactile rounded-[2px] border px-3 py-1.5 text-xs font-medium cursor-pointer ${
                    checked
                      ? "border-[var(--accent-primary)] bg-[var(--accent-soft)] text-[var(--accent-soft-ink)]"
                      : "border-[var(--border-strong)] bg-[var(--bg-surface)] text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)]"
                  }`}
                >
                  {src}
                </button>
              );
            })}
          </div>
        </div>

        {/* Keywords + Location + Pages */}
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
          <div className="sm:col-span-6">
            <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
              Palavras-chave (separadas por vírgula)
            </label>
            <Input
              value={keywordsText}
              onChange={(e) => setKeywordsText(e.target.value)}
              placeholder="desenvolvedor full stack, frontend, backend"
            />
          </div>
          <div className="sm:col-span-4">
            <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
              Cidade / Região
            </label>
            <Input
              value={filters.location}
              onChange={(e) => setFilters({ ...filters, location: e.target.value })}
              placeholder="Florianópolis, SC"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
              Páginas
            </label>
            <Input
              type="number"
              min={1}
              max={5}
              value={filters.max_pages}
              onChange={(e) =>
                setFilters({ ...filters, max_pages: Math.max(1, Math.min(5, Number(e.target.value) || 1)) })
              }
              className="font-mono-data"
            />
          </div>
        </div>

        {/* Levels & Modalities */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-2 block text-xs font-medium text-[var(--ink-secondary)]">
              Níveis aceitos
            </label>
            <div className="flex flex-wrap gap-1.5">
              {ALL_LEVELS.map((lvl) => {
                const active = filters.accepted_levels.includes(lvl);
                return (
                  <button
                    key={lvl}
                    type="button"
                    onClick={() =>
                      setFilters({
                        ...filters,
                        accepted_levels: toggleItem(filters.accepted_levels, lvl),
                      })
                    }
                    className={`btn-tactile rounded-[2px] border px-2.5 py-1 text-xs cursor-pointer ${
                      active
                        ? "border-[var(--accent-primary)] bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] font-medium"
                        : "border-[var(--border-hairline)] text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)]"
                    }`}
                  >
                    {lvl}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="mb-2 block text-xs font-medium text-[var(--ink-secondary)]">
              Modalidades aceitas
            </label>
            <div className="flex flex-wrap gap-1.5">
              {ALL_MODALITIES.map((mod) => {
                const active = filters.accepted_modalities.includes(mod);
                return (
                  <button
                    key={mod}
                    type="button"
                    onClick={() =>
                      setFilters({
                        ...filters,
                        accepted_modalities: toggleItem(filters.accepted_modalities, mod),
                      })
                    }
                    className={`btn-tactile rounded-[2px] border px-2.5 py-1 text-xs cursor-pointer ${
                      active
                        ? "border-[var(--accent-primary)] bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] font-medium"
                        : "border-[var(--border-hairline)] text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)]"
                    }`}
                  >
                    {mod}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Checkboxes */}
        <div className="flex flex-wrap gap-5 border-y border-[var(--border-hairline)] py-3 text-xs text-[var(--ink-primary)]">
          <label className="inline-flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={filters.apply_relevance_filter}
              onChange={(e) =>
                setFilters({ ...filters, apply_relevance_filter: e.target.checked })
              }
              className="accent-[var(--accent-primary)]"
            />
            Aplicar filtro de área/stack no título
          </label>
          <label className="inline-flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={filters.restrict_onsite_to_location}
              onChange={(e) =>
                setFilters({ ...filters, restrict_onsite_to_location: e.target.checked })
              }
              className="accent-[var(--accent-primary)]"
            />
            Restringir presencial/híbrida à cidade
          </label>
          <label className="inline-flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={filters.include_home_office}
              onChange={(e) =>
                setFilters({ ...filters, include_home_office: e.target.checked })
              }
              className="accent-[var(--accent-primary)]"
            />
            Incluir busca Home Office (Vagas.com.br)
          </label>
        </div>

        {/* Advanced terms */}
        <div>
          <button
            type="button"
            onClick={() => setShowAdvanced((v) => !v)}
            className="text-xs font-medium text-[var(--accent-primary)] hover:underline cursor-pointer"
          >
            {showAdvanced ? "Ocultar termos avançados de filtro" : "Editar termos relevantes, excluídos e cidade"}
          </button>

          {showAdvanced && (
            <div className="mt-3 space-y-3 rounded-[2px] border border-[var(--border-hairline)] bg-[var(--bg-canvas)] p-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
                  Termos aceitos para cidade (presencial/híbrida)
                </label>
                <Input
                  value={locationTermsText}
                  onChange={(e) => setLocationTermsText(e.target.value)}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
                  Termos relevantes no título
                </label>
                <Textarea
                  rows={2}
                  value={relevantText}
                  onChange={(e) => setRelevantText(e.target.value)}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-[var(--ink-secondary)]">
                  Termos excluídos no título
                </label>
                <Textarea
                  rows={3}
                  value={excludedText}
                  onChange={(e) => setExcludedText(e.target.value)}
                />
              </div>
            </div>
          )}
        </div>

        {/* Save preset + Launch actions */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border-hairline)] pt-4">
          <div className="flex items-center gap-2">
            <Input
              value={presetName}
              onChange={(e) => setPresetName(e.target.value)}
              placeholder="Salvar como preset..."
              className="h-8 w-48 text-xs"
            />
            <Button
              size="sm"
              variant="secondary"
              disabled={!presetName.trim() || savePresetMutation.isPending}
              onClick={() => savePresetMutation.mutate()}
            >
              <Save className="h-3.5 w-3.5" strokeWidth={1.75} />
              Salvar preset
            </Button>
          </div>

          <div className="flex items-center gap-2">
            <Badge tone="neutral" className="font-mono-data">
              {filters.sources.length} fonte(s)
            </Badge>
            <Button variant="ghost" onClick={onClose}>
              Cancelar
            </Button>
            <Button
              variant="primary"
              disabled={filters.sources.length === 0 || startMutation.isPending}
              onClick={() => startMutation.mutate()}
            >
              <Play className="h-3.5 w-3.5" strokeWidth={1.75} />
              {startMutation.isPending ? "Iniciando..." : "Iniciar Coleta"}
            </Button>
          </div>
        </div>
      </div>
    </Modal>
  );
}
