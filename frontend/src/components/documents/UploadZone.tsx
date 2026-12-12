import { useRef, useState, type DragEvent } from 'react';
import {
  Eye,
  FileCheck2,
  FileText,
  FlaskConical,
  Info,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import type { CaseDetail, DocumentRecord, SchemeConfig } from '../../types';
import { DOCUMENT_TYPE_LABELS, formatBytes } from '../../utils/formatters';
import { Badge, Button, Card, ErrorState } from '../common/UI';

interface UploadZoneProps {
  schemes: SchemeConfig[];
  selectedSchemeId: string;
  onSelectScheme: (id: string) => void;
  caseDetail: CaseDetail | null;
  busy: boolean;
  onUploadFiles: (files: File[]) => Promise<void>;
  onRemoveDocument: (docId: string) => Promise<void>;
  onLoadDemoCase: () => Promise<void>;
  onExtract: () => Promise<void>;
  onPreviewDocument: (doc: DocumentRecord) => void;
}

const ACCEPTED_EXTENSIONS = ['.pdf', '.png', '.jpg', '.jpeg'];

export function UploadZone({
  schemes,
  selectedSchemeId,
  onSelectScheme,
  caseDetail,
  busy,
  onUploadFiles,
  onRemoveDocument,
  onLoadDemoCase,
  onExtract,
  onPreviewDocument,
}: UploadZoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const selectedScheme = schemes.find((s) => s.scheme_id === selectedSchemeId) ?? schemes[0];
  const docs = caseDetail?.documents ?? [];

  const handleFiles = async (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    setLocalError(null);

    const files = Array.from(fileList);
    if (docs.length + files.length > 5) {
      setLocalError('You can include up to 5 active documents per case.');
      return;
    }

    for (const f of files) {
      const lower = f.name.toLowerCase();
      if (!ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext))) {
        setLocalError(
          `Unsupported file "${f.name}". Please upload PDF, PNG, JPG, or JPEG documents only.`,
        );
        return;
      }
      if (f.size === 0) {
        setLocalError(`File "${f.name}" is empty.`);
        return;
      }
      if (f.size > 10 * 1024 * 1024) {
        setLocalError(`File "${f.name}" exceeds the 10 MB limit.`);
        return;
      }
    }

    await onUploadFiles(files);
  };

  const onDrop = async (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    if (!busy) {
      await handleFiles(e.dataTransfer.files);
    }
  };

  return (
    <div className="space-y-5">
      {/* Scheme Configuration & Demo Loader */}
      <Card className="p-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1.5 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <label htmlFor="scheme-select" className="text-sm font-semibold text-[#102E35]">
                Target Benefit Scheme Configuration
              </label>
              <Badge tone="warning">
                <FlaskConical className="w-3 h-3" aria-hidden="true" />
                Fictional demonstration scheme — not an official government scholarship
              </Badge>
            </div>
            <select
              id="scheme-select"
              value={selectedSchemeId}
              disabled={busy || docs.length > 0}
              onChange={(e) => onSelectScheme(e.target.value)}
              className="w-full max-w-xl rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm text-[#0F172A] focus:outline-2 focus:outline-[#0F766E] disabled:bg-[#F8FAFC]"
            >
              {schemes.map((s) => (
                <option key={s.scheme_id} value={s.scheme_id}>
                  {s.scheme_name} (Demo Rules v{s.version})
                </option>
              ))}
            </select>
            {selectedScheme && (
              <p className="text-xs text-[#64748B]">
                Required: {selectedScheme.required_document_types.map((t) => t.replace(/_/g, ' ')).join(', ')}.{' '}
                {selectedScheme.description}
              </p>
            )}
          </div>

          <div className="shrink-0 flex flex-col sm:flex-row gap-2">
            <Button
              variant="secondary"
              onClick={onLoadDemoCase}
              loading={busy}
              disabled={busy}
            >
              <Sparkles className="w-4 h-4 text-[#14B8A6]" aria-hidden="true" />
              Load Demo Case
            </Button>
          </div>
        </div>
      </Card>

      {/* Synthetic-Data Privacy Notice */}
      <div className="rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-3.5 flex items-start gap-2.5 text-xs text-[#1E3A8A]">
        <Info className="w-4 h-4 text-[#2563EB] shrink-0 mt-0.5" aria-hidden="true" />
        <div>
          <span className="font-semibold">Prototype Privacy Notice: </span>
          This prototype is intended for synthetic demonstration documents. Avoid uploading real
          Aadhaar cards or sensitive personal records.
        </div>
      </div>

      {localError && (
        <ErrorState
          title="File validation error"
          message={localError}
          errorCode="UPLOAD_VALIDATION"
        />
      )}

      {/* Drag & Drop Upload Zone */}
      <Card className="p-5">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
            dragging
              ? 'border-[#0F766E] bg-[#F0FDFA]'
              : 'border-[#CBD5E1] bg-[#F8FAFC] hover:border-[#0F766E]/60'
          }`}
        >
          <UploadCloud className="w-10 h-10 text-[#0F766E] mx-auto mb-3" aria-hidden="true" />
          <h3 className="text-base font-semibold text-[#0F172A]">
            Upload Application Forms, Certificates &amp; Rejection Notices
          </h3>
          <p className="text-sm text-[#64748B] mt-1">
            Drag and drop 3 to 5 documents here, or browse files (PDF, PNG, JPG, JPEG up to 10 MB each).
          </p>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
            className="hidden"
            onChange={(e) => {
              void handleFiles(e.target.files);
              e.target.value = '';
            }}
          />
          <div className="mt-4 flex flex-wrap justify-center gap-3">
            <Button
              variant="outline"
              disabled={busy || docs.length >= 5}
              onClick={() => inputRef.current?.click()}
            >
              Select Files from Device
            </Button>
          </div>
        </div>

        {/* Uploaded Documents List */}
        {docs.length > 0 && (
          <div className="mt-6">
            <div className="flex items-center justify-between mb-3">
              <h4 className="text-sm font-semibold text-[#102E35]">
                Uploaded Case Documents ({docs.length}/5)
              </h4>
              {caseDetail?.is_demo && (
                <Badge tone="teal">Synthetic Demo Documents Loaded (3 initial files)</Badge>
              )}
            </div>

            <div className="divide-y divide-[#E2E8F0] rounded-xl border border-[#E2E8F0] bg-white">
              {docs.map((doc) => (
                <div
                  key={doc.id}
                  className="p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-9 h-9 rounded-lg bg-[#F0FDFA] border border-[#99F6E4] flex items-center justify-center shrink-0">
                      <FileText className="w-4 h-4 text-[#0F766E]" aria-hidden="true" />
                    </div>
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-[#0F172A] truncate">
                        {doc.original_filename}
                      </p>
                      <div className="flex flex-wrap items-center gap-2 text-xs text-[#64748B] mt-0.5">
                        <span>{doc.mime_type}</span>
                        <span>•</span>
                        <span>{formatBytes(doc.file_size)}</span>
                        {doc.document_type !== 'unknown' && (
                          <>
                            <span>•</span>
                            <Badge tone="teal">{DOCUMENT_TYPE_LABELS[doc.document_type]}</Badge>
                          </>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => onPreviewDocument(doc)}
                      disabled={busy}
                    >
                      <Eye className="w-3.5 h-3.5" aria-hidden="true" />
                      Preview
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      disabled={busy}
                      onClick={() => onRemoveDocument(doc.id)}
                      aria-label={`Remove ${doc.original_filename}`}
                      className="text-[#DC2626] hover:bg-[#FEF2F2]"
                    >
                      <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                      Remove
                    </Button>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-5 flex flex-col sm:flex-row items-center justify-between gap-3 pt-4 border-t border-[#E2E8F0]">
              <p className="text-xs text-[#64748B]">
                Gemini reads the uploaded PDFs and images directly without a separate OCR pipeline.
              </p>
              <Button
                variant="primary"
                size="lg"
                onClick={onExtract}
                loading={busy}
                disabled={busy || docs.length === 0}
              >
                <FileCheck2 className="w-4 h-4" aria-hidden="true" />
                Extract Information
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
