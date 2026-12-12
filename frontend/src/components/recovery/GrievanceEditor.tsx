import { useState } from 'react';
import { Check, Copy, Download, FileEdit, Sparkles } from 'lucide-react';
import type { GrievanceLetterResponse } from '../../types';
import { Button, Card, ErrorState } from '../common/UI';

interface GrievanceEditorProps {
  letter: GrievanceLetterResponse | null;
  loading: boolean;
  error: string | null;
  onGenerate: () => Promise<void>;
}

export function GrievanceEditor({
  letter,
  loading,
  error,
  onGenerate,
}: GrievanceEditorProps) {
  const [subject, setSubject] = useState(letter?.subject ?? '');
  const [body, setBody] = useState(letter?.body ?? '');
  const [copied, setCopied] = useState(false);

  // Sync when new draft arrives
  const activeSubject = subject || letter?.subject || '';
  const activeBody = body || letter?.body || '';

  const handleGenerate = async () => {
    setSubject('');
    setBody('');
    await onGenerate();
  };

  const handleCopy = async () => {
    const full = `To: ${letter?.recipient_designation || 'Review Officer'}\nSubject: ${activeSubject}\n\n${activeBody}`;
    await navigator.clipboard.writeText(full);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadTxt = () => {
    const full = `To: ${letter?.recipient_designation || 'Review Officer'}\nSubject: ${activeSubject}\n\n${activeBody}`;
    const blob = new Blob([full], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'HaqBridge_Correction_Request_Draft.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <Card className="p-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-[#102E35] flex items-center gap-2">
            <FileEdit className="w-4 h-4 text-[#0F766E]" aria-hidden="true" />
            Editable Correction Request / Grievance Letter
          </h3>
          <p className="text-xs text-[#64748B]">
            Draft a polite review request using confirmed case details. Review and edit before copying or downloading. HaqBridge never submits letters automatically.
          </p>
        </div>
        <Button variant="secondary" size="sm" loading={loading} onClick={handleGenerate}>
          <Sparkles className="w-3.5 h-3.5 text-[#14B8A6]" aria-hidden="true" />
          {letter ? 'Regenerate Draft' : 'Draft Correction Letter'}
        </Button>
      </div>

      {error && <ErrorState message={error} retryable onRetry={handleGenerate} />}

      {letter && (
        <div className="space-y-3 pt-2 border-t border-[#E2E8F0]">
          <div className="text-xs text-[#475569]">
            <strong>Recipient Designation:</strong> {letter.recipient_designation}
          </div>
          <div>
            <label htmlFor="grievance-subject" className="block text-xs font-semibold text-[#102E35] mb-1">
              Subject
            </label>
            <input
              id="grievance-subject"
              type="text"
              value={activeSubject}
              onChange={(e) => setSubject(e.target.value)}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm text-[#0F172A]"
            />
          </div>
          <div>
            <label htmlFor="grievance-body" className="block text-xs font-semibold text-[#102E35] mb-1">
              Letter Body (Editable)
            </label>
            <textarea
              id="grievance-body"
              rows={10}
              value={activeBody}
              onChange={(e) => setBody(e.target.value)}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm text-[#0F172A] font-sans leading-relaxed"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs text-[#64748B]">{letter.notice}</span>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={handleCopy}>
                {copied ? <Check className="w-3.5 h-3.5 text-[#16A34A]" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? 'Copied' : 'Copy Text'}
              </Button>
              <Button variant="outline" size="sm" onClick={handleDownloadTxt}>
                <Download className="w-3.5 h-3.5" />
                Download .txt
              </Button>
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}
