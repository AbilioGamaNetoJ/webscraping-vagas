import React, { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Toaster } from "sonner";
import { api } from "@/lib/api";
import { AppShell, type NavTab } from "@/components/layout/AppShell";
import { JobsPage } from "@/pages/JobsPage";
import { ScrapesPage } from "@/pages/ScrapesPage";
import { KnowledgePage } from "@/pages/KnowledgePage";
import { SettingsPage } from "@/pages/SettingsPage";

export default function App() {
  const qc = useQueryClient();
  const [activeTab, setActiveTab] = useState<NavTab>("jobs");
  const [liveRunId, setLiveRunId] = useState<string | null>(null);

  const { data: aiStatus } = useQuery({
    queryKey: ["ai-status"],
    queryFn: api.getAIStatus,
    refetchInterval: 30000,
  });

  const { data: activeScrape } = useQuery({
    queryKey: ["active-scrape"],
    queryFn: api.getActiveScrape,
  });

  useEffect(() => {
    if (activeScrape?.active_run_id && !liveRunId) {
      setLiveRunId(activeScrape.active_run_id);
    }
  }, [activeScrape?.active_run_id, liveRunId]);

  const handleScrapeFinished = () => {
    qc.invalidateQueries({ queryKey: ["jobs"] });
    qc.invalidateQueries({ queryKey: ["scrapes"] });
    qc.invalidateQueries({ queryKey: ["active-scrape"] });
  };

  return (
    <>
      <AppShell
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        aiStatus={aiStatus}
        hasActiveScrape={Boolean(activeScrape?.active_run_id)}
      >
        {activeTab === "jobs" && (
          <JobsPage
            aiStatus={aiStatus}
            liveRunId={liveRunId}
            onStartScrapeRun={(runId) => setLiveRunId(runId)}
            onScrapeFinished={handleScrapeFinished}
          />
        )}
        {activeTab === "scrapes" && (
          <ScrapesPage
            liveRunId={liveRunId}
            onStartScrapeRun={(runId) => setLiveRunId(runId)}
            onScrapeFinished={handleScrapeFinished}
          />
        )}
        {activeTab === "knowledge" && <KnowledgePage />}
        {activeTab === "settings" && <SettingsPage aiStatus={aiStatus} />}
      </AppShell>

      <Toaster position="bottom-right" richColors closeButton />
    </>
  );
}
