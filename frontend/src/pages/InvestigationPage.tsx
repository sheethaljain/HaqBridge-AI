import { useEffect, useMemo, useState } from 'react';
import {
  ArrowRight,
  CheckCircle2,
  FileDown,
  FileText,
  GitFork,
  ListChecks,
  RefreshCw,
  RotateCcw,
  Table2,
} from 'lucide-react';
import { ApiClientError, api } from '../services/api';
import type {
  CaseDetail,
  DocumentRecord,
  GrievanceLetterResponse,
  SchemeConfig,
  SupportedLanguage,
  TranslatedExplanation,
  WizardStep,
} from '../types';
import { downloadRecoveryReportPdf } from '../utils/generateReport';
import { Badge, Button, Card, ErrorState, LoadingState } from '../components/common/UI';
import { DocumentPreview } from '../components/documents/DocumentPreview';
import { ExtractionReview, type ExtractionDraft } from '../components/documents/ExtractionReview';
import { UploadZone } from '../components/documents/UploadZone';
import { ComparisonTable } from '../components/investigation/ComparisonTable';
import { EvidenceGraph } from '../components/investigation/EvidenceGraph';
import { FindingCard } from '../components/investigation/FindingCard';
import { ReadinessIndicator } from '../components/investigation/ReadinessIndicator';
import { RootCauseCard } from '../components/investigation/RootCauseCard';
import { BeforeAfterDiff } from '../components/recovery/BeforeAfterDiff';
import { GrievanceEditor } from '../components/recovery/GrievanceEditor';
import { LanguageSwitcher } from '../components/recovery/LanguageSwitcher';
import { RecoveryTimeline } from '../components/recovery/RecoveryTimeline';
import { RevalidationPanel } from '../components/recovery/RevalidationPanel';
import { VoiceGuidance } from '../components/recovery/VoiceGuidance';

interface InvestigationPageProps {
  schemes: SchemeConfig[];
  caseDetail: CaseDetail | null;
  onCaseUpdated: (updated: CaseDetail | null) => void;
  initialStep?: WizardStep;
}

const STEPS: Array<{ id: WizardStep; num: number; label: string }> = [
  { id: 'upload', num: 1, label: 'Upload' },
  { id: 'review', num: 2, label: 'Review' },
  { id: 'investigate', num: 3, label: 'Investigate' },
  { id: 'recovery', num: 4, label: 'Recovery' },
  { id: 'revalidate', num: 5, label: 'Revalidate' },
  { id: 'summary', num: 6, label: 'Summary' },
];

export function InvestigationPage({
  schemes,
  caseDetail,
  onCaseUpdated,
  initialStep = 'upload',
}: InvestigationPageProps) {
  const [step, setStep] = useState<WizardStep>(initialStep);
  const [selectedSchemeId, setSelectedSchemeId] = useState(
    schemes[0]?.scheme_id || 'haqbridge-sample-scholarship-2026',
  );
  const [investigateTab, setInvestigateTab] = useState<'summary' | 'compare' | 'graph'>('summary');
  const [loadingStage, setLoadingStage] = useState<string | null>(null);
  const [errorState, setErrorState] = useState<{
    message: string;
    code?: string;
    retryable?: boolean;
    retryAction?: () => void;
  } | null>(null);
  const [previewDoc, setPreviewDoc] = useState<DocumentRecord | null>(null);
  const [stagedReplacement, setStagedReplacement] = useState<DocumentRecord | null>(null);

  // Stretch P1 states
  const [language, setLanguage] = useState<SupportedLanguage>('en');
  const [translations, setTranslations] = useState<
    Partial<Record<SupportedLanguage, TranslatedExplanation>>
  >({});
  const [translating, setTranslating] = useState(false);
  const [grievance, setGrievance] = useState<GrievanceLetterResponse | null>(null);
  const [grievanceLoading, setGrievanceLoading] = useState(false);
  const [grievanceError, setGrievanceError] = useState<string | null>(null);

  const busy = loadingStage !== null;
  const activeScheme = schemes.find(
    (s) => s.scheme_id === (caseDetail?.scheme_id || selectedSchemeId),
  );

  // Sync step automatically when a saved case is opened externally
  useEffect(() => {
    setStagedReplacement(null);
    setTranslations({});
    setLanguage('en');
    setGrievance(null);
    if (!caseDetail) {
      setStep('upload');
      return;
    }
    if (caseDetail.current_analysis) {
      if (caseDetail.current_analysis.revalidation_diff) {
        setStep('revalidate');
      } else {
        setStep('investigate');
      }
    } else if (caseDetail.documents.some((d) => d.original_extraction !== null)) {
      setStep('review');
    } else {
      setStep('upload');
    }
  }, [caseDetail?.id]);

  const handleApiError = (err: unknown, retryAction?: () => void) => {
    if (err instanceof ApiClientError) {
      setErrorState({
        message: err.message,
        code: err.error_code,
        retryable: err.retryable,
        retryAction,
      });
    } else {
      setErrorState({
        message: err instanceof Error ? err.message : 'An unexpected error occurred.',
        retryable: Boolean(retryAction),
        retryAction,
      });
    }
    if (caseDetail) {
      void api.getCase(caseDetail.id).then(onCaseUpdated).catch(() => {});
    }
  };

  const ensureCase = async (): Promise<CaseDetail> => {
    if (caseDetail) return caseDetail;
    const created = await api.createCase(selectedSchemeId);
    onCaseUpdated(created);
    return created;
  };

  const handleUploadFiles = async (files: File[]) => {
    setErrorState(null);
    setLoadingStage('Uploading documents...');
    try {
      const target = await ensureCase();
      await api.uploadDocuments(target.id, files);
      const refreshed = await api.getCase(target.id);
      onCaseUpdated(refreshed);
    } catch (err) {
      handleApiError(err);
    } finally {
      setLoadingStage(null);
    }
  };

  const handleRemoveDoc = async (docId: string) => {
    if (!caseDetail) return;
    setErrorState(null);
    setLoadingStage('Removing document...');
    try {
      await api.deleteDocument(caseDetail.id, docId);
      onCaseUpdated(await api.getCase(caseDetail.id));
    } catch (err) {
      handleApiError(err);
    } finally {
      setLoadingStage(null);
    }
  };

  const handleLoadDemo = async () => {
    setErrorState(null);
    setLoadingStage('Loading synthetic demonstration documents...');
    try {
      const demoCase = await api.loadDemoCase();
      onCaseUpdated(demoCase);
      setStep('upload');
    } catch (err) {
      handleApiError(err, handleLoadDemo);
    } finally {
      setLoadingStage(null);
    }
  };

  const handleExtract = async () => {
    if (!caseDetail) return;
    setErrorState(null);
    setLoadingStage('Reading documents with Gemini...');
    try {
      const updated = await api.extractCase(caseDetail.id);
      onCaseUpdated(updated);
      setStep('review');
    } catch (err) {
      handleApiError(err, handleExtract);
    } finally {
      setLoadingStage(null);
    }
  };

  const handleConfirmAndInvestigate = async (drafts: ExtractionDraft[]) => {
    if (!caseDetail) return;
    setErrorState(null);
    setLoadingStage(
      'Validating extracted information, comparing document fields, and investigating root causes...',
    );
    try {
      await api.confirmExtractions(caseDetail.id, drafts);
      await api.analyzeCase(caseDetail.id, false);
      const updated = await api.getCase(caseDetail.id);
      onCaseUpdated(updated);
      setTranslations({});
      setLanguage('en');
      setStep('investigate');
      setInvestigateTab('summary');
    } catch (err) {
      handleApiError(err, () => void handleConfirmAndInvestigate(drafts));
    } finally {
      setLoadingStage(null);
    }
  };

  const handleRetryAi = async () => {
    if (!caseDetail) return;
    setErrorState(null);
    setLoadingStage('Retrying Gemini interpretation & recovery roadmap...');
    try {
      await api.analyzeCase(caseDetail.id, true);
      onCaseUpdated(await api.getCase(caseDetail.id));
    } catch (err) {
      handleApiError(err, handleRetryAi);
    } finally {
      setLoadingStage(null);
    }
  };

  const handleUploadReplacement = async (targetDocId: string, file: File) => {
    if (!caseDetail) return;
    setErrorState(null);
    setLoadingStage('Reading replacement document with Gemini...');
    try {
      const staged = await api.replaceDocument(caseDetail.id, targetDocId, file);
      setStagedReplacement(staged);
      onCaseUpdated(await api.getCase(caseDetail.id));
    } catch (err) {
      handleApiError(err);
    } finally {
      setLoadingStage(null);
    }
  };

  const handleConfirmRevalidate = async (replacementDocId: string, drafts: ExtractionDraft[]) => {
    if (!caseDetail) return;
    setErrorState(null);
    setLoadingStage('Revalidating documents, updating evidence graph, and recalculating readiness...');
    try {
      await api.revalidateCase(caseDetail.id, replacementDocId, { extractions: drafts });
      setStagedReplacement(null);
      setTranslations({});
      setLanguage('en');
      onCaseUpdated(await api.getCase(caseDetail.id));
    } catch (err) {
      handleApiError(err, () => void handleConfirmRevalidate(replacementDocId, drafts));
    } finally {
      setLoadingStage(null);
    }
  };

  const handleToggleChecklist = async (actionId: string, completed: boolean) => {
    if (!caseDetail) return;
    try {
      await api.updateChecklist(caseDetail.id, actionId, completed);
      onCaseUpdated(await api.getCase(caseDetail.id));
    } catch (err) {
      handleApiError(err);
    }
  };

  const handleLanguageChange = async (lang: SupportedLanguage) => {
    setLanguage(lang);
    if (lang === 'en' || !caseDetail || translations[lang]) return;
    setTranslating(true);
    setErrorState(null);
    try {
      const res = await api.translateCase(caseDetail.id, lang);
      setTranslations((prev) => ({ ...prev, [lang]: res }));
      onCaseUpdated(await api.getCase(caseDetail.id));
    } catch (err) {
      handleApiError(err, () => void handleLanguageChange(lang));
      setLanguage('en');
    } finally {
      setTranslating(false);
    }
  };

  const handleGenerateGrievance = async () => {
    if (!caseDetail) return;
    setGrievanceLoading(true);
    setGrievanceError(null);
    try {
      const res = await api.draftGrievance(caseDetail.id);
      setGrievance(res);
      onCaseUpdated(await api.getCase(caseDetail.id));
    } catch (err) {
      setGrievanceError(err instanceof Error ? err.message : 'Unable to generate draft letter.');
    } finally {
      setGrievanceLoading(false);
    }
  };

  const handleStartNew = () => {
    setStagedReplacement(null);
    setTranslations({});
    setLanguage('en');
    setGrievance(null);
    setErrorState(null);
    onCaseUpdated(null);
    setStep('upload');
  };

  const hasExtracted = Boolean(caseDetail?.documents.some((d) => d.original_extraction !== null));
  const hasAnalysis = Boolean(caseDetail?.current_analysis);
  const analysis = caseDetail?.current_analysis ?? null;
  const activeTranslation = language === 'en' ? null : translations[language] ?? null;

  const voiceText = useMemo(() => {
    if (!analysis) return '';
    if (activeTranslation) {
      const steps = activeTranslation.actions
        .map((a, i) => `Step ${i + 1}: ${a.title}. ${a.description}`)
        .join(' ');
      return `${activeTranslation.roadmap_summary} ${steps}`;
    }
    if (!analysis.recovery_roadmap) return analysis.root_cause_analysis?.summary || '';
    const steps = analysis.recovery_roadmap.actions
      .map((a) => `Step ${a.order}: ${a.title}. ${a.description}`)
      .join(' ');
    return `${analysis.recovery_roadmap.summary} ${steps}`;
  }, [analysis, activeTranslation]);

  const isStepAvailable = (id: WizardStep): boolean => {
    if (id === 'upload') return true;
    if (id === 'review') return hasExtracted;
    return hasAnalysis;
  };

  return (
    <div className="space-y-5">
      {/* Guided Stepper */}
      <Card className="p-3 sm:p-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-3">
          <div>
            <h1 className="text-lg font-bold text-[#102E35]">
              {caseDetail?.title || 'New Application Investigation'}
            </h1>
            <p className="text-xs text-[#64748B]">
              {caseDetail?.scheme_disclaimer ||
                'Fictional demonstration scheme — not an official government scholarship.'}
            </p>
          </div>
          {caseDetail && (
            <Button variant="outline" size="sm" onClick={handleStartNew} disabled={busy}>
              <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
              New Investigation
            </Button>
          )}
        </div>

        <nav aria-label="Investigation wizard steps" className="grid grid-cols-3 sm:grid-cols-6 gap-2">
          {STEPS.map((s) => {
            const active = step === s.id;
            const unlocked = isStepAvailable(s.id);
            return (
              <button
                key={s.id}
                type="button"
                disabled={!unlocked || busy}
                onClick={() => setStep(s.id)}
                className={`flex items-center justify-center gap-1.5 rounded-lg px-2.5 py-2 text-xs font-semibold border transition-colors cursor-pointer disabled:opacity-45 disabled:cursor-not-allowed ${
                  active
                    ? 'bg-[#0F766E] text-white border-[#0F766E]'
                    : unlocked
                      ? 'bg-[#F8FAFC] text-[#102E35] border-[#E2E8F0] hover:bg-[#F0FDFA]'
                      : 'bg-white text-[#94A3B8] border-[#E2E8F0]'
                }`}
              >
                <span
                  className={`w-5 h-5 rounded-full text-[11px] flex items-center justify-center font-bold ${
                    active ? 'bg-white text-[#0F766E]' : 'bg-[#E2E8F0] text-[#334155]'
                  }`}
                >
                  {s.num}
                </span>
                <span>{s.label}</span>
              </button>
            );
          })}
        </nav>
      </Card>

      {loadingStage && (
        <LoadingState
          stageMessage={loadingStage}
          detail="Processing real backend & Gemini operations — please wait."
        />
      )}

      {errorState && (
        <ErrorState
          message={errorState.message}
          errorCode={errorState.code}
          retryable={errorState.retryable}
          onRetry={errorState.retryAction}
        />
      )}

      {/* STEP 1: UPLOAD */}
      {step === 'upload' && (
        <UploadZone
          schemes={schemes}
          selectedSchemeId={caseDetail?.scheme_id || selectedSchemeId}
          onSelectScheme={setSelectedSchemeId}
          caseDetail={caseDetail}
          busy={busy}
          onUploadFiles={handleUploadFiles}
          onRemoveDocument={handleRemoveDoc}
          onLoadDemoCase={handleLoadDemo}
          onExtract={handleExtract}
          onPreviewDocument={setPreviewDoc}
        />
      )}

      {/* STEP 2: REVIEW EXTRACTED INFO */}
      {step === 'review' && caseDetail && (
        <ExtractionReview
          documents={caseDetail.documents}
          busy={busy}
          onPreviewDocument={setPreviewDoc}
          onConfirmAndContinue={handleConfirmAndInvestigate}
        />
      )}

      {/* STEP 3: INVESTIGATION RESULTS */}
      {step === 'investigate' && caseDetail && analysis && (
        <div className="space-y-5">
          <ReadinessIndicator readiness={analysis.readiness} />

          {/* Sub-tabs */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="inline-flex rounded-xl border border-[#E2E8F0] bg-white p-1">
              <button
                type="button"
                onClick={() => setInvestigateTab('summary')}
                className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer ${
                  investigateTab === 'summary'
                    ? 'bg-[#102E35] text-white'
                    : 'text-[#475569] hover:bg-[#F8FAFC]'
                }`}
              >
                <FileText className="w-3.5 h-3.5" aria-hidden="true" />
                Summary &amp; Findings ({analysis.findings.length})
              </button>
              <button
                type="button"
                onClick={() => setInvestigateTab('compare')}
                className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer ${
                  investigateTab === 'compare'
                    ? 'bg-[#102E35] text-white'
                    : 'text-[#475569] hover:bg-[#F8FAFC]'
                }`}
              >
                <Table2 className="w-3.5 h-3.5" aria-hidden="true" />
                Comparison Table
              </button>
              <button
                type="button"
                onClick={() => setInvestigateTab('graph')}
                className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer ${
                  investigateTab === 'graph'
                    ? 'bg-[#102E35] text-white'
                    : 'text-[#475569] hover:bg-[#F8FAFC]'
                }`}
              >
                <GitFork className="w-3.5 h-3.5" aria-hidden="true" />
                Interactive Evidence Graph
              </button>
            </div>

            <Button variant="primary" onClick={() => setStep('recovery')}>
              View Recovery Plan
              <ArrowRight className="w-4 h-4" aria-hidden="true" />
            </Button>
          </div>

          {investigateTab === 'summary' && (
            <div className="space-y-5">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold text-[#102E35]">
                    Deterministic Cross-Document &amp; Scheme Findings
                  </h2>
                  <Badge tone="neutral">Authoritative Rule Checks</Badge>
                </div>
                {analysis.findings.length === 0 ? (
                  <Card className="p-5 text-sm text-[#15803D] bg-[#F0FDF4] border-[#BBF7D0]">
                    No discrepancies or missing requirements detected by configured checks.
                  </Card>
                ) : (
                  analysis.findings.map((f) => <FindingCard key={f.id} finding={f} />)
                )}
              </div>

              <RootCauseCard
                rootCauseAnalysis={analysis.root_cause_analysis}
                aiStatus={analysis.ai_stage_status.root_cause || 'ok'}
                aiError={analysis.ai_stage_errors.root_cause}
                documents={caseDetail.documents}
                retrying={busy}
                onRetryAi={handleRetryAi}
              />
            </div>
          )}

          {investigateTab === 'compare' && (
            <ComparisonTable documents={caseDetail.documents} findings={analysis.findings} />
          )}

          {investigateTab === 'graph' && (
            <EvidenceGraph
              documents={caseDetail.documents}
              analysis={analysis}
              scheme={activeScheme}
            />
          )}
        </div>
      )}

      {/* STEP 4: RECOVERY ROADMAP */}
      {step === 'recovery' && caseDetail && analysis && (
        <div className="space-y-5">
          <Card className="p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
            <LanguageSwitcher
              currentLanguage={language}
              loading={translating}
              onSelectLanguage={handleLanguageChange}
            />
            <VoiceGuidance textToRead={voiceText} language={language} />
          </Card>

          {translating && (
            <LoadingState stageMessage="Translating explanations with Gemini..." />
          )}

          <RecoveryTimeline
            roadmap={analysis.recovery_roadmap}
            aiStatus={analysis.ai_stage_status.roadmap || 'ok'}
            aiError={analysis.ai_stage_errors.roadmap}
            findings={analysis.findings}
            documents={caseDetail.documents}
            checklistState={analysis.checklist_state}
            translated={activeTranslation}
            retrying={busy}
            onToggleChecklist={handleToggleChecklist}
            onRetryAi={handleRetryAi}
          />

          <div className="flex justify-end">
            <Button variant="primary" size="lg" onClick={() => setStep('revalidate')}>
              <RefreshCw className="w-4 h-4" aria-hidden="true" />
              Fix and Revalidate
            </Button>
          </div>
        </div>
      )}

      {/* STEP 5: FIX & REVALIDATE */}
      {step === 'revalidate' && caseDetail && analysis && (
        <div className="space-y-5">
          <RevalidationPanel
            caseDetail={caseDetail}
            stagedDoc={stagedReplacement}
            busy={busy}
            onUploadReplacement={handleUploadReplacement}
            onConfirmRevalidate={handleConfirmRevalidate}
            onPreviewDocument={setPreviewDoc}
          />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <Button variant="outline" onClick={() => { setStep('investigate'); setInvestigateTab('graph'); }}>
              <GitFork className="w-4 h-4" aria-hidden="true" />
              Inspect Updated Evidence Graph
            </Button>
            <Button variant="primary" size="lg" onClick={() => setStep('summary')}>
              <ListChecks className="w-4 h-4" aria-hidden="true" />
              View Final Summary
            </Button>
          </div>
        </div>
      )}

      {/* STEP 6: FINAL SUMMARY */}
      {step === 'summary' && caseDetail && analysis && (
        <div className="space-y-5">
          <ReadinessIndicator readiness={analysis.readiness} />

          {analysis.revalidation_diff && (
            <BeforeAfterDiff diff={analysis.revalidation_diff} />
          )}

          <Card className="p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-[#102E35] flex items-center gap-2">
                  <CheckCircle2 className="w-5 h-5 text-[#0F766E]" aria-hidden="true" />
                  Final Investigation Summary
                </h2>
                <p className="text-xs text-[#64748B] mt-0.5">
                  Resolving detected document discrepancies improves application readiness, but does
                  not guarantee official eligibility or government approval.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button
                  variant="primary"
                  onClick={() => downloadRecoveryReportPdf(caseDetail)}
                >
                  <FileDown className="w-4 h-4" aria-hidden="true" />
                  Download Recovery Report (PDF)
                </Button>
                <Button variant="outline" onClick={handleStartNew}>
                  Start New Investigation
                </Button>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
              {analysis.findings.map((f) => (
                <FindingCard key={f.id} finding={f} />
              ))}
            </div>
          </Card>

          <GrievanceEditor
            letter={grievance}
            loading={grievanceLoading}
            error={grievanceError}
            onGenerate={handleGenerateGrievance}
          />
        </div>
      )}

      <DocumentPreview document={previewDoc} onClose={() => setPreviewDoc(null)} />
    </div>
  );
}
