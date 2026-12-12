import { ExternalLink, FileText, X } from 'lucide-react';
import { api } from '../../services/api';
import type { DocumentRecord } from '../../types';

interface DocumentPreviewProps {
  document: DocumentRecord | null;
  onClose: () => void;
}

export function DocumentPreview({ document, onClose }: DocumentPreviewProps) {
  if (!document) return null;
  const url = api.getPreviewUrl(document.preview_url);
  const isPdf = document.mime_type === 'application/pdf';

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`Preview of ${document.original_filename}`}
      className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4"
    >
      <div className="bg-white rounded-xl border border-[#E2E8F0] shadow-xl max-w-4xl w-full h-[85vh] flex flex-col overflow-hidden">
        <div className="px-4 py-3 border-b border-[#E2E8F0] flex items-center justify-between gap-4 bg-[#F8FAFC]">
          <div className="flex items-center gap-2 min-w-0">
            <FileText className="w-4 h-4 text-[#0F766E] shrink-0" aria-hidden="true" />
            <h3 className="text-sm font-semibold text-[#0F172A] truncate">
              {document.original_filename}
            </h3>
            <span className="text-xs text-[#64748B]">({document.mime_type})</span>
          </div>
          <div className="flex items-center gap-2">
            <a
              href={url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-xs font-medium text-[#0F766E] hover:underline px-2 py-1"
            >
              Open tab <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
            </a>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close document preview"
              className="p-1.5 rounded-lg text-[#475569] hover:bg-[#E2E8F0] cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
        <div className="flex-1 bg-[#F1F5F9] overflow-auto flex items-center justify-center p-2">
          {isPdf ? (
            <iframe
              src={url}
              title={document.original_filename}
              className="w-full h-full rounded border border-[#E2E8F0] bg-white"
            />
          ) : (
            <img
              src={url}
              alt={document.original_filename}
              className="max-h-full max-w-full object-contain rounded shadow"
            />
          )}
        </div>
      </div>
    </div>
  );
}
