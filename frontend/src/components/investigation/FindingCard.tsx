import { AlertOctagon, AlertTriangle, CheckCircle2, Info, Quote } from 'lucide-react';
import type { Finding } from '../../types';
import { Badge, Card } from '../common/UI';

export function FindingCard({ finding }: { finding: Finding }) {
  const isResolved = finding.status === 'resolved';

  const severityTone = isResolved
    ? 'success'
    : finding.severity === 'critical'
      ? 'error'
      : finding.severity === 'warning'
        ? 'warning'
        : 'info';

  const icon = isResolved ? (
    <CheckCircle2 className="w-4 h-4 text-[#16A34A]" aria-hidden="true" />
  ) : finding.severity === 'critical' ? (
    <AlertOctagon className="w-4 h-4 text-[#DC2626]" aria-hidden="true" />
  ) : finding.severity === 'warning' ? (
    <AlertTriangle className="w-4 h-4 text-[#D97706]" aria-hidden="true" />
  ) : (
    <Info className="w-4 h-4 text-[#2563EB]" aria-hidden="true" />
  );

  return (
    <Card
      className={`p-4 transition-colors duration-300 ${
        isResolved
          ? 'border-[#BBF7D0] bg-[#F0FDF4]/50'
          : finding.severity === 'critical'
            ? 'border-l-4 border-l-[#DC2626]'
            : finding.severity === 'warning'
              ? 'border-l-4 border-l-[#D97706]'
              : ''
      }`}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-start gap-2.5">
          <div className="mt-0.5 shrink-0">{icon}</div>
          <div>
            <h4 className="text-sm font-semibold text-[#0F172A]">{finding.title}</h4>
            <p className="text-xs text-[#64748B] font-mono mt-0.5">
              Deterministic Check • {finding.rule_id}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <Badge tone={severityTone}>{isResolved ? 'resolved' : finding.severity}</Badge>
          {!isResolved && (
            <Badge tone={finding.status === 'needs_review' ? 'warning' : 'neutral'}>
              {finding.status.replace('_', ' ')}
            </Badge>
          )}
        </div>
      </div>

      <p className="text-sm text-[#334155] mt-2.5">{finding.description}</p>

      {finding.conflicting_values.length > 0 && (
        <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          {finding.conflicting_values.map((cv, idx) => (
            <div
              key={`${cv.document_id}-${cv.field_name}-${idx}`}
              className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-2.5 text-xs"
            >
              <div className="font-semibold text-[#102E35] truncate">{cv.document_name}</div>
              <div className="mt-1 text-sm font-bold text-[#0F172A]">
                {cv.raw_value ?? 'Missing'}
              </div>
              {cv.source_snippet && (
                <div className="mt-1 flex items-start gap-1 text-[11px] text-[#475569]">
                  <Quote className="w-3 h-3 text-[#0F766E] shrink-0 mt-0.5" aria-hidden="true" />
                  <span className="italic">
                    "{cv.source_snippet}" {cv.page_number ? `(p.${cv.page_number})` : ''}
                  </span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
