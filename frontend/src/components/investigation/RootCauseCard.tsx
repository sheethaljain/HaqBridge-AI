import { AlertTriangle, HelpCircle, Quote, RefreshCw, Sparkles } from 'lucide-react';
import type { DocumentRecord, RootCauseAnalysis } from '../../types';
import { Badge, Button, Card, ErrorState } from '../common/UI';

interface RootCauseCardProps {
  rootCauseAnalysis: RootCauseAnalysis | null;
  aiStatus: string;
  aiError?: string;
  documents: DocumentRecord[];
  retrying: boolean;
  onRetryAi: () => Promise<void>;
}

export function RootCauseCard({
  rootCauseAnalysis,
  aiStatus,
  aiError,
  documents,
  retrying,
  onRetryAi,
}: RootCauseCardProps) {
  const docNameById = Object.fromEntries(documents.map((d) => [d.id, d.original_filename]));

  if (aiStatus === 'error' || !rootCauseAnalysis) {
    return (
      <Card className="p-5 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-[#0F766E]" aria-hidden="true" />
            <h3 className="text-base font-semibold text-[#102E35]">
              Gemini Evidence-Based Root-Cause Analysis
            </h3>
          </div>
          <Badge tone="warning">AI Interpretation Unavailable</Badge>
        </div>
        <ErrorState
          title="AI interpretation temporarily unavailable"
          message={
            aiError ||
            'Deterministic findings above remain valid. You can retry only the Gemini interpretation stage.'
          }
          retryable
          onRetry={onRetryAi}
        />
        <Button variant="outline" size="sm" loading={retrying} onClick={onRetryAi}>
          <RefreshCw className="w-3.5 h-3.5" aria-hidden="true" />
          Retry Gemini Interpretation
        </Button>
      </Card>
    );
  }

  return (
    <Card className="p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-3">
        <div className="flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-[#0F766E]" aria-hidden="true" />
          <div>
            <h3 className="text-base font-semibold text-[#102E35]">
              Gemini Evidence-Based Root-Cause Analysis
            </h3>
            <p className="text-xs text-[#64748B]">
              AI interpretation grounded in deterministic findings and stored extraction snippets.
            </p>
          </div>
        </div>
        <Badge tone="teal">AI Explanation (Non-Authoritative)</Badge>
      </div>

      <p className="text-sm text-[#0F172A] leading-relaxed bg-[#F8FAFC] p-3.5 rounded-lg border border-[#E2E8F0]">
        {rootCauseAnalysis.summary}
      </p>

      <div className="space-y-3">
        {rootCauseAnalysis.root_causes.map((rc, index) => (
          <div
            key={rc.id}
            className="rounded-xl border border-[#E2E8F0] bg-white p-4 space-y-2.5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="w-6 h-6 rounded-full bg-[#102E35] text-white text-xs font-bold flex items-center justify-center">
                  {index + 1}
                </span>
                <h4 className="text-sm font-semibold text-[#0F172A]">{rc.title}</h4>
              </div>
              <div className="flex flex-wrap items-center gap-1.5">
                <Badge
                  tone={
                    rc.likelihood === 'high'
                      ? 'error'
                      : rc.likelihood === 'medium'
                        ? 'warning'
                        : 'neutral'
                  }
                >
                  {rc.likelihood} likelihood
                </Badge>
                <Badge tone={rc.explicitly_stated_in_rejection_notice ? 'info' : 'neutral'}>
                  {rc.explicitly_stated_in_rejection_notice
                    ? 'Explicit in notice'
                    : 'Inferred from evidence'}
                </Badge>
              </div>
            </div>

            <p className="text-sm text-[#334155]">{rc.explanation}</p>

            {rc.evidence.length > 0 && (
              <div className="space-y-1.5 pt-1">
                <div className="text-[11px] font-semibold text-[#475569] uppercase tracking-wider">
                  Cited Documentary Evidence
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  {rc.evidence.map((ev, i) => (
                    <div
                      key={`${ev.document_id}-${ev.field_name}-${i}`}
                      className="rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] p-2.5 text-xs"
                    >
                      <div className="font-semibold text-[#102E35]">
                        {docNameById[ev.document_id] || ev.document_id} • {ev.field_name}
                      </div>
                      {ev.observed_value && (
                        <div className="text-[#0F172A] font-medium mt-0.5">
                          Observed: {ev.observed_value}
                        </div>
                      )}
                      {ev.source_snippet && (
                        <div className="flex items-start gap-1 text-[11px] text-[#64748B] mt-1">
                          <Quote className="w-3 h-3 text-[#0F766E] shrink-0 mt-0.5" aria-hidden="true" />
                          <span className="italic">
                            "{ev.source_snippet}" {ev.page_number ? `(p.${ev.page_number})` : ''}
                          </span>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {rc.uncertainty && (
              <div className="flex items-start gap-1.5 text-xs text-[#92400E] bg-[#FFFBEB] border border-[#FDE68A] rounded-lg px-3 py-2">
                <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" aria-hidden="true" />
                <span>
                  <strong>Uncertainty:</strong> {rc.uncertainty}
                </span>
              </div>
            )}
          </div>
        ))}
      </div>

      {(rootCauseAnalysis.limitations.length > 0 ||
        rootCauseAnalysis.unresolved_questions.length > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
          {rootCauseAnalysis.limitations.length > 0 && (
            <div className="rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] p-3 text-xs">
              <div className="font-semibold text-[#102E35] mb-1">Analysis Limitations</div>
              <ul className="list-disc pl-4 space-y-1 text-[#475569]">
                {rootCauseAnalysis.limitations.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {rootCauseAnalysis.unresolved_questions.length > 0 && (
            <div className="rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] p-3 text-xs">
              <div className="font-semibold text-[#102E35] mb-1 flex items-center gap-1">
                <HelpCircle className="w-3.5 h-3.5 text-[#0F766E]" aria-hidden="true" />
                Unresolved Questions
              </div>
              <ul className="list-disc pl-4 space-y-1 text-[#475569]">
                {rootCauseAnalysis.unresolved_questions.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </Card>
  );
}
