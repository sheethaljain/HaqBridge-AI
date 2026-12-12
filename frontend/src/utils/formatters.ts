import type { DocumentType } from '../types';

export const DOCUMENT_TYPE_LABELS: Record<DocumentType, string> = {
  scholarship_application: 'Scholarship Application',
  identity_document: 'Identity Document',
  income_certificate: 'Income Certificate',
  enrollment_certificate: 'Enrollment Certificate',
  rejection_notice: 'Rejection Notice',
  residence_certificate: 'Residence Certificate',
  other: 'Other Document',
  unknown: 'Unknown / Unclassified',
};

export const FIELD_LABELS: Record<string, string> = {
  applicant_name: 'Applicant Name',
  father_or_guardian_name: 'Father / Guardian Name',
  date_of_birth: 'Date of Birth',
  address: 'Address',
  annual_income: 'Annual Household Income',
  income_currency: 'Income Currency',
  income_period: 'Income Reporting Period',
  issue_date: 'Certificate Issue Date',
  expiry_date: 'Certificate Expiry Date',
  submission_date: 'Application Submission Date',
  issuing_authority: 'Issuing Authority',
  reference_number: 'Document Reference No.',
  scheme_name: 'Scheme Name',
  application_status: 'Application Status',
};

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatTimestamp(iso: string): string {
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

export function maskReference(val: string | number | null | undefined): string {
  if (val === null || val === undefined) return 'Not available';
  const s = String(val);
  if (s.length <= 6) return s;
  return `${s.slice(0, 4)}••••${s.slice(-3)}`;
}
