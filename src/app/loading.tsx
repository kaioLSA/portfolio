export default function Loading() {
  return (
    <div className="fixed inset-0 z-[200] flex items-center justify-center bg-ink">
      <div className="flex flex-col items-center gap-6">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-white/10 border-t-accent" />
        <span className="font-mono text-[11px] uppercase tracking-[4px] text-white/40">
          Carregando
        </span>
      </div>
    </div>
  );
}
