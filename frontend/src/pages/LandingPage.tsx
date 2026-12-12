import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileSearch,
  GitFork,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import type { HealthStatus } from '../types';
import { Badge, Button, Card } from '../components/common/UI';

interface LandingPageProps {
  health: HealthStatus | null;
  busy: boolean;
  onStartInvestigation: () => void;
  onTryDemoCase: () => Promise<void>;
}

export function LandingPage({
  health,
  busy,
  onStartInvestigation,
  onTryDemoCase,
}: LandingPageProps) {
  return (
    <div className="space-y-8">
      {health && !health.gemini_configured && (
        <div
          role="alert"
          className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-4 flex items-start gap-3 text-xs text-[#92400E]"
        >
          <AlertTriangle className="w-4 h-4 text-[#D97706] shrink-0 mt-0.5" aria-hidden="true" />
          <div>
            <strong>Setup Notice:</strong> <code>GEMINI_API_KEY</code> is not configured in{' '}
            <code>backend/.env</code>. You can explore case creation and upload validation, and set{' '}
            <code>GEMINI_API_KEY</code> on the backend to enable live multimodal Gemini extraction and reasoning.
          </div>
        </div>
      )}

      {/* Hero */}
      <Card className="p-6 sm:p-10 bg-white">
        <div className="max-w-3xl space-y-5">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="teal">Multimodal Benefit Application Debugger</Badge>
            <Badge tone="neutral">Powered by Google Gemini</Badge>
          </div>

          <h1 className="text-3xl sm:text-4xl font-bold text-[#102E35] tracking-tight leading-tight">
            Understand what went wrong. Know what to do next.
          </h1>

          <p className="text-base text-[#475569] leading-relaxed">
            Investigate rejected benefit applications, identify document discrepancies, and prepare
            your next steps with evidence-based AI assistance. HaqBridge pairs Gemini multimodal
            document reading with deterministic cross-document checks and an interactive evidence
            graph.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Button variant="primary" size="lg" onClick={onStartInvestigation} disabled={busy}>
              Start Investigation
              <ArrowRight className="w-4 h-4" aria-hidden="true" />
            </Button>
            <Button
              variant="secondary"
              size="lg"
              onClick={onTryDemoCase}
              loading={busy}
              disabled={busy}
            >
              <Sparkles className="w-4 h-4 text-[#14B8A6]" aria-hidden="true" />
              Try Demo Case
            </Button>
          </div>

          <p className="text-xs text-[#64748B] pt-1">
            HaqBridge helps you prepare and understand your application. It does not determine
            official eligibility or guarantee approval.
          </p>
        </div>
      </Card>

      {/* Core Product Benefits */}
      <section aria-label="Core capabilities" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5 space-y-2">
          <div className="w-9 h-9 rounded-lg bg-[#F0FDFA] border border-[#99F6E4] flex items-center justify-center text-[#0F766E]">
            <FileSearch className="w-5 h-5" aria-hidden="true" />
          </div>
          <h2 className="text-sm font-semibold text-[#102E35]">Direct Multimodal Extraction</h2>
          <p className="text-xs text-[#64748B] leading-relaxed">
            Gemini reads PDFs and images directly to extract structured fields with verbatim source snippets and human review.
          </p>
        </Card>

        <Card className="p-5 space-y-2">
          <div className="w-9 h-9 rounded-lg bg-[#F0FDFA] border border-[#99F6E4] flex items-center justify-center text-[#0F766E]">
            <ShieldCheck className="w-5 h-5" aria-hidden="true" />
          </div>
          <h2 className="text-sm font-semibold text-[#102E35]">Deterministic Cross-Checks</h2>
          <p className="text-xs text-[#64748B] leading-relaxed">
            Exact Python rules detect name spelling variations, income mismatches, date conflicts, and missing records predictably.
          </p>
        </Card>

        <Card className="p-5 space-y-2">
          <div className="w-9 h-9 rounded-lg bg-[#F0FDFA] border border-[#99F6E4] flex items-center justify-center text-[#0F766E]">
            <GitFork className="w-5 h-5" aria-hidden="true" />
          </div>
          <h2 className="text-sm font-semibold text-[#102E35]">Interactive Evidence Graph</h2>
          <p className="text-xs text-[#64748B] leading-relaxed">
            Visually trace how documents, extracted values, contradictions, and scheme rules connect with clickable citations.
          </p>
        </Card>

        <Card className="p-5 space-y-2">
          <div className="w-9 h-9 rounded-lg bg-[#F0FDFA] border border-[#99F6E4] flex items-center justify-center text-[#0F766E]">
            <RefreshCw className="w-5 h-5" aria-hidden="true" />
          </div>
          <h2 className="text-sm font-semibold text-[#102E35]">Fix &amp; Revalidate Loop</h2>
          <p className="text-xs text-[#64748B] leading-relaxed">
            Upload a corrected document to re-extract, rerun validation, and compare resolved vs. remaining issues before reapplying.
          </p>
        </Card>
      </section>

      {/* How It Works */}
      <Card className="p-6">
        <h2 className="text-base font-semibold text-[#102E35] mb-4">
          How the 6-Step Investigation Works
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {[
            ['1. Upload', 'Add application, certificates, and notice'],
            ['2. Review', 'Verify or edit Gemini-extracted fields'],
            ['3. Investigate', 'Inspect findings & evidence graph'],
            ['4. Recovery', 'Follow ordered correction actions'],
            ['5. Revalidate', 'Replace a file & see before/after diff'],
            ['6. Summary', 'Export report or draft review letter'],
          ].map(([title, desc]) => (
            <div key={title} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3">
              <div className="text-xs font-bold text-[#0F766E] flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" />
                {title}
              </div>
              <p className="text-[11px] text-[#475569] mt-1">{desc}</p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
