import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Briefcase,
  Check,
  CheckCircle2,
  ChevronUp,
  Moon,
  Mountain,
  Palette,
  Radar,
  SlidersHorizontal,
  Sun,
  Type,
} from "lucide-react";
import type { SystemAIStatus } from "@/lib/types";
import {
  COLOR_PALETTES,
  FONT_FAMILIES,
  type ThemeMode,
  useAppearance,
} from "@/lib/appearance";
import { cn } from "@/components/ui/primitives";

export type NavTab = "jobs" | "scrapes" | "knowledge" | "settings";

interface AppShellProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  aiStatus?: SystemAIStatus;
  hasActiveScrape: boolean;
  children: React.ReactNode;
}

const NAV_ITEMS: {
  id: NavTab;
  label: string;
  icon: React.ComponentType<{ className?: string; strokeWidth?: number }>;
}[] = [
  { id: "jobs", label: "Vagas", icon: Briefcase },
  { id: "scrapes", label: "Coletas", icon: Radar },
  { id: "knowledge", label: "Base de Conhecimento", icon: BookOpen },
  { id: "settings", label: "Aparência & Sistema", icon: SlidersHorizontal },
];

const THEME_OPTIONS: {
  id: ThemeMode;
  label: string;
  icon: React.ComponentType<{ className?: string; strokeWidth?: number }>;
}[] = [
  { id: "light", label: "Claro", icon: Sun },
  { id: "semi-dark", label: "Semi-escuro", icon: Mountain },
  { id: "dark", label: "Escuro", icon: Moon },
];

export function AppShell({
  activeTab,
  onSelectTab,
  aiStatus,
  hasActiveScrape,
  children,
}: AppShellProps) {
  const { theme, setTheme, palette, setPalette, font, setFont } = useAppearance();
  const [popoverOpen, setPopoverOpen] = useState(false);
  const popoverRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!popoverOpen) return;
    const onPointerDown = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        setPopoverOpen(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setPopoverOpen(false);
    };
    window.addEventListener("mousedown", onPointerDown);
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("mousedown", onPointerDown);
      window.removeEventListener("keydown", onKey);
    };
  }, [popoverOpen]);

  const defaultProvider = aiStatus?.providers.find(
    (p) => p.id === aiStatus.settings.default_provider
  );
  const latexOk = aiStatus?.latex.available ?? false;
  const activePaletteMeta =
    COLOR_PALETTES.find((p) => p.id === palette) || COLOR_PALETTES[0];
  const isDarkSurface = theme !== "light";

  return (
    <div className="flex h-full min-h-screen w-full overflow-hidden bg-[var(--bg-canvas)]">
      {/* Sidebar */}
      <aside className="flex w-60 shrink-0 flex-col justify-between border-r border-[var(--border-rail)] bg-[var(--bg-rail)] text-[var(--ink-on-rail)]">
        <div>
          {/* Brand header */}
          <div className="flex items-center gap-3 border-b border-[var(--border-rail)] px-5 py-5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[var(--accent-primary)] text-[var(--ink-on-accent)] shadow-[var(--shadow-xs)]">
              <Briefcase className="h-4 w-4" strokeWidth={2} />
            </div>
            <div className="min-w-0">
              <div className="font-display text-[17px] font-bold tracking-[-0.02em] text-[var(--ink-on-rail)] leading-tight">
                Vagas Hub
              </div>
              <p className="mt-0.5 text-[11px] text-[var(--ink-on-rail-muted)] truncate">
                Scraping, ATS LaTeX &amp; Cartas
              </p>
            </div>
          </div>

          {/* Primary nav */}
          <nav className="flex flex-col gap-1 p-3" aria-label="Navegação principal">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onSelectTab(item.id)}
                  className={cn(
                    "btn-tactile group flex w-full items-center justify-between rounded-xl px-3.5 py-2.5 text-left text-[13px] font-medium cursor-pointer",
                    isActive
                      ? "bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] shadow-[var(--shadow-xs)]"
                      : "text-[var(--ink-on-rail-muted)] hover:bg-[var(--bg-rail-hover)] hover:text-[var(--ink-on-rail)]"
                  )}
                >
                  <span className="flex items-center gap-2.5">
                    <Icon
                      className={cn(
                        "h-4 w-4 shrink-0 transition-transform duration-150",
                        isActive
                          ? "text-[var(--accent-primary)]"
                          : "group-hover:scale-105"
                      )}
                      strokeWidth={isActive ? 2 : 1.75}
                    />
                    {item.label}
                  </span>
                  {item.id === "scrapes" && hasActiveScrape && (
                    <span
                      className="live-dot inline-block h-2 w-2 rounded-full bg-[var(--signal-success)] text-[var(--signal-success)]"
                      title="Coleta em andamento"
                    />
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Bottom controls: Quick Theme + Palette/Font Popover + Engine Status */}
        <div className="border-t border-[var(--border-rail)] p-3 space-y-3">
          {/* Quick Palette & Font Popover */}
          <div className="relative" ref={popoverRef}>
            <button
              type="button"
              onClick={() => setPopoverOpen((v) => !v)}
              aria-expanded={popoverOpen}
              aria-haspopup="dialog"
              className="btn-tactile flex w-full items-center justify-between gap-2 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 py-2 text-xs font-medium text-[var(--ink-primary)] hover:border-[var(--accent-soft-border)] hover:bg-[var(--bg-hover)] cursor-pointer shadow-[var(--shadow-xs)]"
            >
              <span className="flex items-center gap-2 min-w-0">
                <span
                  className="h-3.5 w-3.5 shrink-0 rounded-full ring-2 ring-[var(--accent-ring)]"
                  style={{
                    backgroundColor: isDarkSurface
                      ? activePaletteMeta.swatchDark
                      : activePaletteMeta.swatchLight,
                  }}
                />
                <span className="truncate">{activePaletteMeta.name}</span>
              </span>
              <ChevronUp
                className={cn(
                  "h-3.5 w-3.5 shrink-0 text-[var(--ink-muted)] transition-transform duration-200",
                  popoverOpen ? "rotate-180 text-[var(--accent-primary)]" : ""
                )}
                strokeWidth={2}
              />
            </button>

            {popoverOpen && (
              <div
                style={{ ["--popover-origin" as string]: "bottom left" }}
                className="animate-popover-enter absolute bottom-full left-0 z-50 mb-2 w-72 rounded-2xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] p-4 shadow-[var(--shadow-md)] space-y-4"
                role="dialog"
                aria-label="Personalização rápida de paleta e fonte"
              >
                {/* 10 Color Palettes */}
                <div>
                  <div className="mb-2 flex items-center justify-between">
                    <span className="flex items-center gap-1.5 text-[11px] font-semibold text-[var(--ink-secondary)]">
                      <Palette className="h-3.5 w-3.5 text-[var(--accent-primary)]" strokeWidth={1.9} />
                      Paleta de cores
                    </span>
                    <span className="text-[11px] font-medium text-[var(--accent-soft-ink)]">
                      {activePaletteMeta.name}
                    </span>
                  </div>
                  <div className="grid grid-cols-5 gap-2">
                    {COLOR_PALETTES.map((p) => {
                      const active = p.id === palette;
                      const swatchColor = isDarkSurface ? p.swatchDark : p.swatchLight;
                      return (
                        <button
                          key={p.id}
                          type="button"
                          onClick={() => setPalette(p.id)}
                          title={`${p.name} — ${p.description}`}
                          aria-label={`Paleta ${p.name}`}
                          aria-pressed={active}
                          className={cn(
                            "swatch-card relative flex h-9 w-full items-center justify-center rounded-xl border cursor-pointer",
                            active
                              ? "border-[var(--ink-primary)] ring-2 ring-[var(--accent-ring)]"
                              : "border-[var(--border-hairline)] hover:border-[var(--border-strong)]"
                          )}
                          style={{ backgroundColor: swatchColor }}
                        >
                          {active && (
                            <Check
                              className="animate-check-pop h-4 w-4 text-white drop-shadow-[0_1px_2px_rgba(0,0,0,0.4)]"
                              strokeWidth={2.5}
                            />
                          )}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* 4 Font Families */}
                <div className="border-t border-[var(--border-hairline)] pt-3">
                  <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold text-[var(--ink-secondary)]">
                    <Type className="h-3.5 w-3.5 text-[var(--accent-primary)]" strokeWidth={1.9} />
                    Fonte do sistema
                  </div>
                  <div className="grid grid-cols-2 gap-1.5">
                    {FONT_FAMILIES.map((f) => {
                      const active = f.id === font;
                      return (
                        <button
                          key={f.id}
                          type="button"
                          onClick={() => setFont(f.id)}
                          aria-pressed={active}
                          className={cn(
                            "btn-tactile flex items-center justify-between rounded-xl border px-2.5 py-2 text-left text-xs cursor-pointer",
                            active
                              ? "border-[var(--accent-primary)] bg-[var(--accent-soft)] text-[var(--accent-soft-ink)] font-semibold"
                              : "border-[var(--border-hairline)] bg-[var(--bg-canvas)] text-[var(--ink-secondary)] hover:border-[var(--border-strong)] hover:text-[var(--ink-primary)]"
                          )}
                          style={{ fontFamily: f.previewFont }}
                        >
                          <span className="truncate">{f.name}</span>
                          {active && <Check className="h-3 w-3 shrink-0" strokeWidth={2.5} />}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* 3-Mode Theme Switcher: Sun (Light) / Mountain (Semi-Dark) / Moon (Dark) */}
          <div
            className="grid grid-cols-3 gap-1 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-canvas)] p-1"
            role="radiogroup"
            aria-label="Modo de tema"
          >
            {THEME_OPTIONS.map((opt) => {
              const Icon = opt.icon;
              const active = theme === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => setTheme(opt.id)}
                  title={opt.label}
                  className={cn(
                    "btn-tactile flex flex-col items-center justify-center gap-0.5 rounded-lg py-1.5 text-[10px] font-medium cursor-pointer",
                    active
                      ? "bg-[var(--bg-surface)] text-[var(--accent-primary)] shadow-[var(--shadow-xs)]"
                      : "text-[var(--ink-muted)] hover:bg-[var(--bg-hover)] hover:text-[var(--ink-primary)]"
                  )}
                >
                  <Icon className="h-3.5 w-3.5" strokeWidth={active ? 2.1 : 1.75} />
                  <span>{opt.label === "Semi-escuro" ? "Semi" : opt.label}</span>
                </button>
              );
            })}
          </div>

          {/* Live local engine status */}
          <div className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-canvas)]/70 px-3 py-2.5 text-[11px] space-y-1.5">
            <div className="flex items-center justify-between gap-2 text-[var(--ink-muted)]">
              <span>Provedor IA</span>
              <span className="flex items-center gap-1 font-mono-data text-[var(--ink-primary)]">
                {defaultProvider?.available ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-[var(--signal-success)]" strokeWidth={2} />
                ) : (
                  <AlertTriangle className="h-3.5 w-3.5 text-[var(--signal-warn)]" strokeWidth={2} />
                )}
                {aiStatus?.settings.default_provider === "claude_cli"
                  ? "Claude"
                  : aiStatus?.settings.default_provider === "codex_cli"
                    ? "Codex"
                    : aiStatus?.settings.default_provider || "—"}
              </span>
            </div>
            <div className="flex items-center justify-between gap-2 text-[var(--ink-muted)]">
              <span>Compilador LaTeX</span>
              <span className="flex items-center gap-1 font-mono-data text-[var(--ink-primary)]">
                {latexOk ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-[var(--signal-success)]" strokeWidth={2} />
                ) : (
                  <AlertTriangle className="h-3.5 w-3.5 text-[var(--signal-warn)]" strokeWidth={2} />
                )}
                {latexOk ? "Online" : "Offline"}
              </span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main workspace */}
      <main className="flex-1 overflow-y-auto">{children}</main>
    </div>
  );
}
