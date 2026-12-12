import type { DocumentRecord, Finding } from '../../types';
import { DOCUMENT_TYPE_LABELS, FIELD_LABELS } from '../../utils/formatters';
import { Badge, Card } from '../common/UI';

const COMPARED_FIELDS = [
  'applicant_name',
  'date_of_birth',
  'annual_income',
  'income_currency',
  'income_period',
  'issue_date',
  'expiry_date',
  'submission_date',
  'reference_number',
] as const;

export function ComparisonTable({
  documents,
  findings,
}: {
  documents: DocumentRecord[];
  findings: Finding[];
}) {
  const openFindings = findings.filter((f) => f.status !== 'resolved');

  const isCellFlagged = (docId: string, fieldName: string) =>
    openFindings.find(
      (f) =>
        f.involved_document_ids.includes(docId) && f.involved_fields.includes(fieldName),
    );

  return (
    <Card className="overflow-hidden">
      <div className="px-5 py-4 border-b border-[#E2E8F0] flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-[#102E35]">
            Cross-Document Field Comparison Matrix
          </h3>
          <p className="text-xs text-[#64748B]">
            Side-by-side comparison of confirmed extracted values across active case documents.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <Badge tone="error">Critical Mismatch</Badge>
          <Badge tone="warning">Needs Review</Badge>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs border-collapse">
          <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0]">
            <tr>
              <th className="py-3 px-4 font-semibold text-[#102E35] min-w-[170px]">Field</th>
              {documents.map((doc) => (
                <th key={doc.id} className="py-3 px-4 font-semibold text-[#102E35] min-w-[200px]">
                  <div className="truncate max-w-[220px]">{doc.original_filename}</div>
                  <div className="text-[11px] font-normal text-[#64748B]">
                    {DOCUMENT_TYPE_LABELS[doc.document_type]} (v{doc.version})
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E2E8F0]">
            {COMPARED_FIELDS.map((fieldKey) => (
              <tr key={fieldKey} className="hover:bg-[#F8FAFC]/60">
                <td className="py-3 px-4 font-medium text-[#334155]">
                  {FIELD_LABELS[fieldKey] || fieldKey}
                </td>
                {documents.map((doc) => {
                  const ext = doc.confirmed_extraction;
                  const fobj = ext ? ext.fields[fieldKey] : null;
                  const flag = isCellFlagged(doc.id, fieldKey);

                  const cellClass = flag
                    ? flag.severity === 'critical'
                      ? 'bg-[#FEF2F2] text-[#991B1B] font-semibold'
                      : 'bg-[#FFFBEB] text-[#92400E] font-semibold'
                    : 'text-[#0F172A]';

                  return (
                    <td key={`${doc.id}-${fieldKey}`} className={`py-3 px-4 align-top ${cellClass}`}>
                      <div>
                        {fobj && fobj.value !== null && String(fobj.value).trim() !== '' ? (
                          String(fobj.value)
                        ) : (
                          <span className="text-[#94A3B8] italic">
                            {fobj?.status === 'uncertain' || fobj?.status === 'unreadable'
                              ? `[${fobj.status}]`
                              : '—'}
                          </span>
                        )}
                      </div>
                      {flag && (
                        <div className="text-[10px] mt-1 underline decoration-dotted">
                          Flagged: {flag.rule_id}
                        </div>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
