import { FileText, Quote, Scale, Sparkles, X } from 'lucide-react';
import { Badge } from '../common/UI';

export interface GraphSelectionDetails {
  kind: 'node' | 'edge';
  title: string;
  subtitle?: string;
  category?: string;
  description?: string;
  ruleReference?: string | null;
  conflictingValues?: Array<{
    document_name: string;
    field_name: string;
    raw_value: string | null;
    source_snippet: string | null;
    page_number: number | null;
  }>;
  evidenceSnippets?: Array<{
    label: string;
    value: string | null;
    snippet: string | null;
    page_number: number | null;
  }>;
  geminiExplanation?: string | null;
}

export function EvidencePanel({
  selection,
  onClose,
}: {
  selection: GraphSelectionDetails | null;
  onClose: () => void;
}) {
  if (!selection) {
    return (
      <aside className="rounded-xl border border-[#E2E8F0] bg-white p-4 h-full flex flex-col justify-center text-center">
        <FileText className="w-8 h-8 text-[#94A3B8] mx-auto mb-2" aria-hidden="true" />
        <h4 className="text-sm font-semibold text-[#102E35]">Evidence Inspector</h4>
        <p className="text-xs text-[#64748B] mt-1">
          Click any document, extracted field, contradiction finding, scheme requirement, or connecting edge in the graph to inspect exact values, source snippets, and Gemini explanations.
        </p>
      </aside>
    );
  }

  return (
    <aside
      aria-label="Evidence details side panel"
      className="rounded-xl border border-[#E2E8F0] bg-white p-4 h-full overflow-y-auto space-y-4"
    >
      <div className="flex items-start justify-between gap-2 border-b border-[#E2E8F0] pb-3">
        <div>
          {selection.category && <Badge tone="teal">{selection.category}</Badge>}
          <h4 className="text-sm font-bold text-[#102E35] mt-1.5">{selection.title}</h4>
          {selection.subtitle && (
            <p className="text-xs text-[#64748B] mt-0.5">{selection.subtitle}</p>
          )}
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close evidence panel"
          className="p-1 rounded-lg text-[#64748B] hover:bg-[#F1F5F9] cursor-pointer"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {selection.description && (
        <p className="text-xs text-[#334155] leading-relaxed">{selection.description}</p>
      )}

      {selection.ruleReference && (
        <div className="rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] p-2.5 text-xs">
          <div className="flex items-center gap-1.5 font-semibold text-[#102E35]">
            <Scale className="w-3.5 h-3.5 text-[#0F766E]" aria-hidden="true" />
            Configured Validation Rule
          </div>
          <p className="text-[#475569] mt-0.5">{selection.ruleReference}</p>
        </div>
      )}

      {selection.conflictingValues && selection.conflictingValues.length > 0 && (
        <div className="space-y-2">
          <div className="text-xs font-semibold text-[#102E35]">Document Values</div>
          {selection.conflictingValues.map((cv, idx) => (
            <div
              key={idx}
              className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-2.5 text-xs space-y-1"
            >
              <div className="font-semibold text-[#0F172A]">{cv.document_name}</div>
              <div className="text-[#0F766E] font-bold">
                {cv.field_name}: {cv.raw_value ?? 'Missing'}
              </div>
              {cv.source_snippet && (
                <div className="flex items-start gap-1 text-[11px] text-[#475569]">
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

      {selection.evidenceSnippets && selection.evidenceSnippets.length > 0 && (
        <div className="space-y-2">
          <div className="text-xs font-semibold text-[#102E35]">Extracted Evidence</div>
          {selection.evidenceSnippets.map((ev, idx) => (
            <div
              key={idx}
              className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-2.5 text-xs space-y-1"
            >
              <div className="font-semibold text-[#0F172A]">{ev.label}</div>
              {ev.value && <div className="text-[#0F172A] font-medium">{ev.value}</div>}
              {ev.snippet && (
                <div className="flex items-start gap-1 text-[11px] text-[#475569]">
                  <Quote className="w-3 h-3 text-[#0F766E] shrink-0 mt-0.5" aria-hidden="true" />
                  <span className="italic">
                    "{ev.snippet}" {ev.page_number ? `(p.${ev.page_number})` : ''}
                  </span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {selection.geminiExplanation && (
        <div className="rounded-lg border border-[#99F6E4] bg-[#F0FDFA] p-3 text-xs space-y-1">
          <div className="flex items-center gap-1.5 font-semibold text-[#0F766E]">
            <Sparkles className="w-3.5 h-3.5" aria-hidden="true" />
            Gemini Root-Cause Explanation
          </div>
          <p className="text-[#102E35] leading-relaxed">{selection.geminiExplanation}</p>
        </div>
      )}
    </aside>
  );
}
