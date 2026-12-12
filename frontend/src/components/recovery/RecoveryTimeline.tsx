import { Building2, CheckCircle2, CheckSquare, RefreshCw, Sparkles, Square } from 'lucide-react';
import type { DocumentRecord, Finding, RecoveryRoadmap, TranslatedExplanation } from '../../types';
import { Badge, Button, Card, ErrorState } from '../common/UI';

interface RecoveryTimelineProps {
  roadmap: RecoveryRoadmap | null;
  aiStatus: string;
  aiError?: string;
  findings: Finding[];
  documents: DocumentRecord[];
  checklistState: Record<string, boolean>;
  translated?: TranslatedExplanation | null;
  retrying: boolean;
  onToggleChecklist: (actionId: string, completed: boolean) => Promise<void>;
  onRetryAi: () => Promise<void>;
}

export function RecoveryTimeline({
  roadmap,
  aiStatus,
  aiError,
  findings,
  documents,
  checklistState,
  translated,
  retrying,
  onToggleChecklist,
  onRetryAi,
}: RecoveryTimelineProps) {
  const findingMap = new Map(findings.map((f) => [f.id, f]));
  const docMap = new Map(documents.map((d) => [d.id, d.original_filename]));

  if (aiStatus === 'error' || !roadmap) {
    return (
      <Card className="p-5 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-base font-semibold text-[#102E35]">Personalized Recovery Roadmap</h3>
          <Badge tone="warning">AI Roadmap Unavailable</Badge>
        </div>
        <ErrorState
          title="Recovery roadmap generation temporarily unavailable"
          message={aiError || 'Deterministic findings are preserved. Retry AI planning below.'}
          retryable
          onRetry={onRetryAi}
        />
        <Button variant="outline" size="sm" loading={retrying} onClick={onRetryAi}>
          <RefreshCw className="w-3.5 h-3.5" aria-hidden="true" />
          Retry Recovery Roadmap
        </Button>
      </Card>
    );
  }

  const translatedActionMap = new Map(
    (translated?.actions ?? []).map((a) => [a.id, a]),
  );

  return (
    <Card className="p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-3">
        <div className="flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-[#0F766E]" aria-hidden="true" />
          <div>
            <h3 className="text-base font-semibold text-[#102E35]">
              Personalized Recovery Roadmap
            </h3>
            <p className="text-xs text-[#64748B]">
              AI-generated recovery suggestions tied to deterministic findings. Manual checklist progress is tracked separately from verified discrepancy resolution.
            </p>
          </div>
        </div>
        <Badge tone="teal">AI Suggestion</Badge>
      </div>

      {translated && (
        <div className="rounded-lg border border-[#BFDBFE] bg-[#EFF6FF] px-3 py-2 text-xs text-[#1E3A8A]">
          {translated.ai_translated_notice}
        </div>
      )}

      <p className="text-sm text-[#0F172A] bg-[#F8FAFC] p-3.5 rounded-lg border border-[#E2E8F0]">
        {translated ? translated.roadmap_summary : roadmap.summary}
      </p>

      <div className="space-y-3">
        {roadmap.actions.map((action) => {
          const tAct = translatedActionMap.get(action.id);
          const linkedFindings = action.finding_ids
            .map((fid) => findingMap.get(fid))
            .filter((f): f is Finding => Boolean(f));
          const allLinkedResolved =
            linkedFindings.length > 0 && linkedFindings.every((f) => f.status === 'resolved');
          const manualDone = Boolean(checklistState[action.id]);

          return (
            <div
              key={action.id}
              className={`rounded-xl border p-4 transition-colors duration-300 ${
                allLinkedResolved
                  ? 'border-[#BBF7D0] bg-[#F0FDF4]/60'
                  : 'border-[#E2E8F0] bg-white'
              }`}
            >
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <button
                    type="button"
                    onClick={() => onToggleChecklist(action.id, !manualDone)}
                    aria-label={`Mark step ${action.order} ${manualDone ? 'incomplete' : 'complete'}`}
                    className="mt-0.5 text-[#0F766E] hover:text-[#102E35] cursor-pointer shrink-0"
                  >
                    {manualDone ? (
                      <CheckSquare className="w-5 h-5" />
                    ) : (
                      <Square className="w-5 h-5 text-[#94A3B8]" />
                    )}
                  </button>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xs font-bold text-[#64748B]">STEP {action.order}</span>
                      <h4
                        className={`text-sm font-semibold ${
                          manualDone ? 'line-through text-[#64748B]' : 'text-[#0F172A]'
                        }`}
                      >
                        {tAct ? tAct.title : action.title}
                      </h4>
                    </div>
                    <p className="text-sm text-[#334155] mt-1">
                      {tAct ? tAct.description : action.description}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                  {allLinkedResolved && (
                    <Badge tone="success">
                      <CheckCircle2 className="w-3 h-3" aria-hidden="true" />
                      Verified Resolved
                    </Badge>
                  )}
                  <Badge
                    tone={
                      action.priority === 'high'
                        ? 'error'
                        : action.priority === 'medium'
                          ? 'warning'
                          : 'neutral'
                    }
                  >
                    {action.priority} priority
                  </Badge>
                  <Badge tone="neutral">{action.effort} effort</Badge>
                </div>
              </div>

              <div className="mt-3 pl-8 space-y-2 text-xs">
                <div className="rounded-lg bg-[#F0FDFA] border border-[#99F6E4] p-2.5 text-[#102E35]">
                  <strong>What to verify/correct:</strong>{' '}
                  {tAct ? tAct.verification_instruction : action.verification_instruction}
                </div>

                <div className="flex flex-wrap items-center gap-3 text-[#475569]">
                  {(tAct?.suggested_authority || action.suggested_authority) && (
                    <span className="inline-flex items-center gap-1">
                      <Building2 className="w-3.5 h-3.5 text-[#0F766E]" aria-hidden="true" />
                      Channel: {tAct?.suggested_authority || action.suggested_authority}
                    </span>
                  )}
                  {action.document_ids.length > 0 && (
                    <span>
                      Documents:{' '}
                      {action.document_ids.map((id) => docMap.get(id) || id).join(', ')}
                    </span>
                  )}
                </div>

                {linkedFindings.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {linkedFindings.map((lf) => (
                      <Badge
                        key={lf.id}
                        tone={lf.status === 'resolved' ? 'success' : 'neutral'}
                      >
                        Finding: {lf.rule_id} ({lf.status})
                      </Badge>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      <p className="text-xs text-[#64748B] border-t border-[#E2E8F0] pt-3">
        {translated ? translated.disclaimer : roadmap.disclaimer}
      </p>
    </Card>
  );
}
