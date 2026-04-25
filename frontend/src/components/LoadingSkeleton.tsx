export function LoadingSkeleton() {
  return (
    <div className="w-full flex flex-col gap-6 animate-in fade-in w-full">
      <div className="glass-card p-8 shadow-2xl">
        <div className="flex items-center gap-3 mb-8">
           <div className="w-5 h-5 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
           <span className="text-brand-400 font-medium text-sm animate-pulse">Analyzing CCR regulations...</span>
        </div>
        <div className="space-y-4 w-full">
          <div className="skeleton h-4 w-5/6 rounded-lg"></div>
          <div className="skeleton h-4 w-full rounded-lg"></div>
          <div className="skeleton h-4 w-4/5 rounded-lg"></div>
          <div className="skeleton h-4 w-full rounded-lg"></div>
          <div className="skeleton h-4 w-3/4 rounded-lg"></div>
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="skeleton h-32 w-full rounded-xl opacity-50"></div>
        <div className="skeleton h-32 w-full rounded-xl opacity-50"></div>
      </div>
    </div>
  );
}
