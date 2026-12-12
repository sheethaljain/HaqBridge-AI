import { ArrowRight, CheckCircle2, AlertTriangle, Sparkles } from 'lucide-react';
import type { RevalidationDiff } from '../../types';
import { FIELD_LABELS } from '../../utils/formatters';
import { Badge, Card } from '../common/UI';

export function BeforeAfterDiff({ diff }: { diff: RevalidationDiff }) {
  return (
    <Card className="p-5 space-y-5 border-[#BBF7D0] bg-gradient-to-b from-[#F0FDF4]/60 to-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-3">
        <div>
          <h3 className="text-base font-semibold text-[#102E35] flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-[#16A34A]" aria-hidden="true" />
            Before &amp; After Revalidation Comparison
          </h3>
          <p className="text-xs text-[#64748B] mt-0.5">
            Replaced <strong>{diff.previous_document_name}</strong> with{' '}
            <strong>{diff.replacement_document_name}</strong>
          </p>
        </div>
        <Badge tone="success">Revalidation Completed</Badge>
      </div>

      {/* Metrics Delta */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
          <div className="text-xs font-medium text-[#64748B]">Open Issues Count</div>
          <div className="mt-2 flex items-center gap-3 text-xl font-bold">
            <span className="text-[#DC2626]">{diff.previous_issue_count}</span>
            <ArrowRight className="w-5 h-5 text-[#64748B]" aria-hidden="true" />
            <span className="text-[#16A34A]">{diff.current_issue_count}</span>
          </div>
        </div>

        <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
          <div className="text-xs font-medium text-[#64748B]">Application Readiness Score</div>
          <div className="mt-2 flex items-center gap-3 text-xl font-bold">
            <span className="text-[#D97706]">
              {diff.previous_readiness_score !== null ? `${diff.previous_readiness_score}/100` : 'N/A'}
            </span>
            <ArrowRight className="w-5 h-5 text-[#64748B]" aria-hidden="true" />
            <span className="text-[#16A34A]">
              {diff.current_readiness_score !== null ? `${diff.current_readiness_score}/100` : 'N/A'}
            </span>
          </div>
          <div className="text-xs text-[#475569] mt-1">
            {diff.previous_readiness_label} → <strong>{diff.current_readiness_label}</strong>
          </div>
        </div>
      </div>

      {/* Field-level changes */}
      {diff.field_changes.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-[#475569] mb-2">
            Confirmed Field Value Changes
          </h4>
          <div className="overflow-x-auto rounded-lg border border-[#E2E8F0] bg-white">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0]">
                <tr>
                  <th className="py-2 px-3 font-semibold">Field</th>
                  <th className="py-2 px-3 font-semibold">Previous Value</th>
                  <th className="py-2 px-3 font-semibold">Replacement Value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {diff.field_changes.map((fc) => (
                  <tr key={fc.field_name}>
                    <td className="py-2 px-3 font-medium">
                      {FIELD_LABELS[fc.field_name] || fc.field_name}
                    </td>
                    <td className="py-2 px-3 text-[#B91C1C] line-through">
                      {fc.previous_value ?? 'Missing'}
                    </td>
                    <td className="py-2 px-3 text-[#15803D] font-semibold">
                      {fc.new_value ?? 'Missing'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Findings Classification */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-xl border border-[#BBF7D0] bg-[#F0FDF4] p-4 space-y-2">
          <div className="text-xs font-semibold text-[#15803D] flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
            Resolved Findings ({diff.resolved_findings.length})
          </div>
          {diff.resolved_findings.length === 0 ? (
            <p className="text-xs text-[#475569]">No previously open findings were resolved.</p>
          ) : (
            <ul className="space-y-1.5 text-xs">
              {diff.resolved_findings.map((item) => (
                <li key={item.finding_id} className="bg-white rounded-lg p-2 border border-[#BBF7D0]">
                  <div className="font-semibold text-[#15803D]">{item.title}</div>
                  <div className="text-[#475569] mt-0.5">{item.summary}</div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-4 space-y-2">
          <div className="text-xs font-semibold text-[#B45309] flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4" aria-hidden="true" />
            Remaining &amp; Newly Detected ({diff.remaining_findings.length + diff.new_findings.length + diff.needs_review_findings.length})
          </div>
          {diff.remaining_findings.length === 0 &&
          diff.new_findings.length === 0 &&
          diff.needs_review_findings.length === 0 ? (
            <p className="text-xs text-[#475569]">No remaining or newly introduced findings.</p>
          ) : (
            <ul className="space-y-1.5 text-xs">
              {[...diff.remaining_findings, ...diff.new_findings, ...diff.needs_review_findings].map(
                (item) => (
                  <li key={`${item.classification}-${item.finding_id}`} className="bg-white rounded-lg p-2 border border-[#FDE68A]">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#0F172A]">{item.title}</span>
                      <Badge tone={item.classification === 'new' ? 'info' : 'warning'}>
                        {item.classification.replace('_', ' ')}
                      </Badge>
                    </div>
                    <div className="text-[#475569] mt-0.5">{item.summary}</div>
                  </li>
                ),
              )}
            </ul>
          )}
        </div>
      </div>
    </Card>
  );
}
