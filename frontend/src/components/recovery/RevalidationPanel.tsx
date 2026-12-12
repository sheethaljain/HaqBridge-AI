import { useRef, useState } from 'react';
import { Download, RefreshCw, UploadCloud } from 'lucide-react';
import { api } from '../../services/api';
import type { CaseDetail, DocumentRecord } from '../../types';
import { DOCUMENT_TYPE_LABELS } from '../../utils/formatters';
import { Badge, Button, Card } from '../common/UI';
import { ExtractionReview, type ExtractionDraft } from '../documents/ExtractionReview';
import { BeforeAfterDiff } from './BeforeAfterDiff';

interface RevalidationPanelProps {
  caseDetail: CaseDetail;
  stagedDoc: DocumentRecord | null;
  busy: boolean;
  onUploadReplacement: (targetDocId: string, file: File) => Promise<void>;
  onConfirmRevalidate: (replacementDocId: string, drafts: ExtractionDraft[]) => Promise<void>;
  onPreviewDocument: (doc: DocumentRecord) => void;
}

export function RevalidationPanel({
  caseDetail,
  stagedDoc,
  busy,
  onUploadReplacement,
  onConfirmRevalidate,
  onPreviewDocument,
}: RevalidationPanelProps) {
  const defaultTarget =
    caseDetail.documents.find((d) => d.document_type === 'income_certificate')?.id ||
    caseDetail.documents[0]?.id ||
    '';

  const [selectedDocId, setSelectedDocId] = useState<string>(defaultTarget);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const handleFileChange = async (file: File | undefined) => {
    if (!file || !selectedDocId) return;
    await onUploadReplacement(selectedDocId, file);
  };

  return (
    <div className="space-y-5">
      <Card className="p-5 space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-[#E2E8F0] pb-3">
          <div>
            <h3 className="text-base font-semibold text-[#102E35] flex items-center gap-2">
              <RefreshCw className="w-4 h-4 text-[#0F766E]" aria-hidden="true" />
              Replace &amp; Revalidate Document
            </h3>
            <p className="text-xs text-[#64748B] mt-0.5">
              Upload a corrected certificate or replacement document. Gemini extracts the new document, and the deterministic validator compares before-and-after findings.
            </p>
          </div>
          {caseDetail.is_demo && (
            <a
              href={api.getCorrectedDemoDownloadUrl()}
              download="doc4_corrected_income_certificate.pdf"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#0F766E] bg-[#F0FDFA] px-3 py-1.5 text-xs font-semibold text-[#0F766E] hover:bg-[#CCFBF1]"
            >
              <Download className="w-3.5 h-3.5" aria-hidden="true" />
              Download Sample Corrected Certificate (Doc 4)
            </a>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-end">
          <div>
            <label htmlFor="replace-doc-select" className="block text-xs font-semibold text-[#102E35] mb-1.5">
              Select Active Document Slot to Replace
            </label>
            <select
              id="replace-doc-select"
              value={selectedDocId}
              disabled={busy}
              onChange={(e) => setSelectedDocId(e.target.value)}
              className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm bg-white"
            >
              {caseDetail.documents.map((doc) => (
                <option key={doc.id} value={doc.id}>
                  {doc.original_filename} ({DOCUMENT_TYPE_LABELS[doc.document_type]} — v{doc.version})
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-3">
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                void handleFileChange(f);
                e.target.value = '';
              }}
            />
            <Button
              variant="primary"
              disabled={busy || !selectedDocId}
              loading={busy && !stagedDoc}
              onClick={() => fileRef.current?.click()}
            >
              <UploadCloud className="w-4 h-4" aria-hidden="true" />
              Upload Replacement Document &amp; Extract
            </Button>
          </div>
        </div>
      </Card>

      {stagedDoc && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <Badge tone="teal">Staged Replacement Ready for Review (v{stagedDoc.version})</Badge>
            <span className="text-xs text-[#64748B]">
              Previous active version remains preserved until you confirm revalidation below.
            </span>
          </div>
          <ExtractionReview
            documents={[stagedDoc]}
            busy={busy}
            submitLabel="Confirm Replacement & Revalidate"
            onPreviewDocument={onPreviewDocument}
            onConfirmAndContinue={(drafts) => onConfirmRevalidate(stagedDoc.id, drafts)}
          />
        </div>
      )}

      {caseDetail.current_analysis?.revalidation_diff && (
        <BeforeAfterDiff diff={caseDetail.current_analysis.revalidation_diff} />
      )}
    </div>
  );
}
