// src/store/useAppStore.ts
import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type {
  QueryResponse,
  HistoryEntry,
  LoadingState,
  FacilityType,
} from '../types';

interface AppState {
  // ── Theme ────────────────────────────────────────────────────────────────
  theme: 'dark' | 'light';
  toggleTheme: () => void;

  // ── Current Query ────────────────────────────────────────────────────────
  question: string;
  facilityType: FacilityType;
  topK: number;
  titleFilter: string;
  setQuestion: (q: string) => void;
  setFacilityType: (f: FacilityType) => void;
  setTopK: (k: number) => void;
  setTitleFilter: (t: string) => void;

  // ── Response ─────────────────────────────────────────────────────────────
  result: QueryResponse | null;
  loadingState: LoadingState;
  error: string | null;
  setResult: (r: QueryResponse | null) => void;
  setLoadingState: (s: LoadingState) => void;
  setError: (e: string | null) => void;

  // ── Query History ─────────────────────────────────────────────────────────
  history: HistoryEntry[];
  addToHistory: (entry: HistoryEntry) => void;
  clearHistory: () => void;
  removeFromHistory: (id: string) => void;

  // ── Settings ─────────────────────────────────────────────────────────────
  apiUrl: string;
  setApiUrl: (url: string) => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      // ── Theme ──────────────────────────────────────────────────────────
      theme: 'dark',
      toggleTheme: () =>
        set((s) => ({ theme: s.theme === 'dark' ? 'light' : 'dark' })),

      // ── Query State ────────────────────────────────────────────────────
      question: '',
      facilityType: '',
      topK: 5,
      titleFilter: '',
      setQuestion: (q) => set({ question: q }),
      setFacilityType: (f) => set({ facilityType: f }),
      setTopK: (k) => set({ topK: k }),
      setTitleFilter: (t) => set({ titleFilter: t }),

      // ── Response State ─────────────────────────────────────────────────
      result: null,
      loadingState: 'idle',
      error: null,
      setResult: (r) => set({ result: r }),
      setLoadingState: (s) => set({ loadingState: s }),
      setError: (e) => set({ error: e }),

      // ── History ────────────────────────────────────────────────────────
      history: [],
      addToHistory: (entry) =>
        set((s) => ({
          history: [entry, ...s.history].slice(0, 20), // cap at 20
        })),
      clearHistory: () => set({ history: [] }),
      removeFromHistory: (id) =>
        set((s) => ({ history: s.history.filter((h) => h.id !== id) })),

      // ── Settings ───────────────────────────────────────────────────────
      apiUrl: 'http://localhost:5000',
      setApiUrl: (url) => set({ apiUrl: url }),
    }),
    {
      name: 'ccr-agent-store',
      partialize: (s) => ({
        theme: s.theme,
        history: s.history,
        facilityType: s.facilityType,
        topK: s.topK,
        titleFilter: s.titleFilter,
        apiUrl: s.apiUrl,
      }),
    }
  )
);
