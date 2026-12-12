export type DocumentType =
  | 'scholarship_application'
  | 'identity_document'
  | 'income_certificate'
  | 'enrollment_certificate'
  | 'rejection_notice'
  | 'residence_certificate'
  | 'other'
  | 'unknown';

export type ExtractionStatus = 'extracted' | 'missing' | 'uncertain' | 'unreadable';
export type SeverityLevel = 'critical' | 'warning' | 'informational';
export type FindingStatus = 'open' | 'resolved' | 'needs_review';
export type SupportedLanguage = 'en' | 'hi' | 'kn';

export interface HealthStatus {
  status: string;
  database_status: string;
  gemini_configured: boolean;
  gemini_model: string;
  demo_cache_enabled: boolean;
  max_upload_mb: number;
  max_documents_per_case: number;
}

export interface SchemeRule {
  rule_id: string;
  title: string;
  description: string;
  rule_type: string;
  parameters: Record<string, unknown>;
  severity: SeverityLevel;
  demonstration_only: boolean;
  label: string;
}

export interface SchemeConfig {
  scheme_id: string;
  scheme_name: string;
  version: string;
  demonstration_only: boolean;
  disclaimer_label: string;
  description: string;
  required_document_types: string[];
  optional_document_types: string[];
  rules: SchemeRule[];
}

export interface ExtractedField {
  value: string | number | null;
  confidence: number | null;
  source_snippet: string | null;
  page_number: number | null;
  status: ExtractionStatus;
  user_edited: boolean;
}

export interface ExtractedFields {
  applicant_name: ExtractedField;
  father_or_guardian_name: ExtractedField;
  date_of_birth: ExtractedField;
  address: ExtractedField;
  annual_income: ExtractedField;
  income_currency: ExtractedField;
  income_period: ExtractedField;
  issue_date: ExtractedField;
  expiry_date: ExtractedField;
  submission_date: ExtractedField;
  issuing_authority: ExtractedField;
  reference_number: ExtractedField;
  scheme_name: ExtractedField;
  application_status: ExtractedField;
}

export interface DocumentExtraction {
  document_id: string;
  document_type: DocumentType;
  fields: ExtractedFields;
  rejection_reason: string | null;
  relevant_text: string | null;
  warnings: string[];
}

export interface DocumentRecord {
  id: string;
  case_id: string;
  slot_id: string;
  version: number;
  original_filename: string;
  mime_type: string;
  file_hash: string;
  file_size: number;
  document_type: DocumentType;
  active: boolean;
  created_at: string;
  preview_url: string;
  original_extraction: DocumentExtraction | null;
  confirmed_extraction: DocumentExtraction | null;
}

export interface EvidenceReference {
  document_id: string;
  field_name: string;
  observed_value: string | null;
  source_snippet: string | null;
  page_number: number | null;
}

export interface ConflictingValue {
  document_id: string;
  document_name: string;
  document_type: string;
  field_name: string;
  raw_value: string | null;
  normalized_value: string | null;
  source_snippet: string | null;
  page_number: number | null;
}

export interface Finding {
  id: string;
  rule_id: string;
  type: string;
  severity: SeverityLevel;
  title: string;
  description: string;
  involved_document_ids: string[];
  involved_fields: string[];
  conflicting_values: ConflictingValue[];
  evidence: EvidenceReference[];
  rule_reference: string | null;
  status: FindingStatus;
  metadata: Record<string, unknown>;
}

export interface RootCause {
  id: string;
  title: string;
  explanation: string;
  likelihood: 'high' | 'medium' | 'low';
  finding_ids: string[];
  evidence: EvidenceReference[];
  uncertainty: string | null;
  explicitly_stated_in_rejection_notice: boolean;
}

export interface RootCauseAnalysis {
  summary: string;
  root_causes: RootCause[];
  limitations: string[];
  unresolved_questions: string[];
}

export interface RecoveryAction {
  id: string;
  order: number;
  title: string;
  description: string;
  finding_ids: string[];
  document_ids: string[];
  suggested_authority: string | null;
  priority: 'high' | 'medium' | 'low';
  effort: 'low' | 'medium' | 'high';
  verification_instruction: string;
  requires_human_confirmation: boolean;
}

export interface RecoveryRoadmap {
  summary: string;
  actions: RecoveryAction[];
  disclaimer: string;
}

export interface ReadinessIndicator {
  score: number | null;
  category:
    | 'assessment_incomplete'
    | 'significant_issues'
    | 'further_review_required'
    | 'minor_issues'
    | 'no_issues_detected';
  label: string;
  disclaimer: string;
  documents_analyzed: number;
  critical_count: number;
  warning_count: number;
  informational_count: number;
  missing_requirements_count: number;
  resolved_count: number;
  remaining_count: number;
}

export interface RevalidationChangeItem {
  finding_id: string;
  title: string;
  severity: string;
  previous_status: string | null;
  current_status: string;
  classification: 'resolved' | 'remaining' | 'new' | 'needs_review';
  summary: string;
}

export interface RevalidationDiff {
  previous_analysis_id: string;
  current_analysis_id: string;
  replaced_slot_id: string;
  previous_document_id: string;
  previous_document_name: string;
  replacement_document_id: string;
  replacement_document_name: string;
  previous_issue_count: number;
  current_issue_count: number;
  previous_readiness_score: number | null;
  current_readiness_score: number | null;
  previous_readiness_label: string;
  current_readiness_label: string;
  resolved_findings: RevalidationChangeItem[];
  remaining_findings: RevalidationChangeItem[];
  new_findings: RevalidationChangeItem[];
  needs_review_findings: RevalidationChangeItem[];
  field_changes: Array<{
    field_name: string;
    previous_value: string | null;
    new_value: string | null;
  }>;
}

export interface InvestigationResult {
  analysis_id: string;
  case_id: string;
  scheme_id: string;
  scheme_name: string;
  scheme_disclaimer: string;
  findings: Finding[];
  readiness: ReadinessIndicator;
  root_cause_analysis: RootCauseAnalysis | null;
  recovery_roadmap: RecoveryRoadmap | null;
  ai_stage_status: Record<string, string>;
  ai_stage_errors: Record<string, string>;
  revalidation_diff: RevalidationDiff | null;
  checklist_state: Record<string, boolean>;
  created_at: string;
}

export interface GeminiCallLogEntry {
  id: string;
  case_id: string | null;
  call_type: string;
  model: string;
  latency_ms: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
  retry_count: number;
  documents_processed: number;
  schema_valid: boolean;
  cached: boolean;
  fallback_reason: string | null;
  status: string;
  error_message: string | null;
  created_at: string;
}

export interface CaseSummary {
  id: string;
  scheme_id: string;
  title: string;
  status: string;
  is_demo: boolean;
  document_count: number;
  readiness_score: number | null;
  readiness_status: string | null;
  created_at: string;
  updated_at: string;
}

export interface CaseDetail {
  id: string;
  scheme_id: string;
  scheme_name: string;
  scheme_disclaimer: string;
  title: string;
  status: string;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
  documents: DocumentRecord[];
  inactive_documents: DocumentRecord[];
  current_analysis: InvestigationResult | null;
  previous_analysis: InvestigationResult | null;
  gemini_logs: GeminiCallLogEntry[];
}

export interface TranslatedExplanation {
  language: SupportedLanguage;
  language_label: string;
  ai_translated_notice: string;
  root_cause_summary: string;
  root_causes: Array<{
    id: string;
    title: string;
    explanation: string;
    uncertainty: string | null;
  }>;
  roadmap_summary: string;
  actions: Array<{
    id: string;
    title: string;
    description: string;
    verification_instruction: string;
    suggested_authority: string | null;
  }>;
  disclaimer: string;
}

export interface GrievanceLetterResponse {
  recipient_designation: string;
  subject: string;
  body: string;
  supporting_documents: string[];
  notice: string;
}

export interface ApiErrorPayload {
  error_code: string;
  message: string;
  retryable: boolean;
  details?: Record<string, unknown> | null;
}

export type WizardStep = 'upload' | 'review' | 'investigate' | 'recovery' | 'revalidate' | 'summary';
