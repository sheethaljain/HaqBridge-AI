import { useEffect, useState } from 'react';
import { CheckCircle2, Eye, FileEdit, Info, Quote } from 'lucide-react';
import type {
  DocumentExtraction,
  DocumentRecord,
  DocumentType,
  ExtractedField,
  ExtractionStatus,
} from '../../types';
import { DOCUMENT_TYPE_LABELS, FIELD_LABELS } from '../../utils/formatters';
import { Badge, Button, Card } from '../common/UI';

export interface ExtractionDraft {
  document_id: string;
  document_type: DocumentType;
  fields: Record<string, ExtractedField>;
  rejection_reason: string | null;
}

interface ExtractionReviewProps {
  documents: DocumentRecord[];
  busy: boolean;
  submitLabel?: string;
  onPreviewDocument: (doc: DocumentRecord) => void;
  onConfirmAndContinue: (drafts: ExtractionDraft[]) => Promise<void>;
}

const KEY_FIELDS = [
  'applicant_name',
  'father_or_guardian_name',
  'date_of_birth',
  'annual_income',
  'income_currency',
  'income_period',
  'issue_date',
  'expiry_date',
  'submission_date',
  'issuing_authority',
  'reference_number',
  'scheme_name',
  'application_status',
  'address',
] as const;

function buildInitialDrafts(documents: DocumentRecord[]): Record<string, ExtractionDraft> {
  const map: Record<string, ExtractionDraft> = {};
  for (const doc of documents) {
    const ext: DocumentExtraction | null = doc.confirmed_extraction ?? doc.original_extraction;
    if (!ext) continue;
    const fieldsCopy: Record<string, ExtractedField> = {};
    for (const key of KEY_FIELDS) {
      fieldsCopy[key] = { ...ext.fields[key] };
    }
    map[doc.id] = {
      document_id: doc.id,
      document_type: ext.document_type,
      fields: fieldsCopy,
      rejection_reason: ext.rejection_reason,
    };
  }
  return map;
}

function statusBadgeTone(status: ExtractionStatus): 'success' | 'neutral' | 'warning' | 'error' {
  if (status === 'extracted') return 'success';
  if (status === 'uncertain') return 'warning';
  if (status === 'unreadable') return 'error';
  return 'neutral';
}

export function ExtractionReview({
  documents,
  busy,
  submitLabel = 'Confirm and Investigate',
  onPreviewDocument,
  onConfirmAndContinue,
}: ExtractionReviewProps) {
  const [drafts, setDrafts] = useState<Record<string, ExtractionDraft>>(() =>
    buildInitialDrafts(documents),
  );
  const [showAllFields, setShowAllFields] = useState<Record<string, boolean>>({});

  useEffect(() => {
    setDrafts(buildInitialDrafts(documents));
  }, [documents]);

  const updateField = (
    docId: string,
    fieldKey: string,
    newVal: string,
    origField?: ExtractedField,
  ) => {
    setDrafts((prev) => {
      const current = prev[docId];
      if (!current) return prev;
      const cleaned = newVal === '' ? null : newVal;
      const origVal = origField?.value ?? null;
      const isEdited = String(origVal ?? '') !== String(cleaned ?? '');
      const nextStatus: ExtractionStatus = cleaned === null ? 'missing' : 'extracted';
      return {
        ...prev,
        [docId]: {
          ...current,
          fields: {
            ...current.fields,
            [fieldKey]: {
              ...current.fields[fieldKey],
              value: cleaned,
              status: nextStatus,
              user_edited: isEdited,
            },
          },
        },
      };
    });
  };

  const updateDocType = (docId: string, docType: DocumentType) => {
    setDrafts((prev) => ({
      ...prev,
      [docId]: { ...prev[docId], document_type: docType },
    }));
  };

  const updateRejectionReason = (docId: string, reason: string) => {
    setDrafts((prev) => ({
      ...prev,
      [docId]: { ...prev[docId], rejection_reason: reason || null },
    }));
  };

  const handleSubmit = async () => {
    const payload = Object.values(drafts);
    await onConfirmAndContinue(payload);
  };

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-[#99F6E4] bg-[#F0FDFA] p-4 flex items-start gap-3 text-xs text-[#102E35]">
        <Info className="w-4 h-4 text-[#0F766E] shrink-0 mt-0.5" aria-hidden="true" />
        <div className="space-y-1">
          <p className="font-semibold text-sm">Human-in-the-Loop Extraction Review</p>
          <p>
            Review the fields extracted by Google Gemini against each original document. Correct any
            extraction errors before running cross-document validation. Edits are saved as{' '}
            <strong>User verified/edited</strong> while preserving the original AI extraction, and do
            not alter the underlying official files.
          </p>
        </div>
      </div>

      {documents.map((doc) => {
        const draft = drafts[doc.id];
        const orig = doc.original_extraction;
        if (!draft) return null;

        const showAll = !!showAllFields[doc.id];
        const visibleFields = KEY_FIELDS.filter((k) => {
          if (showAll) return true;
          const f = draft.fields[k];
          return (
            f.value !== null ||
            f.status === 'uncertain' ||
            f.status === 'unreadable' ||
            ['applicant_name', 'annual_income', 'date_of_birth', 'issue_date', 'expiry_date'].includes(k)
          );
        });

        return (
          <Card key={doc.id} className="p-5">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-4 border-b border-[#E2E8F0]">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-base font-semibold text-[#0F172A]">
                    {doc.original_filename}
                  </h3>
                  <Badge tone="teal">v{doc.version}</Badge>
                </div>
                <p className="text-xs text-[#64748B] mt-0.5">
                  AI-detected type:{' '}
                  {orig ? DOCUMENT_TYPE_LABELS[orig.document_type] : 'Unknown'}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <label htmlFor={`doctype-${doc.id}`} className="text-xs font-medium text-[#475569]">
                  Document Type:
                </label>
                <select
                  id={`doctype-${doc.id}`}
                  value={draft.document_type}
                  onChange={(e) => updateDocType(doc.id, e.target.value as DocumentType)}
                  className="rounded-lg border border-[#E2E8F0] px-2.5 py-1.5 text-xs font-medium bg-white"
                >
                  {Object.entries(DOCUMENT_TYPE_LABELS).map(([val, lbl]) => (
                    <option key={val} value={val}>
                      {lbl}
                    </option>
                  ))}
                </select>
                <Button variant="outline" size="sm" onClick={() => onPreviewDocument(doc)}>
                  <Eye className="w-3.5 h-3.5" aria-hidden="true" />
                  Preview PDF/Image
                </Button>
              </div>
            </div>

            {orig?.warnings && orig.warnings.length > 0 && (
              <div className="mt-3 rounded-lg bg-[#FFFBEB] border border-[#FDE68A] p-2.5 text-xs text-[#92400E]">
                <strong>Extraction Warnings:</strong> {orig.warnings.join(' • ')}
              </div>
            )}

            <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4">
              {visibleFields.map((fieldKey) => {
                const field = draft.fields[fieldKey];
                const origField = orig?.fields[fieldKey];
                const inputId = `${doc.id}-${fieldKey}`;
                return (
                  <div
                    key={fieldKey}
                    className={`rounded-lg border p-3 ${
                      field.user_edited
                        ? 'border-[#0F766E] bg-[#F0FDFA]/50'
                        : 'border-[#E2E8F0] bg-[#F8FAFC]'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 mb-1.5">
                      <label htmlFor={inputId} className="text-xs font-semibold text-[#102E35]">
                        {FIELD_LABELS[fieldKey] || fieldKey}
                      </label>
                      <div className="flex items-center gap-1.5">
                        {field.user_edited && (
                          <Badge tone="teal">
                            <FileEdit className="w-3 h-3" aria-hidden="true" />
                            User verified/edited
                          </Badge>
                        )}
                        <Badge tone={statusBadgeTone(field.status)}>{field.status}</Badge>
                      </div>
                    </div>

                    <input
                      id={inputId}
                      type="text"
                      value={field.value !== null && field.value !== undefined ? String(field.value) : ''}
                      placeholder="Not present in document (leave blank if missing)"
                      onChange={(e) => updateField(doc.id, fieldKey, e.target.value, origField)}
                      className="w-full rounded-md border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-sm text-[#0F172A] focus:outline-2 focus:outline-[#0F766E]"
                    />

                    <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#64748B]">
                      <span>
                        {field.confidence !== null
                          ? `AI-estimated confidence (not calibrated): ${Math.round(field.confidence * 100)}%`
                          : 'AI-estimated confidence: Not available'}
                      </span>
                      {field.page_number !== null && <span>Page {field.page_number}</span>}
                    </div>

                    {field.source_snippet && (
                      <div className="mt-1.5 flex items-start gap-1.5 text-[11px] text-[#475569] bg-white rounded border border-[#E2E8F0] px-2 py-1">
                        <Quote className="w-3 h-3 text-[#0F766E] shrink-0 mt-0.5" aria-hidden="true" />
                        <span className="italic">"{field.source_snippet}"</span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {(draft.document_type === 'rejection_notice' || draft.rejection_reason) && (
              <div className="mt-4 rounded-lg border border-[#FECACA] bg-[#FEF2F2]/60 p-3">
                <label
                  htmlFor={`${doc.id}-rej-reason`}
                  className="block text-xs font-semibold text-[#991B1B] mb-1"
                >
                  Extracted Rejection Reason Text
                </label>
                <textarea
                  id={`${doc.id}-rej-reason`}
                  rows={2}
                  value={draft.rejection_reason ?? ''}
                  onChange={(e) => updateRejectionReason(doc.id, e.target.value)}
                  className="w-full rounded-md border border-[#FCA5A5] bg-white px-2.5 py-1.5 text-sm text-[#0F172A]"
                />
              </div>
            )}

            <div className="mt-3 flex justify-end">
              <button
                type="button"
                onClick={() => setShowAllFields((p) => ({ ...p, [doc.id]: !p[doc.id] }))}
                className="text-xs font-medium text-[#0F766E] hover:underline cursor-pointer"
              >
                {showAll ? 'Show key fields only' : 'Show all 14 schema fields'}
              </button>
            </div>
          </Card>
        );
      })}

      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-white rounded-xl border border-[#E2E8F0] p-4">
        <p className="text-xs text-[#64748B]">
          Confirming runs the deterministic contradiction engine, Gemini root-cause analysis, and recovery planner.
        </p>
        <Button variant="primary" size="lg" loading={busy} disabled={busy} onClick={handleSubmit}>
          <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
          {submitLabel}
        </Button>
      </div>
    </div>
  );
}
