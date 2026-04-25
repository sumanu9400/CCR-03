// src/services/api.ts
import axios, { AxiosError } from 'axios';
import type {
  QueryRequest,
  QueryResponse,
  StatsResponse,
  HealthResponse,
} from '../types';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:5000';

export const api = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 300_000,          // 300s — Model loading and LLM can be slow
});

// ─── Interceptors ─────────────────────────────────────────────────────────────

api.interceptors.response.use(
  (res) => res,
  (err: AxiosError) => {
    const msg =
      (err.response?.data as { error?: string })?.error ??
      err.message ??
      'Unknown error';
    return Promise.reject(new Error(msg));
  }
);

// ─── Endpoints ────────────────────────────────────────────────────────────────

export const ccrApi = {
  /**
   * Submit a compliance question to the RAG agent.
   */
  query: async (payload: QueryRequest): Promise<QueryResponse> => {
    // Map facility_type into the question if provided
    let question = payload.question;
    if (
      payload.facility_type &&
      payload.facility_type !== 'general' &&
      payload.facility_type !== ''
    ) {
      const lower = question.toLowerCase();
      if (!['restaurant', 'farm', 'theater', 'facility'].some((w) => lower.includes(w))) {
        question = `${question} (facility type: ${payload.facility_type})`;
      }
    }

    const body = {
      question,
      title_filter: payload.title_filter || undefined,
      k: payload.k ?? 5,
    };

    const { data } = await api.post<QueryResponse>('/query', body);
    return data;
  },

  /**
   * Fetch coverage + vector DB stats.
   */
  stats: async (): Promise<StatsResponse> => {
    const { data } = await api.get<StatsResponse>('/stats');
    return data;
  },

  /**
   * Health check.
   */
  health: async (): Promise<HealthResponse> => {
    const { data } = await api.get<HealthResponse>('/health');
    return data;
  },
};
