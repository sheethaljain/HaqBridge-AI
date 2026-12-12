import { jsPDF } from 'jspdf';
import type { CaseDetail } from '../types';
import { DOCUMENT_TYPE_LABELS, FIELD_LABELS } from './formatters';

export function downloadRecoveryReportPdf(caseDetail: CaseDetail): void {
  const analysis = caseDetail.current_analysis;
  if (!analysis) return;

  const doc = new jsPDF({ unit: 'mm', format: 'a4' });
  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();
  const margin = 16;
  const maxWidth = pageWidth - margin * 2;
  let y = 18;

  const ensureSpace = (neededMm: number) => {
    if (y + neededMm > pageHeight - 18) {
      doc.addPage();
      y = 18;
    }
  };

  const addWrapped = (text: string, fontSize = 10, bold = false, color: [number, number, number] = [15, 23, 42]) => {
    doc.setFont('helvetica', bold ? 'bold' : 'normal');
    doc.setFontSize(fontSize);
    doc.setTextColor(color[0], color[1], color[2]);
    const lines = doc.splitTextToSize(text, maxWidth) as string[];
    const lineHeight = fontSize * 0.45 + 1.2;
    for (const line of lines) {
      ensureSpace(lineHeight + 2);
      doc.text(line, margin, y);
      y += lineHeight;
    }
  };

  const addSectionHeading = (title: string) => {
    ensureSpace(14);
    y += 3;
    doc.setDrawColor(15, 118, 110);
    doc.setLineWidth(0.5);
    doc.line(margin, y, pageWidth - margin, y);
    y += 5;
    addWrapped(title, 12, true, [16, 46, 53]);
    y += 1;
  };

  // Header
  addWrapped('HaqBridge AI — Application Recovery Report', 16, true, [15, 118, 110]);
  addWrapped('Your Benefits. Your Rights. Your Way Forward.', 9, false, [100, 116, 139]);
  y += 2;
  addWrapped(`Case Title: ${caseDetail.title}`, 9.5, false);
  addWrapped(`Case ID: ${caseDetail.id}`, 9, false, [100, 116, 139]);
  addWrapped(`Generated: ${new Date().toLocaleString()}`, 9, false, [100, 116, 139]);
  addWrapped(`Scheme: ${analysis.scheme_name} (${analysis.scheme_disclaimer})`, 9.5, true, [180, 83, 9]);

  // Readiness
  addSectionHeading('Application Readiness Summary');
  const scoreText = analysis.readiness.score !== null ? `${analysis.readiness.score}/100` : 'Assessment incomplete';
  addWrapped(`Readiness Indicator: ${scoreText} — ${analysis.readiness.label}`, 10.5, true);
  addWrapped(
    `Documents Analyzed: ${analysis.readiness.documents_analyzed} | Critical: ${analysis.readiness.critical_count} | Warnings: ${analysis.readiness.warning_count} | Resolved: ${analysis.readiness.resolved_count}`,
    9.5,
  );
  addWrapped(analysis.readiness.disclaimer, 8.5, false, [100, 116, 139]);

  // Documents & Confirmed Fields
  addSectionHeading('Documents & Confirmed Information');
  for (const d of caseDetail.documents) {
    addWrapped(`• ${d.original_filename} [${DOCUMENT_TYPE_LABELS[d.document_type]}]`, 10, true);
    if (d.confirmed_extraction) {
      const f = d.confirmed_extraction.fields;
      const keyFields: Array<keyof typeof f> = [
        'applicant_name',
        'date_of_birth',
        'annual_income',
        'income_period',
        'issue_date',
        'expiry_date',
        'submission_date',
      ];
      for (const k of keyFields) {
        const val = f[k]?.value;
        if (val !== null && val !== undefined && String(val).trim() !== '') {
          addWrapped(`   - ${FIELD_LABELS[k] || k}: ${val}${f[k].user_edited ? ' (User verified/edited)' : ''}`, 9);
        }
      }
    }
  }

  // Findings
  addSectionHeading('Deterministic Validation Findings');
  if (analysis.findings.length === 0) {
    addWrapped('No discrepancies detected by configured checks.', 9.5);
  } else {
    for (const f of analysis.findings) {
      addWrapped(`[${f.severity.toUpperCase()} | ${f.status.toUpperCase()}] ${f.title}`, 10, true);
      addWrapped(f.description, 9);
      for (const ev of f.evidence) {
        if (ev.source_snippet) {
          addWrapped(`   Evidence (${ev.field_name}, p.${ev.page_number ?? '?'}): "${ev.source_snippet}"`, 8.5, false, [71, 85, 105]);
        }
      }
      y += 1.5;
    }
  }

  // Root-Cause Analysis
  if (analysis.root_cause_analysis) {
    addSectionHeading('Gemini Evidence-Based Root-Cause Analysis');
    addWrapped(analysis.root_cause_analysis.summary, 9.5);
    y += 1;
    for (const rc of analysis.root_cause_analysis.root_causes) {
      addWrapped(`• (${rc.likelihood.toUpperCase()} likelihood) ${rc.title}`, 10, true);
      addWrapped(rc.explanation, 9);
      if (rc.uncertainty) {
        addWrapped(`   Uncertainty: ${rc.uncertainty}`, 8.5, false, [100, 116, 139]);
      }
      y += 1;
    }
  }

  // Recovery Roadmap
  if (analysis.recovery_roadmap) {
    addSectionHeading('Personalized Recovery Roadmap');
    addWrapped(analysis.recovery_roadmap.summary, 9.5);
    y += 1;
    for (const act of analysis.recovery_roadmap.actions) {
      addWrapped(`${act.order}. ${act.title} [Priority: ${act.priority.toUpperCase()}]`, 10, true);
      addWrapped(act.description, 9);
      addWrapped(`   Verify: ${act.verification_instruction}`, 8.5, false, [15, 118, 110]);
      if (act.suggested_authority) {
        addWrapped(`   Channel: ${act.suggested_authority}`, 8.5, false, [100, 116, 139]);
      }
      y += 1;
    }
  }

  // Revalidation Summary
  if (analysis.revalidation_diff) {
    const diff = analysis.revalidation_diff;
    addSectionHeading('Document Revalidation Comparison');
    addWrapped(`Replaced: ${diff.previous_document_name} -> ${diff.replacement_document_name}`, 9.5, true);
    addWrapped(
      `Open Issues: ${diff.previous_issue_count} -> ${diff.current_issue_count} | Readiness: ${diff.previous_readiness_score ?? 'N/A'} -> ${diff.current_readiness_score ?? 'N/A'}`,
      9.5,
    );
    for (const r of diff.resolved_findings) {
      addWrapped(`   [RESOLVED] ${r.title}`, 9, false, [22, 163, 74]);
    }
    for (const rem of diff.remaining_findings) {
      addWrapped(`   [REMAINING] ${rem.title}`, 9, false, [217, 119, 6]);
    }
  }

  // Persistent Disclaimer
  addSectionHeading('Important Notice & Disclaimer');
  addWrapped(
    'HaqBridge helps you prepare and understand your application. It does not determine official eligibility or guarantee approval.',
    9.5,
    true,
    [185, 28, 28],
  );

  doc.save(`HaqBridge_Recovery_Report_${caseDetail.id.slice(0, 8)}.pdf`);
}
