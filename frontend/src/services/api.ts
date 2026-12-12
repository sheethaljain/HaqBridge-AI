import type {
  ApiErrorPayload,
  CaseDetail,
  CaseSummary,
  DocumentRecord,
  ExtractedField,
  DocumentType,
  GeminiCallLogEntry,
  GrievanceLetterResponse,
  HealthStatus,
  InvestigationResult,
  SchemeConfig,
  SupportedLanguage,
  TranslatedExplanation,
} from '../types';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

export class ApiClientError extends Error {
  error_code: string;
  retryable: boolean;
  status: number;
  details?: Record<string, unknown> | null;

  constructor(payload: ApiErrorPayload, status: number) {
    super(payload.message);
    this.error_code = payload.error_code;
    this.retryable = payload.retryable;
    this.status = status;
    this.details = payload.details;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init);
  } catch {
    throw new ApiClientError(
      {
        error_code: 'NETWORK_ERROR',
        message: 'Could not reach the HaqBridge backend server. Verify the backend is running.',
        retryable: true,
      },
      0,
    );
  }

  if (!response.ok) {
    let payload: ApiErrorPayload = {
      error_code: 'HTTP_ERROR',
      message: `Request failed with status ${response.status}.`,
      retryable: response.status >= 500,
    };
    try {
      const parsed = await response.json();
      if (parsed && typeof parsed.message === 'string') {
        payload = parsed;
      }
    } catch {
      // ignore non-json error body
    }
    throw new ApiClientError(payload, response.status);
  }

  return (await response.json()) as T;
}

export const api = {
  getHealth: () => request<HealthStatus>('/health'),

  getSchemes: () => request<{ schemes: SchemeConfig[] }>('/schemes'),

  createCase: (scheme_id = 'haqbridge-sample-scholarship-2026', title?: string) =>
    request<CaseDetail>('/cases', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scheme_id, title }),
    }),

  listCases: () => request<CaseSummary[]>('/cases'),

  getCase: (caseId: string) => request<CaseDetail>(`/cases/${caseId}`),

  deleteCase: (caseId: string) =>
    request<{ deleted: boolean; case_id: string }>(`/cases/${caseId}`, {
      method: 'DELETE',
    }),

  loadDemoCase: () =>
    request<CaseDetail>('/demo/load', {
      method: 'POST',
    }),

  uploadDocuments: (caseId: string, files: File[]) => {
    const formData = new FormData();
    files.forEach((f) => formData.append('files', f));
    return request<DocumentRecord[]>(`/cases/${caseId}/documents`, {
      method: 'POST',
      body: formData,
    });
  },

  deleteDocument: (caseId: string, documentId: string) =>
    request<{ deleted: boolean; document_id: string }>(
      `/cases/${caseId}/documents/${documentId}`,
      { method: 'DELETE' },
    ),

  extractCase: (caseId: string) =>
    request<CaseDetail>(`/cases/${caseId}/extract`, {
      method: 'POST',
    }),

  confirmExtractions: (
    caseId: string,
    extractions: Array<{
      document_id: string;
      document_type?: DocumentType;
      fields: Record<string, ExtractedField>;
      rejection_reason?: string | null;
    }>,
  ) =>
    request<CaseDetail>(`/cases/${caseId}/extractions`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ extractions }),
    }),

  analyzeCase: (caseId: string, retryAiOnly = false) =>
    request<InvestigationResult>(
      `/cases/${caseId}/analyze?retry_ai_only=${retryAiOnly ? 'true' : 'false'}`,
      { method: 'POST' },
    ),

  replaceDocument: (caseId: string, documentId: string, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return request<DocumentRecord>(
      `/cases/${caseId}/documents/${documentId}/replace`,
      { method: 'POST', body: formData },
    );
  },

  revalidateCase: (
    caseId: string,
    replacement_document_id: string,
    confirmed_updates?: {
      extractions: Array<{
        document_id: string;
        document_type?: DocumentType;
        fields: Record<string, ExtractedField>;
        rejection_reason?: string | null;
      }>;
    },
  ) =>
    request<InvestigationResult>(`/cases/${caseId}/revalidate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ replacement_document_id, confirmed_updates }),
    }),

  updateChecklist: (caseId: string, action_id: string, completed: boolean) =>
    request<{ checklist_state: Record<string, boolean> }>(`/cases/${caseId}/checklist`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action_id, completed }),
    }),

  translateCase: (caseId: string, language: SupportedLanguage) =>
    request<TranslatedExplanation>(`/cases/${caseId}/translate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ language }),
    }),

  draftGrievance: (caseId: string) =>
    request<GrievanceLetterResponse>(`/cases/${caseId}/grievance`, {
      method: 'POST',
    }),

  getGeminiLogs: (caseId: string) =>
    request<GeminiCallLogEntry[]>(`/cases/${caseId}/gemini-logs`),

  getPreviewUrl: (previewPath: string) => {
    if (previewPath.startsWith('http')) return previewPath;
    const baseWithoutApi = API_BASE_URL.replace(/\/api\/?$/, '');
    return `${baseWithoutApi}${previewPath}`;
  },

  getCorrectedDemoDownloadUrl: () => `${API_BASE_URL}/demo/corrected-document`,
};
