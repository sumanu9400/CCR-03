import React, { useState } from 'react';
import { Search, Loader2, Mic } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useAppStore } from './store/useAppStore';
import { useQuery } from './hooks/useQuery';
import { ResponseCard } from './components/ResponseCard';
import { ErrorCard } from './components/ErrorCard';
import { LoadingSkeleton } from './components/LoadingSkeleton';

export default function App() {
  const { question, setQuestion, result, loadingState, error } = useAppStore();
  const { submit } = useQuery();
  const [isFocused, setIsFocused] = useState(false);
  const resultsRef = React.useRef<HTMLDivElement>(null);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    submit(question);
    
    setTimeout(() => {
      resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
  };

  const suggestions = [
    { icon: "🛡️", text: "Heat Illness Prevention (Title 8)", q: "What are the Title 8 requirements for heat illness prevention?" },
    { icon: "🩹", text: "Workplace First Aid", q: "What are the mandatory first aid supplies for California workplaces?" },
    { icon: "♿", text: "ADA Accessibility (Title 24)", q: "What are the Title 24 accessibility requirements for bathrooms?" }
  ];

  return (
    <div className="min-h-screen bg-[#030712] text-slate-100 overflow-x-hidden relative font-sans">
      {/* Dynamic Background */}
      <div className="fixed inset-0 bg-neural-mesh pointer-events-none opacity-40 z-0" />
      <div className="fixed inset-0 bg-gradient-radial from-brand-600/5 to-transparent pointer-events-none z-0" />

      <main className="relative z-10 flex flex-col items-center pt-12 pb-24 px-6 max-w-6xl mx-auto">
        
        {/* System Pill */}
        <motion.div 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="system-pill mb-8"
        >
          <div className="status-dot" />
          SYSTEM ONLINE
        </motion.div>

        {/* Hero Section */}
        <motion.div 
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.8 }}
          className="text-center mb-16"
        >
          <h1 className="font-tech text-6xl md:text-7xl font-black tracking-[0.1em] text-white text-glow-cyan mb-2">
            CCR INTELLIGENCE
          </h1>
          <p className="font-sans text-[10px] md:text-xs text-slate-500 tracking-[0.4em] uppercase font-bold">
            California Code of Regulations • Neural Interface
          </p>
        </motion.div>

        {/* Feature Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 w-full mb-16">
          <motion.div 
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
            className="neural-card"
          >
            <div className="font-tech text-4xl font-extrabold text-accent-cyan text-glow-cyan mb-2">23K</div>
            <div className="text-[10px] font-bold tracking-[0.2em] text-slate-500 uppercase">Indexed Protocols</div>
          </motion.div>

          <motion.div 
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="neural-card"
          >
            <div className="font-tech text-4xl font-extrabold text-accent-cyan text-glow-cyan mb-2">2.0-flash</div>
            <div className="text-[10px] font-bold tracking-[0.2em] text-slate-500 uppercase">Neural Engine</div>
          </motion.div>

          <motion.div 
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.4 }}
            className="neural-card"
          >
            <div className="font-tech text-4xl font-extrabold text-accent-cyan text-glow-cyan mb-2">384</div>
            <div className="text-[10px] font-bold tracking-[0.2em] text-slate-500 uppercase">Vector Dimensions</div>
          </motion.div>
        </div>

        {/* Search Bay */}
        <motion.div 
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
          className="w-full max-w-4xl bg-[#0a0c14]/80 backdrop-blur-3xl border border-white/[0.05] rounded-3xl p-8 md:p-12 shadow-2xl"
        >
          <form onSubmit={handleSearch} className="flex flex-col gap-8">
            <div className="relative group">
              <div className={`absolute -inset-1 bg-accent-cyan/10 rounded-2xl blur-xl transition-opacity duration-500 ${isFocused ? 'opacity-100' : 'opacity-0'}`} />
              <div className="relative">
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onFocus={() => setIsFocused(true)}
                  onBlur={() => setIsFocused(false)}
                  placeholder="Initialize query parameter or use voice command..."
                  className="w-full bg-black/50 border-2 border-white/[0.05] focus:border-accent-cyan/40 rounded-2xl px-6 py-5 text-slate-200 placeholder-slate-600 focus:outline-none transition-all duration-300 pr-14"
                />
                <Mic className="absolute right-6 top-1/2 -translate-y-1/2 text-accent-cyan opacity-40 w-6 h-6 pointer-events-none" />
              </div>
            </div>

            <div className="flex flex-col items-center gap-6">
              <button 
                type="submit" 
                disabled={!question.trim() || loadingState === 'loading'}
                className="btn-neural w-full md:w-auto min-w-[300px]"
              >
                {loadingState === 'loading' ? (
                  <Loader2 className="w-6 h-6 animate-spin" />
                ) : (
                  'EXECUTE ANALYSIS'
                )}
              </button>

              <div className="flex flex-wrap justify-center gap-3">
                {suggestions.map((s, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => {
                      setQuestion(s.q);
                      submit(s.q);
                    }}
                    className="btn-chip"
                  >
                    <span>{s.icon}</span>
                    <span>{s.text}</span>
                  </button>
                ))}
              </div>
            </div>
          </form>
        </motion.div>

        {/* Results Area */}
        <div ref={resultsRef} className="w-full max-w-4xl mt-16 scroll-mt-12">
          <AnimatePresence mode="wait">
            {error && (
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                <ErrorCard error={error} onRetry={() => submit(question)} />
              </motion.div>
            )}

            {loadingState === 'loading' && !error && (
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                <LoadingSkeleton />
              </motion.div>
            )}

            {result && loadingState === 'success' && (
              <motion.div 
                initial={{ opacity: 0, y: 20 }} 
                animate={{ opacity: 1, y: 0 }}
                className="bg-black/40 border-l-4 border-accent-purple p-8 rounded-r-2xl"
              >
                <div className="font-tech text-accent-cyan text-[10px] tracking-[0.2em] font-bold mb-4">
                  ANALYSIS COMPLETE
                </div>
                <ResponseCard 
                  response={result.response} 
                  docs={result.retrieved_docs} 
                  quality={result.quality}
                  hallucination={result.hallucination_check}
                  timeMs={result.processing_time_ms}
                />
              </motion.div>
            )}
          </AnimatePresence>
        </div>

      </main>

      {/* Footer Decoration */}
      <div className="fixed bottom-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-accent-cyan/20 to-transparent blur-sm" />
    </div>
  );
}
