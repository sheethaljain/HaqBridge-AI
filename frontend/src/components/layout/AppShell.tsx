import type { ReactNode } from 'react';
import type { GeminiCallLogEntry, HealthStatus } from '../../types';
import { GeminiCallLog } from '../developer/GeminiCallLog';
import { Disclaimer } from './Disclaimer';
import { Header, type ActiveRoute } from './Header';

interface AppShellProps {
  activeRoute: ActiveRoute;
  onNavigate: (route: ActiveRoute) => void;
  health: HealthStatus | null;
  drawerOpen: boolean;
  onToggleDrawer: () => void;
  geminiLogs: GeminiCallLogEntry[];
  children: ReactNode;
}

export function AppShell({
  activeRoute,
  onNavigate,
  health,
  drawerOpen,
  onToggleDrawer,
  geminiLogs,
  children,
}: AppShellProps) {
  return (
    <div className="min-h-screen flex flex-col bg-[#F5F7FA] text-[#0F172A]">
      <Disclaimer />
      <Header
        activeRoute={activeRoute}
        onNavigate={onNavigate}
        health={health}
        drawerOpen={drawerOpen}
        onToggleDrawer={onToggleDrawer}
        logCount={geminiLogs.length}
      />

      {drawerOpen && (
        <GeminiCallLog
          logs={geminiLogs}
          health={health}
          onClose={onToggleDrawer}
        />
      )}

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {children}
      </main>

      <footer className="border-t border-[#E2E8F0] bg-white py-4 px-4 sm:px-6 text-xs text-[#64748B]">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>
            HaqBridge AI — Application Preparation &amp; Recovery Assistance (Not an official government portal)
          </span>
          <span>Powered by Google Gemini • Deterministic Cross-Document Validation</span>
        </div>
      </footer>
    </div>
  );
}
