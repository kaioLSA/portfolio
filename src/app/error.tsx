"use client";

export default function Error({ reset }: { reset: () => void }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-ink">
      <p className="font-mono text-[11px] uppercase tracking-[4px] text-accent">
        Erro de sistema
      </p>
      <h2 className="text-2xl font-semibold">Algo saiu do esperado.</h2>
      <button
        onClick={reset}
        className="rounded border border-accent bg-accent px-5 py-2 font-mono text-[11px] uppercase tracking-[2px] transition-colors hover:bg-accent-hover"
      >
        Tentar novamente
      </button>
    </div>
  );
}
