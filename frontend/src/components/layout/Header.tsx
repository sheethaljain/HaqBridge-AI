import { Cpu, History, Home, SearchCheck } from 'lucide-react';
import type { HealthStatus } from '../../types';
import { Badge } from '../common/UI';

export type ActiveRoute = 'landing' | 'investigate' | 'history';

interface HeaderProps {
  activeRoute: ActiveRoute;
  onNavigate: (route: ActiveRoute) => void;
  health: HealthStatus | null;
  drawerOpen: boolean;
  onToggleDrawer: () => void;
  logCount: number;
}

export function Header({
  activeRoute,
  onNavigate,
  health,
  drawerOpen,
  onToggleDrawer,
  logCount,
}: HeaderProps) {
  return (
    <header className="bg-white border-b border-[#E2E8F0] sticky top-0 z-30">
      <div className="max-w-7xl mx-auto px-3 sm:px-6 py-2.5 sm:py-0 sm:h-16 flex flex-wrap items-center justify-between gap-2 sm:gap-4">
        <button
          type="button"
          onClick={() => onNavigate('landing')}
          className="flex items-center gap-2.5 text-left focus-visible:outline-2 focus-visible:outline-[#0F766E] rounded-lg cursor-pointer shrink-0"
        >
          <img src="/logo.svg" alt="HaqBridge AI logo" className="w-8 h-8 sm:w-9 sm:h-9 shrink-0" />
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <span className="font-bold text-[#102E35] text-base sm:text-lg tracking-tight whitespace-nowrap">
                HaqBridge AI
              </span>
              <span className="hidden md:inline-block text-[11px] font-medium px-2 py-0.5 rounded bg-[#F0FDFA] text-[#0F766E] border border-[#99F6E4] whitespace-nowrap">
                Prototype
              </span>
            </div>
            <p className="text-[11px] text-[#64748B] hidden md:block whitespace-nowrap">
              Your Benefits. Your Rights. Your Way Forward.
            </p>
          </div>
        </button>

        <nav
          className="flex items-center gap-1 order-3 sm:order-2 w-full sm:w-auto justify-center border-t sm:border-t-0 border-[#E2E8F0] pt-2 sm:pt-0"
          aria-label="Primary"
        >
          <button
            type="button"
            onClick={() => onNavigate('landing')}
            className={`px-2.5 sm:px-3 py-1.5 rounded-lg text-xs sm:text-sm font-medium inline-flex items-center gap-1.5 cursor-pointer whitespace-nowrap ${
              activeRoute === 'landing'
                ? 'bg-[#F0FDFA] text-[#0F766E]'
                : 'text-[#475569] hover:bg-[#F1F5F9]'
            }`}
          >
            <Home className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>Home</span>
          </button>
          <button
            type="button"
            onClick={() => onNavigate('investigate')}
            className={`px-2.5 sm:px-3 py-1.5 rounded-lg text-xs sm:text-sm font-medium inline-flex items-center gap-1.5 cursor-pointer whitespace-nowrap ${
              activeRoute === 'investigate'
                ? 'bg-[#F0FDFA] text-[#0F766E]'
                : 'text-[#475569] hover:bg-[#F1F5F9]'
            }`}
          >
            <SearchCheck className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>Investigation</span>
          </button>
          <button
            type="button"
            onClick={() => onNavigate('history')}
            className={`px-2.5 sm:px-3 py-1.5 rounded-lg text-xs sm:text-sm font-medium inline-flex items-center gap-1.5 cursor-pointer whitespace-nowrap ${
              activeRoute === 'history'
                ? 'bg-[#F0FDFA] text-[#0F766E]'
                : 'text-[#475569] hover:bg-[#F1F5F9]'
            }`}
          >
            <History className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>Cases</span>
          </button>
        </nav>

        <div className="flex items-center gap-2 order-2 sm:order-3 shrink-0">
          {health ? (
            health.gemini_configured ? (
              <Badge tone="teal" className="hidden lg:inline-flex whitespace-nowrap">
                Gemini: {health.gemini_model}
              </Badge>
            ) : (
              <Badge tone="warning" className="hidden lg:inline-flex whitespace-nowrap">
                Gemini Key Missing
              </Badge>
            )
          ) : null}

          <button
            type="button"
            onClick={onToggleDrawer}
            aria-expanded={drawerOpen}
            className={`inline-flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded-lg text-xs font-medium border cursor-pointer transition-colors whitespace-nowrap ${
              drawerOpen
                ? 'bg-[#102E35] text-white border-[#102E35]'
                : 'bg-white text-[#102E35] border-[#E2E8F0] hover:bg-[#F8FAFC]'
            }`}
          >
            <Cpu className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
            <span className="hidden sm:inline">Gemini Intelligence</span>
            <span className="sm:hidden">Gemini</span>
            {logCount > 0 && (
              <span className="px-1.5 py-0.2 rounded-full bg-[#14B8A6] text-white text-[10px] font-bold">
                {logCount}
              </span>
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
