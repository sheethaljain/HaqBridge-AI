import { AlertCircle, CheckCircle2, Info, ShieldCheck } from 'lucide-react';
import type { ReadinessIndicator as ReadinessType } from '../../types';
import { Badge, Card } from '../common/UI';

export function ReadinessIndicator({ readiness }: { readiness: ReadinessType }) {
  const toneMap = {
    assessment_incomplete: {
      ring: 'border-[#CBD5E1] text-[#475569] bg-[#F8FAFC]',
      badge: 'neutral' as const,
      icon: <Info className="w-4 h-4 text-[#64748B]" aria-hidden="true" />,
    },
    significant_issues: {
      ring: 'border-[#DC2626] text-[#B91C1C] bg-[#FEF2F2]',
      badge: 'error' as const,
      icon: <AlertCircle className="w-4 h-4 text-[#DC2626]" aria-hidden="true" />,
    },
    further_review_required: {
      ring: 'border-[#D97706] text-[#B45309] bg-[#FFFBEB]',
      badge: 'warning' as const,
      icon: <AlertCircle className="w-4 h-4 text-[#D97706]" aria-hidden="true" />,
    },
    minor_issues: {
      ring: 'border-[#0F766E] text-[#0F766E] bg-[#F0FDFA]',
      badge: 'teal' as const,
      icon: <ShieldCheck className="w-4 h-4 text-[#0F766E]" aria-hidden="true" />,
    },
    no_issues_detected: {
      ring: 'border-[#16A34A] text-[#15803D] bg-[#F0FDF4]',
      badge: 'success' as const,
      icon: <CheckCircle2 className="w-4 h-4 text-[#16A34A]" aria-hidden="true" />,
    },
  };

  const style = toneMap[readiness.category];

  return (
    <Card className="p-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div
            className={`w-20 h-20 rounded-2xl border-2 flex flex-col items-center justify-center shrink-0 ${style.ring}`}
          >
            {readiness.score !== null ? (
              <>
                <span className="text-2xl font-bold leading-none">{readiness.score}</span>
                <span className="text-[10px] font-medium mt-1">/ 100</span>
              </>
            ) : (
              <span className="text-[11px] font-semibold text-center px-1">Incomplete</span>
            )}
          </div>

          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-base font-semibold text-[#102E35]">
                Application Readiness Indicator
              </h3>
              <Badge tone={style.badge}>
                {style.icon}
                {readiness.label}
              </Badge>
            </div>
            <p className="text-xs text-[#64748B]">{readiness.disclaimer}</p>
            <p className="text-[11px] text-[#64748B]">
              Illustrative heuristic based on configured checks — not an official eligibility probability or approval guarantee.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 shrink-0">
          <div className="rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] px-3 py-2 text-center">
            <div className="text-lg font-bold text-[#0F172A]">{readiness.documents_analyzed}</div>
            <div className="text-[11px] text-[#64748B]">Documents</div>
          </div>
          <div className="rounded-lg bg-[#FEF2F2] border border-[#FECACA] px-3 py-2 text-center">
            <div className="text-lg font-bold text-[#B91C1C]">{readiness.critical_count}</div>
            <div className="text-[11px] text-[#991B1B]">Critical</div>
          </div>
          <div className="rounded-lg bg-[#FFFBEB] border border-[#FDE68A] px-3 py-2 text-center">
            <div className="text-lg font-bold text-[#B45309]">{readiness.warning_count}</div>
            <div className="text-[11px] text-[#92400E]">Warnings</div>
          </div>
          <div className="rounded-lg bg-[#F0FDF4] border border-[#BBF7D0] px-3 py-2 text-center">
            <div className="text-lg font-bold text-[#15803D]">{readiness.resolved_count}</div>
            <div className="text-[11px] text-[#166534]">Resolved</div>
          </div>
        </div>
      </div>
    </Card>
  );
}
