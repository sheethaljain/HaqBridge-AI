import { useMemo, useState } from 'react';
import {
  Background,
  Controls,
  Handle,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from '@xyflow/react';
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  FileQuestion,
  FileText,
  FileWarning,
  Scale,
  Tag,
} from 'lucide-react';
import type { DocumentRecord, InvestigationResult, SchemeConfig } from '../../types';
import { DOCUMENT_TYPE_LABELS, FIELD_LABELS } from '../../utils/formatters';
import { EvidencePanel, type GraphSelectionDetails } from './EvidencePanel';

interface CustomNodeData extends Record<string, unknown> {
  label: string;
  subtitle?: string;
  variant:
    | 'application'
    | 'supporting'
    | 'rejection'
    | 'field'
    | 'contradiction'
    | 'warning'
    | 'resolved'
    | 'missing'
    | 'requirement';
  selection: GraphSelectionDetails;
}

const VARIANT_STYLES: Record<
  CustomNodeData['variant'],
  { border: string; bg: string; badge: string; iconColor: string }
> = {
  application: {
    border: 'border-[#0F766E]',
    bg: 'bg-[#F0FDFA]',
    badge: 'Application',
    iconColor: 'text-[#0F766E]',
  },
  supporting: {
    border: 'border-[#0284C7]',
    bg: 'bg-[#F0F9FF]',
    badge: 'Supporting Doc',
    iconColor: 'text-[#0284C7]',
  },
  rejection: {
    border: 'border-[#D97706]',
    bg: 'bg-[#FFFBEB]',
    badge: 'Rejection Notice',
    iconColor: 'text-[#D97706]',
  },
  field: {
    border: 'border-[#CBD5E1]',
    bg: 'bg-white',
    badge: 'Extracted Field',
    iconColor: 'text-[#475569]',
  },
  contradiction: {
    border: 'border-[#DC2626]',
    bg: 'bg-[#FEF2F2]',
    badge: 'Contradiction',
    iconColor: 'text-[#DC2626]',
  },
  warning: {
    border: 'border-[#D97706]',
    bg: 'bg-[#FFFBEB]',
    badge: 'Warning / Review',
    iconColor: 'text-[#D97706]',
  },
  resolved: {
    border: 'border-[#16A34A]',
    bg: 'bg-[#F0FDF4]',
    badge: 'Resolved',
    iconColor: 'text-[#16A34A]',
  },
  missing: {
    border: 'border-dashed border-[#DC2626]',
    bg: 'bg-[#FEF2F2]/60',
    badge: 'Missing Required',
    iconColor: 'text-[#DC2626]',
  },
  requirement: {
    border: 'border-[#6366F1]',
    bg: 'bg-[#EEF2FF]',
    badge: 'Scheme Rule',
    iconColor: 'text-[#4F46E5]',
  },
};

function EvidenceNode({ data, selected }: NodeProps<Node<CustomNodeData>>) {
  const style = VARIANT_STYLES[data.variant];

  const renderIcon = () => {
    switch (data.variant) {
      case 'contradiction':
        return <AlertOctagon className={`w-4 h-4 shrink-0 ${style.iconColor}`} />;
      case 'warning':
        return <AlertTriangle className={`w-4 h-4 shrink-0 ${style.iconColor}`} />;
      case 'resolved':
        return <CheckCircle2 className={`w-4 h-4 shrink-0 ${style.iconColor}`} />;
      case 'missing':
        return <FileQuestion className={`w-4 h-4 shrink-0 ${style.iconColor}`} />;
      case 'rejection':
        return <FileWarning className={`w-4 h-4 shrink-0 ${style.iconColor}`} />;
      case 'requirement':
        return <Scale className={`w-4 h-4 shrink-0 ${style.iconColor}`} />;
      case 'field':
        return <Tag className={`w-4 h-4 shrink-0 ${style.iconColor}`} />;
      default:
        return <FileText className={`w-4 h-4 shrink-0 ${style.iconColor}`} />;
    }
  };

  return (
    <div
      className={`w-[240px] rounded-xl border-2 px-3 py-2.5 shadow-xs transition-shadow ${
        style.border
      } ${style.bg} ${selected ? 'ring-2 ring-[#0F766E] shadow-md' : ''}`}
    >
      <Handle type="target" position={Position.Left} className="!bg-[#64748B] !w-2 !h-2" />
      <div className="flex items-center justify-between gap-2 mb-1">
        <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-[#475569]">
          {renderIcon()}
          {style.badge}
        </span>
      </div>
      <div className="text-xs font-semibold text-[#0F172A] leading-snug line-clamp-2">
        {data.label}
      </div>
      {data.subtitle && (
        <div className="text-[11px] text-[#475569] mt-0.5 truncate">{data.subtitle}</div>
      )}
      <Handle type="source" position={Position.Right} className="!bg-[#64748B] !w-2 !h-2" />
    </div>
  );
}

const NODE_TYPES = { evidenceNode: EvidenceNode };

export function EvidenceGraph({
  documents,
  analysis,
  scheme,
}: {
  documents: DocumentRecord[];
  analysis: InvestigationResult;
  scheme?: SchemeConfig;
}) {
  const [selection, setSelection] = useState<GraphSelectionDetails | null>(null);

  const { nodes, edges } = useMemo(() => {
    const builtNodes: Array<Node<CustomNodeData>> = [];
    const builtEdges: Edge[] = [];
    const docMap = new Map(documents.map((d) => [d.id, d]));

    const rcByFindingId = new Map<string, string>();
    if (analysis.root_cause_analysis) {
      for (const rc of analysis.root_cause_analysis.root_causes) {
        for (const fid of rc.finding_ids) {
          rcByFindingId.set(fid, `${rc.title}: ${rc.explanation}`);
        }
      }
    }

    // Column 1: Active Documents + Missing Placeholders
    let docY = 30;
    const docRowSpacing = 125;

    documents.forEach((doc) => {
      const variant: CustomNodeData['variant'] =
        doc.document_type === 'scholarship_application'
          ? 'application'
          : doc.document_type === 'rejection_notice'
            ? 'rejection'
            : 'supporting';

      const ext = doc.confirmed_extraction;
      const snippets = ext
        ? (['applicant_name', 'date_of_birth', 'annual_income', 'issue_date', 'expiry_date'] as const)
            .filter((k) => ext.fields[k]?.value !== null)
            .map((k) => ({
              label: FIELD_LABELS[k] || k,
              value: String(ext.fields[k].value),
              snippet: ext.fields[k].source_snippet,
              page_number: ext.fields[k].page_number,
            }))
        : [];

      builtNodes.push({
        id: `doc:${doc.id}`,
        type: 'evidenceNode',
        position: { x: 20, y: docY },
        data: {
          label: doc.original_filename,
          subtitle: `${DOCUMENT_TYPE_LABELS[doc.document_type]} (v${doc.version})`,
          variant,
          selection: {
            kind: 'node',
            title: doc.original_filename,
            subtitle: `${DOCUMENT_TYPE_LABELS[doc.document_type]} • Version ${doc.version}`,
            category: 'Document',
            description: ext?.rejection_reason
              ? `Rejection notice text: "${ext.rejection_reason}"`
              : ext?.relevant_text || undefined,
            evidenceSnippets: snippets,
          },
        },
      });
      docY += docRowSpacing;
    });

    // Missing required doc placeholders from findings
    const missingFindings = analysis.findings.filter(
      (f) => f.rule_id === 'RULE_REQUIRED_DOCUMENTS' && f.status !== 'resolved',
    );
    missingFindings.forEach((mf) => {
      const missingType = String(mf.metadata?.missing_document_type || 'required_document');
      const nodeId = `missing:${missingType}`;
      builtNodes.push({
        id: nodeId,
        type: 'evidenceNode',
        position: { x: 20, y: docY },
        data: {
          label: `Missing: ${missingType.replace(/_/g, ' ')}`,
          subtitle: 'Required by sample scheme',
          variant: 'missing',
          selection: {
            kind: 'node',
            title: mf.title,
            category: 'Missing Document',
            description: mf.description,
            ruleReference: mf.rule_reference,
          },
        },
      });
      docY += docRowSpacing;
    });

    // Column 2: Key Extracted Fields (either involved in findings or primary summary fields when clean)
    const fieldNodeKeys = new Set<string>();
    const fieldPairs: Array<{ docId: string; fieldName: string }> = [];

    for (const f of analysis.findings) {
      for (const docId of f.involved_document_ids) {
        if (!docMap.has(docId)) continue;
        for (const fname of f.involved_fields) {
          const key = `${docId}:${fname}`;
          if (!fieldNodeKeys.has(key)) {
            fieldNodeKeys.add(key);
            fieldPairs.push({ docId, fieldName: fname });
          }
        }
      }
    }

    // Fallback when no findings exist: show key consistent fields so graph is never empty!
    if (fieldPairs.length === 0) {
      for (const doc of documents) {
        if (!doc.confirmed_extraction) continue;
        for (const fname of ['applicant_name', 'annual_income', 'expiry_date'] as const) {
          const val = doc.confirmed_extraction.fields[fname]?.value;
          if (val !== null && val !== undefined) {
            const key = `${doc.id}:${fname}`;
            if (!fieldNodeKeys.has(key)) {
              fieldNodeKeys.add(key);
              fieldPairs.push({ docId: doc.id, fieldName: fname });
            }
          }
        }
      }
    }

    let fieldY = 20;
    const fieldSpacing = 105;
    fieldPairs.forEach(({ docId, fieldName }) => {
      const doc = docMap.get(docId);
      if (!doc || !doc.confirmed_extraction) return;
      const fobj =
        doc.confirmed_extraction.fields[
          fieldName as keyof typeof doc.confirmed_extraction.fields
        ];
      const rawVal = fobj && fobj.value !== null ? String(fobj.value) : 'Not extracted';
      const fNodeId = `field:${docId}:${fieldName}`;

      builtNodes.push({
        id: fNodeId,
        type: 'evidenceNode',
        position: { x: 330, y: fieldY },
        data: {
          label: `${FIELD_LABELS[fieldName] || fieldName}: ${rawVal}`,
          subtitle: doc.original_filename,
          variant: 'field',
          selection: {
            kind: 'node',
            title: `${FIELD_LABELS[fieldName] || fieldName} = ${rawVal}`,
            subtitle: `From ${doc.original_filename}`,
            category: 'Extracted Field',
            evidenceSnippets: fobj
              ? [
                  {
                    label: doc.original_filename,
                    value: rawVal,
                    snippet: fobj.source_snippet,
                    page_number: fobj.page_number,
                  },
                ]
              : [],
          },
        },
      });

      builtEdges.push({
        id: `e:doc-field:${docId}:${fieldName}`,
        source: `doc:${docId}`,
        target: fNodeId,
        label: 'contains',
        style: { stroke: '#64748B', strokeWidth: 1.5 },
        markerEnd: { type: MarkerType.ArrowClosed, color: '#64748B' },
        data: {
          selection: {
            kind: 'edge',
            title: `${doc.original_filename} contains ${FIELD_LABELS[fieldName] || fieldName}`,
            category: 'Document Field Link',
            description: `Extracted value: ${rawVal}`,
          } satisfies GraphSelectionDetails,
        },
      });

      fieldY += fieldSpacing;
    });

    // Column 3: Findings (Contradictions, Warnings, Resolved) + Column 4: Scheme Requirements
    let findingY = 30;
    const findingSpacing = 130;
    const usedRuleIds = new Set<string>();

    if (analysis.findings.length === 0) {
      builtNodes.push({
        id: 'finding:all-consistent',
        type: 'evidenceNode',
        position: { x: 640, y: 80 },
        data: {
          label: 'All Configured Checks Consistent',
          subtitle: 'No discrepancies detected across uploaded records',
          variant: 'resolved',
          selection: {
            kind: 'node',
            title: 'No Discrepancies Detected',
            category: 'Consistent Verification',
            description:
              'All active documents passed the configured deterministic checks without contradictions.',
          },
        },
      });
      fieldPairs.forEach(({ docId, fieldName }) => {
        builtEdges.push({
          id: `e:consistent:${docId}:${fieldName}`,
          source: `field:${docId}:${fieldName}`,
          target: 'finding:all-consistent',
          style: { stroke: '#16A34A', strokeWidth: 1.5 },
          markerEnd: { type: MarkerType.ArrowClosed, color: '#16A34A' },
        });
      });
    } else {
      analysis.findings.forEach((f) => {
        usedRuleIds.add(f.rule_id);
        const variant: CustomNodeData['variant'] =
          f.status === 'resolved'
            ? 'resolved'
            : f.severity === 'critical'
              ? 'contradiction'
              : 'warning';
        const fNodeId = `finding:${f.id}`;
        const geminiExpl = rcByFindingId.get(f.id) || null;

        builtNodes.push({
          id: fNodeId,
          type: 'evidenceNode',
          position: { x: 640, y: findingY },
          data: {
            label: f.title,
            subtitle: `${f.rule_id} • ${f.status}`,
            variant,
            selection: {
              kind: 'node',
              title: f.title,
              subtitle: `Rule: ${f.rule_id} | Status: ${f.status}`,
              category: f.status === 'resolved' ? 'Resolved Finding' : 'Validation Finding',
              description: f.description,
              ruleReference: f.rule_reference,
              conflictingValues: f.conflicting_values,
              geminiExplanation: geminiExpl,
            },
          },
        });

        // Connect field nodes to finding node
        let linkedAnyField = false;
        for (const docId of f.involved_document_ids) {
          if (!docMap.has(docId)) continue;
          for (const fname of f.involved_fields) {
            const sourceId = `field:${docId}:${fname}`;
            if (fieldNodeKeys.has(`${docId}:${fname}`)) {
              linkedAnyField = true;
              const edgeColor =
                f.status === 'resolved'
                  ? '#16A34A'
                  : f.severity === 'critical'
                    ? '#DC2626'
                    : '#D97706';
              builtEdges.push({
                id: `e:field-finding:${docId}:${fname}:${f.id}`,
                source: sourceId,
                target: fNodeId,
                animated: f.status !== 'resolved' && f.severity === 'critical',
                label:
                  f.status === 'resolved'
                    ? 'resolved'
                    : f.involved_document_ids.length > 1
                      ? 'conflicts'
                      : 'supports',
                style: { stroke: edgeColor, strokeWidth: 2 },
                markerEnd: { type: MarkerType.ArrowClosed, color: edgeColor },
                data: {
                  selection: {
                    kind: 'edge',
                    title: `${FIELD_LABELS[fname] || fname} → ${f.title}`,
                    category: f.status === 'resolved' ? 'Resolved Link' : 'Contradiction Evidence',
                    description: f.description,
                    conflictingValues: f.conflicting_values,
                    geminiExplanation: geminiExpl,
                  } satisfies GraphSelectionDetails,
                },
              });
            }
          }
        }

        // Connect missing doc placeholder if missing required doc finding
        if (!linkedAnyField && f.rule_id === 'RULE_REQUIRED_DOCUMENTS') {
          const missingType = String(f.metadata?.missing_document_type || 'required_document');
          builtEdges.push({
            id: `e:missing-finding:${missingType}`,
            source: `missing:${missingType}`,
            target: fNodeId,
            label: 'violates',
            style: { stroke: '#DC2626', strokeWidth: 2, strokeDasharray: '5 5' },
            markerEnd: { type: MarkerType.ArrowClosed, color: '#DC2626' },
          });
        }

        // Connect rejection notice to non-resolved findings as potential relation
        for (const doc of documents) {
          if (doc.document_type === 'rejection_notice' && f.status !== 'resolved') {
            builtEdges.push({
              id: `e:rej-finding:${doc.id}:${f.id}`,
              source: `doc:${doc.id}`,
              target: fNodeId,
              label: 'may explain',
              style: { stroke: '#D97706', strokeWidth: 1.5, strokeDasharray: '4 4' },
              markerEnd: { type: MarkerType.ArrowClosed, color: '#D97706' },
              data: {
                selection: {
                  kind: 'edge',
                  title: `${doc.original_filename} may relate to ${f.title}`,
                  category: 'Rejection Notice Correlation',
                  description:
                    'Gemini analyzes whether the vague rejection notice corresponds to this documentary discrepancy.',
                  geminiExplanation: geminiExpl,
                } satisfies GraphSelectionDetails,
              },
            });
          }
        }

        // Connect finding to Scheme Requirement node
        const reqNodeId = `req:${f.rule_id}`;
        builtEdges.push({
          id: `e:finding-req:${f.id}`,
          source: fNodeId,
          target: reqNodeId,
          label: 'checks rule',
          style: { stroke: '#6366F1', strokeWidth: 1.5 },
          markerEnd: { type: MarkerType.ArrowClosed, color: '#6366F1' },
        });

        findingY += findingSpacing;
      });
    }

    // Column 4: Scheme Requirements
    const reqList = Array.from(usedRuleIds);
    if (reqList.length === 0 && scheme) {
      reqList.push(...scheme.rules.slice(0, 3).map((r) => r.rule_id));
    }
    let reqY = 40;
    reqList.forEach((ruleId) => {
      const ruleObj = scheme?.rules.find((r) => r.rule_id === ruleId);
      builtNodes.push({
        id: `req:${ruleId}`,
        type: 'evidenceNode',
        position: { x: 960, y: reqY },
        data: {
          label: ruleObj ? ruleObj.title : ruleId,
          subtitle: 'Fictional sample rule',
          variant: 'requirement',
          selection: {
            kind: 'node',
            title: ruleObj ? ruleObj.title : ruleId,
            subtitle: `${ruleId} • Fictional demonstration rule`,
            category: 'Scheme Requirement',
            description:
              ruleObj?.description ||
              'Configured validation rule for the fictional HaqBridge Sample Student Scholarship.',
          },
        },
      });
      reqY += 130;
    });

    return { nodes: builtNodes, edges: builtEdges };
  }, [documents, analysis, scheme]);

  return (
    <div className="space-y-3">
      {/* Legend */}
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-[#E2E8F0] bg-white px-4 py-2.5 text-xs">
        <span className="font-semibold text-[#102E35]">Legend:</span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-[#F0FDFA] border-2 border-[#0F766E]" />
          Application
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-[#F0F9FF] border-2 border-[#0284C7]" />
          Supporting Doc
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-[#FEF2F2] border-2 border-[#DC2626]" />
          Contradiction
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-[#FFFBEB] border-2 border-[#D97706]" />
          Warning / Notice
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-[#F0FDF4] border-2 border-[#16A34A]" />
          Resolved
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-[#EEF2FF] border-2 border-[#6366F1]" />
          Scheme Rule
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8 h-[560px] rounded-xl border border-[#E2E8F0] bg-white overflow-hidden">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            nodeTypes={NODE_TYPES}
            fitView
            fitViewOptions={{ padding: 0.18 }}
            onNodeClick={(_e, node) => {
              const sel = (node.data as CustomNodeData)?.selection;
              if (sel) setSelection(sel);
            }}
            onEdgeClick={(_e, edge) => {
              const sel = (edge.data as { selection?: GraphSelectionDetails } | undefined)?.selection;
              if (sel) {
                setSelection(sel);
              } else {
                setSelection({
                  kind: 'edge',
                  title: String(edge.label || 'Relationship'),
                  category: 'Evidence Graph Link',
                  description: `Connects ${edge.source} to ${edge.target}.`,
                });
              }
            }}
          >
            <Background color="#E2E8F0" gap={18} />
            <Controls />
          </ReactFlow>
        </div>

        <div className="lg:col-span-4 h-[560px]">
          <EvidencePanel selection={selection} onClose={() => setSelection(null)} />
        </div>
      </div>
    </div>
  );
}
