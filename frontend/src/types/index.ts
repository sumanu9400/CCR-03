// src/types/index.ts
// ─── Core domain types for the CCR Compliance Agent ────────────────────────

export interface RetrievedDoc {
  title_number: string;
  title_description: string;
  section_number: string;
  section_title: string;
  text: string;
  url: string;
  score: number;
  extraction_status?: 'complete' | 'partial';
}

export interface HallucinationCheck {
  hallucination_detected: boolean;
  hallucinated_citations: string[];
  verified_citations?: string[];
  total_citations_checked?: number;
}

export interface QualityMetrics {
  quality: 'Excellent' | 'Good' | 'Fair' | 'Poor' | 'N/A' | 'Clarification Required';
  explanation?: string;
  hallucination_penalty?: number;
  has_disclaimer?: boolean;
  has_citations?: boolean;
  response_length?: number;
  retrieval_score?: number;
  confidence?: number;
}

export interface QueryResponse {
  query: string;
  response: string;
  retrieved_docs: RetrievedDoc[];
  hallucination_check: HallucinationCheck;
  quality: QualityMetrics;
  processing_time_ms?: number;
  llm_provider?: string;
  error?: string;
}

export interface QueryRequest {
  question: string;
  title_filter?: string;
  k?: number;
  facility_type?: string;
}

// ─── Stats / Coverage ───────────────────────────────────────────────────────

export interface CoverageStats {
  percent: number;
  extracted: number;
  total_discovered: number;
  missing: number;
}

export interface DataStats {
  total_sections_extracted: number;
  partial_extractions: number;
  titles_found: string[];
  titles_count: number;
  total_urls_discovered: number;
  failed_urls: number;
}

export interface VectorDBStats {
  collection_name?: string;
  vector_count?: number;
  error?: string;
}

export interface StatsResponse {
  timestamp: string;
  data: DataStats;
  coverage: CoverageStats;
  vector_db: VectorDBStats;
}

export interface HealthResponse {
  status: string;
  service: string;
  timestamp: string;
  llm_provider: string;
  qdrant_mode: string;
}

// ─── Query History ───────────────────────────────────────────────────────────

export interface HistoryEntry {
  id: string;
  question: string;
  facility_type?: string;
  timestamp: string;
  quality?: string;
  processing_time_ms?: number;
}

// ─── UI State ────────────────────────────────────────────────────────────────

export type LoadingState = 'idle' | 'loading' | 'success' | 'error';
export type ThemeMode = 'dark' | 'light';
export type FacilityType = 'restaurant' | 'farm' | 'theater' | 'general' | '';
