// src/hooks/useQuery.ts
import { useCallback } from 'react';
import { ccrApi } from '../services/api';
import { useAppStore } from '../store/useAppStore';
import { nanoid } from '../utils/format';
import type { QueryRequest } from '../types';

export function useQuery() {
  const {
    topK,
    titleFilter,
    facilityType,
    setResult,
    setLoadingState,
    setError,
    addToHistory,
  } = useAppStore();

  const submit = useCallback(
    async (question: string) => {
      if (!question.trim()) return;

      setLoadingState('loading');
      setError(null);
      setResult(null);

      const payload: QueryRequest = {
        question: question.trim(),
        k: topK,
        title_filter: titleFilter || undefined,
        facility_type: facilityType || undefined,
      };

      try {
        const data = await ccrApi.query(payload);
        console.log("API Response:", data);

        if (!data || !data.response) {
          setResult({
            query: question.trim(),
            response: "No valid response received from the server.",
            retrieved_docs: [],
            quality: { quality: "N/A", explanation: "Error" },
            hallucination_check: { hallucination_detected: false, hallucinated_citations: [] },
          });
          setLoadingState('success');
        } else {
          setResult(data);
          setLoadingState('success');

          addToHistory({
            id: nanoid(),
            question: question.trim(),
            facility_type: facilityType || undefined,
            timestamp: new Date().toISOString(),
            quality: data.quality?.quality,
            processing_time_ms: data.processing_time_ms,
          });
        }
      } catch (err) {
        console.log("API Error:", err);
        setResult({
          query: question.trim(),
          response: "Something went wrong. Please try again.",
          retrieved_docs: [],
          quality: { quality: "N/A", explanation: "Error" },
          hallucination_check: { hallucination_detected: false, hallucinated_citations: [] },
        });
        const msg = err instanceof Error ? err.message : 'Request failed';
        setError(msg);
        setLoadingState('error');
      }
    },
    [topK, titleFilter, facilityType, setResult, setLoadingState, setError, addToHistory]
  );

  return { submit };
}
