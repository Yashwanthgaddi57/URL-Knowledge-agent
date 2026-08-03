/**
 * API service for communicating with the backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || '/api';

interface AskRequest {
  url: string;
  question: string;
  conversation_id?: string;
}

interface Source {
  heading: string;
  text: string;
  url: string;
  similarity_score: number;
}

interface AskResponse {
  answer: string;
  confidence: number;
  sources: Source[];
  processing_time: string;
  conversation_id?: string;
}

interface ScrapeResponse {
  url: string;
  status: string;
  chunks_count: number;
  pages_count: number;
  processing_time: string;
  error?: string;
}

interface SummarizeResponse {
  summary: string;
  url: string;
  processing_time: string;
}

interface KeywordResponse {
  keywords: string[];
  url: string;
  processing_time: string;
}

interface FAQResponse {
  faqs: { question: string; answer: string }[];
  url: string;
  processing_time: string;
}

interface StatusResponse {
  status: string;
  llm_provider: string;
  embedding_provider: string;
  vector_db_provider: string;
  indexed_urls: number;
}

interface HistoryResponse {
  items: HistoryItem[];
  total: number;
}

interface HistoryItem {
  conversation_id: string;
  created_at: string;
  updated_at: string;
  url: string;
  question: string;
  entry_count: number;
}

class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
    this.name = 'ApiError';
  }
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const response = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new ApiError(
      errorBody.detail || `Request failed with status ${response.status}`,
      response.status
    );
  }

  return response.json();
}

export const api = {
  ask: (data: AskRequest): Promise<AskResponse> =>
    request('/ask', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  scrape: (url: string, crawl: boolean = false, maxDepth?: number): Promise<ScrapeResponse> =>
    request('/scrape', {
      method: 'POST',
      body: JSON.stringify({ url, crawl, max_depth: maxDepth }),
    }),

  summarize: (url: string, maxLength: number = 500): Promise<SummarizeResponse> =>
    request('/summarize', {
      method: 'POST',
      body: JSON.stringify({ url, max_length: maxLength }),
    }),

  keywords: (url: string): Promise<KeywordResponse> =>
    request('/keywords', {
      method: 'POST',
      body: JSON.stringify({ url }),
    }),

  questions: (url: string): Promise<FAQResponse> =>
    request('/questions', {
      method: 'POST',
      body: JSON.stringify({ url }),
    }),

  status: (): Promise<StatusResponse> =>
    request('/status'),

  clearCache: (): Promise<{ status: string; deleted_count: number }> =>
    request('/cache', {
      method: 'DELETE',
    }),

  history: (limit: number = 50, offset: number = 0): Promise<HistoryResponse> =>
    request(`/history?limit=${limit}&offset=${offset}`),
};

export type { AskResponse, Source, ScrapeResponse, SummarizeResponse, KeywordResponse, FAQResponse, StatusResponse, HistoryResponse, HistoryItem };
export { ApiError };
