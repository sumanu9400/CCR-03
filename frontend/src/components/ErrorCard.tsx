import { useState } from 'react';
import { AlertCircle, ChevronDown, ChevronUp, RefreshCw } from 'lucide-react';

interface ErrorCardProps {
  error: string;
  onRetry: () => void;
}

export function ErrorCard({ error, onRetry }: ErrorCardProps) {
  const [showDetails, setShowDetails] = useState(false);

  // Parse error types
  const isNetwork = error.toLowerCase().includes('network') || error.toLowerCase().includes('failed to fetch');
  const title = isNetwork ? 'Server Unreachable' : 'Something went wrong';
  const description = isNetwork 
    ? 'Unable to connect to the CCR AI engine. Please check your connection or try again later.'
    : 'An error occurred while processing your compliance request.';

  return (
    <div className="glass-card mb-8 p-6 border-rose-500/30 bg-rose-500/5 animate-in fade-in slide-in-from-bottom-4 w-full">
      <div className="flex items-start gap-4">
        <div className="p-2 bg-rose-500/10 rounded-lg shrink-0">
          <AlertCircle className="w-6 h-6 text-rose-400" />
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-rose-400 text-lg">{title}</h3>
          <p className="text-slate-300 text-sm mt-1">{description}</p>
          
          <div className="mt-4 flex gap-3 items-center">
            <button onClick={onRetry} className="btn-primary py-2 px-4 text-sm flex items-center gap-2">
              <RefreshCw className="w-4 h-4" /> Try Again
            </button>
            <button 
              onClick={() => setShowDetails(!showDetails)}
              className="text-slate-400 text-sm flex items-center gap-1 hover:text-slate-200 transition-colors"
            >
              {showDetails ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              {showDetails ? 'Hide Details' : 'Show Details'}
            </button>
          </div>

          {showDetails && (
            <div className="mt-4 p-3 bg-black/40 rounded-lg border border-rose-500/20 font-mono text-xs text-rose-300/80 overflow-x-auto whitespace-pre-wrap">
              {error}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
