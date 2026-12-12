import { CheckCircle2, Clock, Cpu, Database, X, XCircle } from 'lucide-react';
import type { GeminiCallLogEntry, HealthStatus } from '../../types';
import { formatTimestamp } from '../../utils/formatters';
import { Badge } from '../common/UI';

interface GeminiCallLogProps {
  logs: GeminiCallLogEntry[];
  health: HealthStatus | null;
  onClose: () => void;
}

export function GeminiCallLog({ logs, health, onClose }: GeminiCallLogProps) {
  return (
    <section
      aria-label="Gemini Intelligence Telemetry Drawer"
      className="bg-[#0B2228] text-white border-b border-[#1E454E] px-4 sm:px-6 py-4"
    >
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between gap-4 mb-3">
          <div className="flex items-center gap-2.5">
            <Cpu className="w-5 h-5 text-[#14B8A6]" aria-hidden="true" />
            <div>
              <h2 className="text-sm font-semibold">
                Gemini Intelligence — Transparent API Telemetry
              </h2>
              <p className="text-xs text-[#94A3B8]">
                Model: {health?.gemini_model ?? 'Not configured'} | Demo Cache Mode:{' '}
                {health?.demo_cache_enabled ? 'Enabled (DEMO_CACHE=true)' : 'Live First (DEMO_CACHE=false)'}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Gemini telemetry drawer"
            className="p-1.5 rounded-lg text-[#94A3B8] hover:text-white hover:bg-white/10 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {logs.length === 0 ? (
          <p className="text-xs text-[#CBD5E1] bg-white/5 rounded-lg p-3 border border-white/10">
            No Gemini API calls recorded for the current case yet. Extract documents or run an investigation to inspect live call latency, model, schema validation, and token usage.
          </p>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-white/15 bg-[#102E35]">
            <table className="w-full text-left text-xs">
              <thead className="bg-black/20 text-[#94A3B8] border-b border-white/10">
                <tr>
                  <th className="py-2 px-3 font-medium">Call Type</th>
                  <th className="py-2 px-3 font-medium">Model</th>
                  <th className="py-2 px-3 font-medium">Mode</th>
                  <th className="py-2 px-3 font-medium">Status</th>
                  <th className="py-2 px-3 font-medium">Latency</th>
                  <th className="py-2 px-3 font-medium">Tokens (In / Out / Total)</th>
                  <th className="py-2 px-3 font-medium">Docs</th>
                  <th className="py-2 px-3 font-medium">Retries</th>
                  <th className="py-2 px-3 font-medium">Schema</th>
                  <th className="py-2 px-3 font-medium">Started</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/10">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-white/5">
                    <td className="py-2 px-3 font-mono text-[#5EEAD4]">{log.call_type}</td>
                    <td className="py-2 px-3">{log.model}</td>
                    <td className="py-2 px-3">
                      {log.cached ? (
                        <Badge tone="warning">
                          <Database className="w-3 h-3" aria-hidden="true" />
                          Cached Gemini response
                        </Badge>
                      ) : (
                        <Badge tone="teal">Live Gemini API</Badge>
                      )}
                      {log.fallback_reason && (
                        <div className="text-[10px] text-[#FDE68A] mt-0.5">{log.fallback_reason}</div>
                      )}
                    </td>
                    <td className="py-2 px-3">
                      {log.status === 'success' || log.status === 'cached' || log.status === 'cached_fallback' ? (
                        <span className="inline-flex items-center gap-1 text-[#4ADE80]">
                          <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" />
                          {log.status}
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[#FCA5A5]">
                          <XCircle className="w-3.5 h-3.5" aria-hidden="true" />
                          {log.status}
                        </span>
                      )}
                    </td>
                    <td className="py-2 px-3 whitespace-nowrap">
                      <span className="inline-flex items-center gap-1">
                        <Clock className="w-3 h-3 text-[#94A3B8]" aria-hidden="true" />
                        {log.latency_ms !== null ? `${log.latency_ms} ms` : 'Not available'}
                      </span>
                    </td>
                    <td className="py-2 px-3 whitespace-nowrap font-mono text-[11px]">
                      {log.total_tokens !== null
                        ? `${log.input_tokens ?? 'N/A'} / ${log.output_tokens ?? 'N/A'} / ${log.total_tokens}`
                        : 'Not available'}
                    </td>
                    <td className="py-2 px-3">{log.documents_processed}</td>
                    <td className="py-2 px-3">{log.retry_count}</td>
                    <td className="py-2 px-3">{log.schema_valid ? 'Valid' : 'Failed'}</td>
                    <td className="py-2 px-3 text-[#CBD5E1] whitespace-nowrap">
                      {formatTimestamp(log.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
