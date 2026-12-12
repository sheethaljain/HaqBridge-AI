import { FolderOpen, Plus, Trash2 } from 'lucide-react';
import type { CaseSummary } from '../types';
import { formatTimestamp } from '../utils/formatters';
import { Badge, Button, Card, EmptyState } from '../components/common/UI';

interface CaseHistoryPageProps {
  cases: CaseSummary[];
  busy: boolean;
  onOpenCase: (caseId: string) => Promise<void>;
  onDeleteCase: (caseId: string) => Promise<void>;
  onNewCase: () => void;
}

export function CaseHistoryPage({
  cases,
  busy,
  onOpenCase,
  onDeleteCase,
  onNewCase,
}: CaseHistoryPageProps) {
  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#102E35]">Local Investigation History</h1>
          <p className="text-sm text-[#64748B]">
            Cases stored in local SQLite. Deleting a case removes all associated files and analysis records.
          </p>
        </div>
        <Button variant="primary" onClick={onNewCase} disabled={busy}>
          <Plus className="w-4 h-4" aria-hidden="true" />
          New Investigation
        </Button>
      </div>

      {cases.length === 0 ? (
        <EmptyState
          icon={<FolderOpen className="w-10 h-10" />}
          title="No saved cases yet"
          description="Start a new investigation or load the synthetic demonstration case to inspect how HaqBridge debugs rejected applications."
          action={
            <Button variant="primary" onClick={onNewCase}>
              Start Investigation
            </Button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-3">
          {cases.map((c) => (
            <Card key={c.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-sm font-semibold text-[#0F172A]">{c.title}</h2>
                  {c.is_demo && <Badge tone="teal">Demo Case</Badge>}
                  <Badge tone="neutral">{c.status}</Badge>
                  {c.readiness_score !== null && (
                    <Badge tone={c.readiness_score >= 80 ? 'success' : 'warning'}>
                      Readiness: {c.readiness_score}/100
                    </Badge>
                  )}
                </div>
                <p className="text-xs text-[#64748B]">
                  {c.document_count} active document(s) • Updated {formatTimestamp(c.updated_at)}
                </p>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={busy}
                  onClick={() => onOpenCase(c.id)}
                >
                  Open Case
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  disabled={busy}
                  onClick={() => onDeleteCase(c.id)}
                  className="text-[#DC2626] hover:bg-[#FEF2F2]"
                >
                  <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                  Delete
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
