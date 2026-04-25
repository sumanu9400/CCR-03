import { CheckCircle2, AlertTriangle, ShieldCheck } from 'lucide-react';
import type { QualityMetrics, HallucinationCheck } from '../types';

interface MetricsPanelProps {
  quality?: QualityMetrics;
  hallucination?: HallucinationCheck;
  timeMs?: number;
}

export function MetricsPanel({ quality, hallucination, timeMs }: MetricsPanelProps) {
  if (!quality) return null;

  const isHighQuality = quality.quality === 'Excellent' || quality.quality === 'Good';
  const hasHallucination = hallucination?.hallucination_detected;

  return (
    <div className="mt-8 pt-6 border-t border-white/[0.08] flex flex-wrap items-center gap-4 text-sm">
      {/* Response Quality Badge */}
      <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full border ${isHighQuality ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400' : 'bg-yellow-500/10 border-yellow-500/20 text-yellow-400'}`}>
        <ShieldCheck className="w-4 h-4" />
        <span className="font-medium">{quality.quality} Confidence</span>
      </div>

      {/* Hallucination Risk Bar */}
      <div className="flex items-center gap-3 flex-1 min-w-[200px] bg-surface-800 rounded-lg p-2 border border-white/[0.04]">
        <span className="text-slate-400 text-xs font-medium">AI Risk Check:</span>
        <div className="flex-1 h-1.5 bg-surface-900 rounded-full overflow-hidden relative">
           <div className={`absolute left-0 top-0 h-full ${hasHallucination ? 'bg-rose-500 w-[90%]' : 'bg-emerald-500 w-[10%]'}`} />
        </div>
        {hasHallucination ? (
          <span className="text-rose-400 text-xs flex items-center gap-1 font-medium animate-pulse"><AlertTriangle className="w-3 h-3"/> High Risk</span>
        ) : (
          <span className="text-emerald-400 text-xs flex items-center gap-1 font-medium"><CheckCircle2 className="w-3 h-3"/> Passed</span>
        )}
      </div>

      {/* Time */}
      {timeMs && (
        <div className="text-slate-500 text-xs">
          Generated in {(timeMs / 1000).toFixed(2)}s
        </div>
      )}
    </div>
  );
}
