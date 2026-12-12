import { useCallback, useEffect, useState } from 'react';
import { api } from './services/api';
import type { CaseDetail, CaseSummary, HealthStatus, SchemeConfig } from './types';
import { AppShell } from './components/layout/AppShell';
import type { ActiveRoute } from './components/layout/Header';
import { CaseHistoryPage } from './pages/CaseHistoryPage';
import { InvestigationPage } from './pages/InvestigationPage';
import { LandingPage } from './pages/LandingPage';

export default function App() {
  const [route, setRoute] = useState<ActiveRoute>('landing');
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [schemes, setSchemes] = useState<SchemeConfig[]>([]);
  const [currentCase, setCurrentCase] = useState<CaseDetail | null>(null);
  const [caseHistory, setCaseHistory] = useState<CaseSummary[]>([]);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const refreshMetadata = useCallback(async () => {
    try {
      const [h, s] = await Promise.all([api.getHealth(), api.getSchemes()]);
      setHealth(h);
      setSchemes(s.schemes);
    } catch {
      // Handled gracefully in UI
    }
  }, []);

  const refreshHistory = useCallback(async () => {
    try {
      const list = await api.listCases();
      setCaseHistory(list);
    } catch {
      // ignore if backend down
    }
  }, []);

  useEffect(() => {
    void refreshMetadata();
    void refreshHistory();
  }, [refreshMetadata, refreshHistory]);

  const handleTryDemo = async () => {
    setBusy(true);
    try {
      const demo = await api.loadDemoCase();
      setCurrentCase(demo);
      setRoute('investigate');
      await refreshHistory();
    } finally {
      setBusy(false);
    }
  };

  const handleOpenCase = async (caseId: string) => {
    setBusy(true);
    try {
      const loaded = await api.getCase(caseId);
      setCurrentCase(loaded);
      setRoute('investigate');
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteCase = async (caseId: string) => {
    setBusy(true);
    try {
      await api.deleteCase(caseId);
      if (currentCase?.id === caseId) {
        setCurrentCase(null);
      }
      await refreshHistory();
    } finally {
      setBusy(false);
    }
  };

  const handleNavigate = (next: ActiveRoute) => {
    setRoute(next);
    if (next === 'history') {
      void refreshHistory();
    }
  };

  return (
    <AppShell
      activeRoute={route}
      onNavigate={handleNavigate}
      health={health}
      drawerOpen={drawerOpen}
      onToggleDrawer={() => setDrawerOpen((o) => !o)}
      geminiLogs={currentCase?.gemini_logs ?? []}
    >
      {route === 'landing' && (
        <LandingPage
          health={health}
          busy={busy}
          onStartInvestigation={() => {
            setCurrentCase(null);
            setRoute('investigate');
          }}
          onTryDemoCase={handleTryDemo}
        />
      )}

      {route === 'investigate' && (
        <InvestigationPage
          schemes={schemes}
          caseDetail={currentCase}
          onCaseUpdated={(updated) => {
            setCurrentCase(updated);
            void refreshHistory();
          }}
        />
      )}

      {route === 'history' && (
        <CaseHistoryPage
          cases={caseHistory}
          busy={busy}
          onOpenCase={handleOpenCase}
          onDeleteCase={handleDeleteCase}
          onNewCase={() => {
            setCurrentCase(null);
            setRoute('investigate');
          }}
        />
      )}
    </AppShell>
  );
}
