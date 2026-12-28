import React from "react";
import { BookOpen, Briefcase, Radar, Settings, CheckCircle2, AlertTriangle } from "lucide-react";
import type { SystemAIStatus } from "@/lib/types";
import { cn } from "@/components/ui/primitives";

export type NavTab = "jobs" | "scrapes" | "knowledge" | "settings";

interface AppShellProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  aiStatus?: SystemAIStatus;
  hasActiveScrape: boolean;
  children: React.ReactNode;
}

const NAV_ITEMS: { id: NavTab; label: string; icon: React.ComponentType<{ className?: string; strokeWidth?: number }> }[] = [
  { id: "jobs", label: "Vagas", icon: Briefcase },
  { id: "scrapes", label: "Coletas", icon: Radar },
  { id: "knowledge", label: "Base de Conhecimento", icon: BookOpen },
  { id: "settings", label: "IA & LaTeX", icon: Settings },
];

export function AppShell({
  activeTab,
  onSelectTab,
  aiStatus,
  hasActiveScrape,
  children,
}: AppShellProps) {
  const defaultProvider = aiStatus?.providers.find(
    (p) => p.id === aiStatus.settings.default_provider
  );
  const latexOk = aiStatus?.latex.available ?? false;

  return (
    <div className="flex h-full min-h-screen w-full overflow-hidden bg-[var(--bg-canvas)]">
      {/* Committed deep-forest navigation rail (Operate mode) */}
      <aside className="flex w-56 shrink-0 flex-col justify-between border-r border-[var(--border-rail)] bg-[var(--bg-rail)] text-[var(--ink-on-rail)]">
        <div>
          <div className="border-b border-[var(--border-rail)] px-5 py-5">
            <div className="font-display text-xl font-semibold tracking-tight text-[var(--ink-on-rail)]">
              Vagas Hub
            </div>
            <p className="mt-1 text-[11px] text-[var(--ink-on-rail-muted)]">
              Scraping, ATS LaTeX &amp; Cartas
            </p>
          </div>

          <nav className="flex flex-col gap-0.5 p-2.5" aria-label="Navegação principal">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onSelectTab(item.id)}
                  className={cn(
                    "btn-tactile flex w-full items-center justify-between rounded-[2px] px-3 py-2 text-left text-[13px] font-medium cursor-pointer",
                    isActive
                      ? "bg-[var(--bg-rail-active)] text-white"
                      : "text-[var(--ink-on-rail-muted)] hover:bg-[var(--bg-rail-hover)] hover:text-white"
                  )}
                >
                  <span className="flex items-center gap-2.5">
                    <Icon className="h-4 w-4 shrink-0" strokeWidth={1.75} />
                    {item.label}
                  </span>
                  {item.id === "scrapes" && hasActiveScrape && (
                    <span className="inline-block h-2 w-2 rounded-full bg-[#4ade80]" title="Coleta em andamento" />
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Live local engine status footer */}
        <div className="border-t border-[var(--border-rail)] p-3.5 text-[11px] space-y-2">
          <div className="flex items-center justify-between gap-2 text-[var(--ink-on-rail-muted)]">
            <span>Provedor IA</span>
            <span className="flex items-center gap-1 font-mono-data text-[var(--ink-on-rail)]">
              {defaultProvider?.available ? (
                <CheckCircle2 className="h-3.5 w-3.5 text-[#5eead4]" strokeWidth={1.75} />
              ) : (
                <AlertTriangle className="h-3.5 w-3.5 text-[#fbbf24]" strokeWidth={1.75} />
              )}
              {aiStatus?.settings.default_provider === "claude_cli"
                ? "Claude"
                : aiStatus?.settings.default_provider === "codex_cli"
                  ? "Codex"
                  : aiStatus?.settings.default_provider || "—"}
            </span>
          </div>
          <div className="flex items-center justify-between gap-2 text-[var(--ink-on-rail-muted)]">
            <span>Compilador LaTeX</span>
            <span className="flex items-center gap-1 font-mono-data text-[var(--ink-on-rail)]">
              {latexOk ? (
                <CheckCircle2 className="h-3.5 w-3.5 text-[#5eead4]" strokeWidth={1.75} />
              ) : (
                <AlertTriangle className="h-3.5 w-3.5 text-[#fbbf24]" strokeWidth={1.75} />
              )}
              {latexOk ? "Online" : "Offline"}
            </span>
          </div>
        </div>
      </aside>

      {/* Main workspace */}
      <main className="flex-1 overflow-y-auto">{children}</main>
    </div>
  );
}
