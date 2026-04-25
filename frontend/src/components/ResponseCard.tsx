import React, { useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import { BookOpen, ExternalLink, Copy, Check, AlertTriangle } from 'lucide-react';
import type { RetrievedDoc } from '../types';
import { MetricsPanel } from './MetricsPanel';

interface ResponseCardProps {
  response: string;
  docs?: RetrievedDoc[];
  quality?: any;
  hallucination?: any;
  timeMs?: number;
}

export function ResponseCard({ response, docs, quality, hallucination, timeMs }: ResponseCardProps) {
  const [copied, setCopied] = React.useState<string | null>(null);

  const copyCitation = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  const parsed = useMemo(() => {
    const safeResponse = response || "";
    const parts = safeResponse.split('**Disclaimer:**');
    const mainText = parts[0] || "";
    const disclaimer = parts.length > 1 ? parts[1].trim() : null;
    return { mainText, disclaimer };
  }, [response]);

  if (!response) {
    return (
      <div className="bg-black/20 border border-white/5 p-8 text-center text-slate-500 rounded-xl">
        <p>No response available from the neural engine.</p>
      </div>
    );
  }

  return (
    <div className="w-full flex flex-col gap-10 animate-fade-in">
      
      {/* Main Analysis Section */}
      <div className="relative">
        <div className="flex justify-between items-center mb-8">
          <div className="flex items-center gap-4">
             <div className="h-8 w-1 bg-accent-purple shadow-[0_0_10px_#b026ff]" />
             <h2 className="font-tech text-sm tracking-[0.2em] text-white">AI ANALYSIS LOG</h2>
          </div>
          <button 
            onClick={() => {
              navigator.clipboard.writeText(parsed.mainText);
              setCopied('main');
              setTimeout(() => setCopied(null), 2000);
            }}
            className="text-[10px] font-tech tracking-widest flex items-center gap-2 px-3 py-1.5 rounded bg-white/[0.03] border border-white/[0.08] hover:bg-white/[0.08] transition-all text-slate-500 hover:text-white"
          >
            {copied === 'main' ? <Check className="w-3.5 h-3.5 text-accent-cyan" /> : <Copy className="w-3.5 h-3.5" />}
            {copied === 'main' ? 'COPIED' : 'COPY LOG'}
          </button>
        </div>

        <div className="bg-[#0a0c14]/40 border border-white/[0.05] p-8 rounded-2xl relative overflow-hidden">
          <div className="absolute top-0 right-0 p-8 opacity-[0.02] pointer-events-none">
            <BookOpen className="w-48 h-48 transform rotate-12" />
          </div>
          
          <div className="relative z-10 prose-dark max-w-none text-[16px] leading-[1.8] text-slate-300">
            <ReactMarkdown>{parsed.mainText}</ReactMarkdown>
          </div>
          
          <div className="mt-8 pt-8 border-t border-white/[0.05]">
            <MetricsPanel quality={quality} hallucination={hallucination} timeMs={timeMs} />
          </div>
        </div>
      </div>

      {/* Sources Section */}
      {(docs || []).length > 0 && (
        <div className="w-full">
          <div className="flex items-center gap-4 mb-8">
             <div className="h-8 w-1 bg-accent-cyan shadow-[0_0_10px_#00f2ff]" />
             <h3 className="font-tech text-sm tracking-[0.2em] text-white">VERIFIED CITATIONS</h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {(docs || []).map((doc, idx) => (
              <div key={idx} className="bg-black/40 border border-white/[0.05] p-6 rounded-xl group transition-all duration-300 hover:border-accent-cyan/30 hover:bg-black/60">
                <div className="flex justify-between items-start mb-4">
                  <div className="flex flex-wrap gap-2 items-center">
                    <span className="font-tech text-[10px] px-3 py-1 bg-accent-cyan/10 text-accent-cyan border border-accent-cyan/20 rounded">
                      § {doc.section_number}
                    </span>
                    <span className="font-tech text-[9px] text-slate-500 tracking-widest px-2 py-1 bg-white/[0.03] rounded border border-white/[0.05]">
                      TITLE {doc.title_number}
                    </span>
                  </div>
                  <div className="flex gap-2 opacity-40 group-hover:opacity-100 transition-opacity">
                    <button 
                      onClick={() => copyCitation(`CCR Title ${doc.title_number}, § ${doc.section_number}: ${doc.title_description}`, idx.toString())}
                      className="p-1.5 text-slate-500 hover:text-white hover:bg-white/10 rounded transition-colors"
                    >
                      {copied === idx.toString() ? <Check className="w-4 h-4 text-accent-cyan" /> : <Copy className="w-4 h-4" />}
                    </button>
                    {doc.url && (
                      <a 
                        href={doc.url} 
                        target="_blank" 
                        rel="noreferrer"
                        className="p-1.5 text-slate-500 hover:text-accent-cyan hover:bg-accent-cyan/10 rounded transition-colors"
                      >
                        <ExternalLink className="w-4 h-4" />
                      </a>
                    )}
                  </div>
                </div>
                
                <h4 className="text-sm font-semibold text-slate-200 mb-3 leading-snug font-tech tracking-tight">
                  {doc.title_description}
                </h4>
                <p className="text-xs text-slate-400 line-clamp-4 leading-relaxed font-sans italic opacity-80">
                  "{doc.text}"
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Disclaimer */}
      {parsed.disclaimer && (
        <div className="bg-amber-500/5 border border-amber-500/10 rounded-xl p-6 flex items-start gap-4">
          <AlertTriangle className="w-5 h-5 text-amber-500 shrink-0 mt-1" />
          <div className="text-xs text-amber-200/60 leading-relaxed font-sans italic">
            <ReactMarkdown>{parsed.disclaimer}</ReactMarkdown>
          </div>
        </div>
      )}

    </div>
  );
}
