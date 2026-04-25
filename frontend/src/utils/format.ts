// src/utils/format.ts

/** Format milliseconds into a human-readable duration string. */
export function formatMs(ms: number): string {
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

/** Format a number as a percentage string. */
export function formatPercent(value: number, decimals = 1): string {
  return `${value.toFixed(decimals)}%`;
}

/** Truncate a string to a max length with ellipsis. */
export function truncate(str: string, max = 120): string {
  if (str.length <= max) return str;
  return str.slice(0, max).trimEnd() + '…';
}

/** Format an ISO timestamp to a locale string. */
export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  });
}

/** Returns a Tailwind color class based on quality label. */
export function qualityColor(quality: string): string {
  switch (quality) {
    case 'Excellent': return 'text-emerald-400';
    case 'Good':      return 'text-cyan-400';
    case 'Fair':      return 'text-amber-400';
    case 'Poor':      return 'text-rose-400';
    default:          return 'text-slate-400';
  }
}

/** Returns a Tailwind badge class based on quality label. */
export function qualityBadge(quality: string): string {
  switch (quality) {
    case 'Excellent': return 'badge-green';
    case 'Good':      return 'badge-blue';
    case 'Fair':      return 'badge-yellow';
    case 'Poor':      return 'badge-red';
    default:          return 'badge-blue';
  }
}

/** Map a 0–1 score to a color class. */
export function scoreColor(score: number): string {
  if (score >= 0.75) return 'text-emerald-400';
  if (score >= 0.5)  return 'text-amber-400';
  return 'text-rose-400';
}

/** Map a 0–1 score to a progress-bar color class. */
export function scoreBarColor(score: number): string {
  if (score >= 0.75) return 'bg-emerald-500';
  if (score >= 0.5)  return 'bg-amber-500';
  return 'bg-rose-500';
}

/** Map a coverage % to a bar colour. */
export function coverageBarColor(pct: number): string {
  if (pct >= 90) return 'bg-emerald-500';
  if (pct >= 70) return 'bg-amber-500';
  return 'bg-rose-500';
}

/** Generate a short unique ID (for history entries). */
export function nanoid(): string {
  return Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
}
