"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";
import { featuredProjects, extraProjects, type Project } from "@/data/projects";
import { SectionLabel } from "@/components/ui/SectionLabel";
import { SplitReveal } from "@/components/typography/SplitReveal";
import { withBasePath } from "@/lib/utils/asset";

const SEVERITY_COLOR: Record<string, string> = {
  Critical: "text-red-400 border-red-400/30 bg-red-400/10",
  High: "text-orange-400 border-orange-400/30 bg-orange-400/10",
  Medium: "text-yellow-400 border-yellow-400/30 bg-yellow-400/10",
  Low: "text-blue-400 border-blue-400/30 bg-blue-400/10",
  Info: "text-white/40 border-white/10 bg-white/5",
};

const TYPE_ICON: Record<string, string> = {
  pentest: "◈",
  ctf: "⌬",
  dfir: "◉",
  malware: "◐",
};

/* ─── Viewer de código (.py, .ts…) ─── */
function CodeModal({
  label,
  file,
  onClose,
}: {
  label: string;
  file: string;
  onClose: () => void;
}) {
  const [content, setContent] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState(false);

  useEffect(() => {
    document.documentElement.style.overflow = "hidden";
    return () => { document.documentElement.style.overflow = ""; };
  }, []);

  if (loading && content === null && !err) {
    fetch(withBasePath(file))
      .then((r) => { if (!r.ok) throw new Error(); return r.text(); })
      .then((t) => { setContent(t); setLoading(false); })
      .catch(() => { setErr(true); setLoading(false); });
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-[120] flex items-center justify-center p-4 md:p-8"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/95 backdrop-blur-xl" />

      <motion.div
        initial={{ opacity: 0, y: 50, scale: 0.95 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 50, scale: 0.95 }}
        transition={{ type: "spring", stiffness: 220, damping: 24 }}
        onClick={(e) => e.stopPropagation()}
        className="relative z-10 flex w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-white/10 bg-[#0d0d0d]"
        style={{ maxHeight: "92vh" }}
      >
        {/* header */}
        <div className="flex shrink-0 items-center justify-between border-b border-white/[0.07] bg-white/[0.02] px-6 py-3">
          <div className="flex items-center gap-3">
            <span className="flex h-5 w-5 items-center justify-center rounded bg-accent/20 font-mono text-[10px] text-accent">
              {"{"}
            </span>
            <span className="font-mono text-[11px] uppercase tracking-[3px] text-white/40">
              {label}
            </span>
          </div>
          <button
            onClick={onClose}
            className="flex h-7 w-7 items-center justify-center rounded-full border border-white/10 font-mono text-[11px] text-white/40 transition-colors hover:border-white/30 hover:text-white"
          >
            ✕
          </button>
        </div>

        {/* linha de números + código */}
        <div className="overflow-y-auto" data-lenis-prevent>
          {loading && (
            <div className="flex items-center justify-center gap-3 py-16">
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/10 border-t-accent" />
              <span className="font-mono text-xs text-white/30">Carregando…</span>
            </div>
          )}
          {err && (
            <p className="py-16 text-center font-mono text-xs text-red-400/60">
              Erro ao carregar o arquivo.
            </p>
          )}
          {content && (
            <SyntaxHighlighter
              language="python"
              style={vscDarkPlus}
              showLineNumbers
              wrapLines={false}
              customStyle={{
                margin: 0,
                borderRadius: 0,
                background: "#0d0d0d",
                fontSize: "12px",
                lineHeight: "1.7",
                padding: "24px",
              }}
              lineNumberStyle={{
                color: "rgba(255,255,255,0.12)",
                fontSize: "11px",
                paddingRight: "20px",
                userSelect: "none",
                minWidth: "2.5em",
              }}
              codeTagProps={{ style: { fontFamily: "var(--font-geist-mono), monospace" } }}
            >
              {content}
            </SyntaxHighlighter>
          )}
        </div>
      </motion.div>
    </motion.div>
  );
}

/* ─── Viewer de relatório formatado ─── */
function ReportModal({ project, onClose }: { project: Project; onClose: () => void }) {
  const [content, setContent] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState(false);

  useEffect(() => {
    document.documentElement.style.overflow = "hidden";
    return () => { document.documentElement.style.overflow = ""; };
  }, []);

  if (loading && content === null && !err) {
    fetch(withBasePath(project.reportFile!))
      .then((r) => { if (!r.ok) throw new Error(); return r.text(); })
      .then((t) => { setContent(t); setLoading(false); })
      .catch(() => { setErr(true); setLoading(false); });
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-[110] flex items-center justify-center p-4 md:p-8"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/92 backdrop-blur-xl" />

      <motion.div
        initial={{ opacity: 0, y: 50, scale: 0.95 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 50, scale: 0.95 }}
        transition={{ type: "spring", stiffness: 220, damping: 24 }}
        onClick={(e) => e.stopPropagation()}
        className="relative z-10 flex w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-white/10 bg-[#0a0a0a]"
        style={{ maxHeight: "90vh" }}
      >
        {/* header */}
        <div className="flex shrink-0 items-center justify-between border-b border-white/[0.07] bg-white/[0.02] px-6 py-4">
          <div className="flex items-center gap-3">
            <span className="h-2 w-2 rounded-full bg-accent" style={{ boxShadow: "0 0 8px #3b82f6" }} />
            <span className="font-mono text-[11px] uppercase tracking-[3px] text-white/40">
              relatório — {project.title}
            </span>
          </div>
          <button
            onClick={onClose}
            className="flex h-7 w-7 items-center justify-center rounded-full border border-white/10 font-mono text-[11px] text-white/40 transition-colors hover:border-white/30 hover:text-white"
          >
            ✕
          </button>
        </div>

        {/* corpo — data-lenis-prevent impede o Lenis de roubar o scroll */}
        <div className="overflow-y-auto px-6 py-8 md:px-10" data-lenis-prevent>
          {loading && (
            <div className="flex items-center justify-center gap-3 py-16">
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/10 border-t-accent" />
              <span className="font-mono text-xs text-white/30">Carregando…</span>
            </div>
          )}
          {err && (
            <p className="py-16 text-center font-mono text-xs text-red-400/60">
              Erro ao carregar o relatório.
            </p>
          )}
          {content && (
            <div className="prose-report">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  h1: ({ children }) => (
                    <h1 className="mb-6 mt-2 text-2xl font-extrabold tracking-tight text-white md:text-3xl">
                      {children}
                    </h1>
                  ),
                  h2: ({ children }) => (
                    <h2 className="mb-4 mt-8 text-lg font-bold text-white/90">
                      {children}
                    </h2>
                  ),
                  h3: ({ children }) => (
                    <h3 className="mb-3 mt-6 font-mono text-[13px] uppercase tracking-[2px] text-accent">
                      {children}
                    </h3>
                  ),
                  h4: ({ children }) => (
                    <h4 className="mb-2 mt-4 text-sm font-semibold text-white/70">{children}</h4>
                  ),
                  p: ({ children }) => (
                    <p className="mb-4 text-sm leading-[1.8] text-white/55">{children}</p>
                  ),
                  strong: ({ children }) => (
                    <strong className="font-semibold text-white/85">{children}</strong>
                  ),
                  em: ({ children }) => (
                    <em className="italic text-white/60">{children}</em>
                  ),
                  code: ({ inline, children }: { inline?: boolean; children?: React.ReactNode }) =>
                    inline ? (
                      <code className="rounded bg-white/[0.07] px-1.5 py-0.5 font-mono text-[12px] text-accent/90">
                        {children}
                      </code>
                    ) : (
                      <code>{children}</code>
                    ),
                  pre: ({ children }) => (
                    <pre className="my-4 overflow-x-auto rounded-xl border border-white/[0.06] bg-white/[0.03] p-5 font-mono text-[12px] leading-[1.7] text-white/60">
                      {children}
                    </pre>
                  ),
                  ul: ({ children }) => (
                    <ul className="mb-4 space-y-1.5 pl-1">{children}</ul>
                  ),
                  ol: ({ children }) => (
                    <ol className="mb-4 list-decimal space-y-1.5 pl-5 text-sm text-white/55">{children}</ol>
                  ),
                  li: ({ children }) => (
                    <li className="flex gap-2.5 text-sm text-white/55">
                      <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-accent/60" />
                      <span>{children}</span>
                    </li>
                  ),
                  blockquote: ({ children }) => (
                    <blockquote className="my-4 border-l-2 border-accent/40 pl-4 text-sm italic text-white/45">
                      {children}
                    </blockquote>
                  ),
                  table: ({ children }) => (
                    <div className="my-4 overflow-x-auto rounded-xl border border-white/[0.07]">
                      <table className="w-full text-sm">{children}</table>
                    </div>
                  ),
                  thead: ({ children }) => (
                    <thead className="bg-white/[0.04]">{children}</thead>
                  ),
                  th: ({ children }) => (
                    <th className="px-4 py-3 text-left font-mono text-[10px] uppercase tracking-[2px] text-white/40">
                      {children}
                    </th>
                  ),
                  td: ({ children }) => (
                    <td className="border-t border-white/[0.05] px-4 py-3 text-white/55">
                      {children}
                    </td>
                  ),
                  hr: () => <hr className="my-8 border-white/[0.07]" />,
                  a: ({ href, children }) => (
                    <a href={href} target="_blank" rel="noopener noreferrer"
                      className="text-accent underline underline-offset-2 hover:text-accent/80">
                      {children}
                    </a>
                  ),
                }}
              >
                {content}
              </ReactMarkdown>
            </div>
          )}
        </div>
      </motion.div>
    </motion.div>
  );
}

/* ─── Modal de detalhes ─── */
function ProjectModal({
  project,
  onClose,
  onReport,
  onCode,
}: {
  project: Project;
  onClose: () => void;
  onReport: () => void;
  onCode: (label: string, file: string) => void;
}) {
  useEffect(() => {
    document.documentElement.style.overflow = "hidden";
    return () => { document.documentElement.style.overflow = ""; };
  }, []);

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-[100] flex items-center justify-center p-4 md:p-8"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/80 backdrop-blur-xl" />

      <motion.div
        initial={{ opacity: 0, scale: 0.93, y: 40 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.93, y: 40 }}
        transition={{ type: "spring", stiffness: 220, damping: 22 }}
        onClick={(e) => e.stopPropagation()}
        className="relative z-10 w-full max-w-3xl max-h-[88vh] overflow-y-auto rounded-2xl border border-white/10 bg-[#0b0b0b] p-8 text-white"
        data-lenis-prevent
      >
        {/* fechar */}
        <button
          onClick={onClose}
          className="absolute right-6 top-6 flex h-8 w-8 items-center justify-center rounded-full border border-white/10 text-white/50 transition-colors hover:text-white"
        >
          ✕
        </button>

        {/* header */}
        <span className="font-mono text-[11px] uppercase tracking-[3px] text-accent">
          {project.category}
        </span>
        <h2 className="mt-3 text-2xl font-bold text-white md:text-3xl">{project.title}</h2>
        <p className="mt-4 text-base leading-relaxed text-white/60">{project.desc}</p>

        {/* meta */}
        <div className="mt-6 grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-white/10 text-sm md:grid-cols-3">
          {(
            [
              ["Data", project.date] as [string, string],
              project.difficulty ? ["Dificuldade", project.difficulty] as [string, string] : null,
              project.flags ? ["Flags", `${project.flags} capturadas`] as [string, string] : null,
              project.methodology ? ["Metodologia", project.methodology] as [string, string] : null,
            ].filter((x): x is [string, string] => x !== null)
          ).map(([k, v]) => (
            <div key={k} className="bg-white/[0.03] px-5 py-4">
              <p className="font-mono text-[10px] uppercase tracking-[2px] text-white/40">{k}</p>
              <p className="mt-1 font-medium text-white">{v}</p>
            </div>
          ))}
        </div>

        {project.outcome && (
          <div className="mt-6 rounded-xl border border-accent/20 bg-accent/5 px-5 py-4">
            <p className="font-mono text-[10px] uppercase tracking-[2px] text-accent">Resultado</p>
            <p className="mt-1 text-sm text-white/70">{project.outcome}</p>
          </div>
        )}

        {project.findings && project.findings.length > 0 && (
          <div className="mt-8">
            <p className="mb-4 font-mono text-[11px] uppercase tracking-[3px] text-white/40">
              Principais Findings
            </p>
            <div className="space-y-3">
              {project.findings.map((f) => (
                <div key={f.id} className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-5">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <span className="font-mono text-[10px] text-white/30">{f.id}</span>
                    <div className="flex items-center gap-2">
                      <span className={`rounded-full border px-2 py-0.5 font-mono text-[10px] uppercase tracking-[1px] ${SEVERITY_COLOR[f.severity]}`}>
                        {f.severity}
                      </span>
                      <span className="font-mono text-[10px] text-white/30">CVSS {f.cvss}</span>
                    </div>
                  </div>
                  <p className="mt-2 text-sm font-medium text-white/80">{f.title}</p>
                  <p className="mt-2 text-xs leading-relaxed text-white/45">{f.desc}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {project.techniques && project.techniques.length > 0 && (
          <div className="mt-8">
            <p className="mb-4 font-mono text-[11px] uppercase tracking-[3px] text-white/40">
              Técnicas Aplicadas
            </p>
            <ul className="space-y-2">
              {project.techniques.map((t) => (
                <li key={t} className="flex gap-3 text-sm text-white/60">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-accent" />
                  {t}
                </li>
              ))}
            </ul>
          </div>
        )}

        {project.tools && project.tools.length > 0 && (
          <div className="mt-8">
            <p className="mb-4 font-mono text-[11px] uppercase tracking-[3px] text-white/40">
              Ferramentas
            </p>
            <div className="flex flex-wrap gap-2">
              {project.tools.map((t) => (
                <span key={t} className="rounded-full border border-white/10 px-3 py-1.5 font-mono text-[10px] uppercase tracking-[1px] text-white/50">
                  {t}
                </span>
              ))}
            </div>
          </div>
        )}

        {project.type === "pentest" && (
          <p className="mt-8 rounded-xl border border-white/5 px-5 py-4 font-mono text-[10px] leading-relaxed text-white/25">
            ⚠ Pentest real autorizado. Dados do cliente, domínio, subdomínios e nomes pessoais censurados conforme NDA.
          </p>
        )}

        {/* botões de ação — rodapé do modal */}
        {(project.codeFiles?.length || project.reportFile) && (
          <div className={`mt-8 grid gap-3 ${
            (project.codeFiles?.length ?? 0) + (project.reportFile ? 1 : 0) > 1
              ? "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3"
              : "grid-cols-1"
          }`}>
            {project.codeFiles?.map((cf) => (
              <button
                key={cf.file}
                onClick={() => onCode(cf.label, cf.file)}
                className="flex items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-4 py-4 font-mono text-[11px] uppercase tracking-[2px] text-white/70 transition-colors hover:border-accent/40 hover:bg-accent/10 hover:text-accent"
              >
                <span className="font-bold text-accent">{"{ }"}</span>
                {cf.label}
              </button>
            ))}
            {project.reportFile && (
              <button
                onClick={onReport}
                className="flex items-center justify-center gap-2 rounded-xl bg-accent px-4 py-4 font-mono text-[11px] uppercase tracking-[2px] text-white transition-colors hover:bg-accent-hover"
                style={{ boxShadow: "0 0 30px -6px rgba(59,130,246,0.5)" }}
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                  <polyline points="14 2 14 8 20 8"/>
                  <line x1="16" y1="13" x2="8" y2="13"/>
                  <line x1="16" y1="17" x2="8" y2="17"/>
                </svg>
                {project.codeFiles?.length ? "Guia Completo" : "Ler Relatório"}
              </button>
            )}
          </div>
        )}
      </motion.div>
    </motion.div>
  );
}

/* ─── Card compacto ─── */
function ProjectCard({
  project,
  index,
  onDetail,
}: {
  project: Project;
  index: number;
  onDetail: (p: Project) => void;
}) {
  return (
    <motion.article
      initial={{ opacity: 0, y: 50 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ delay: (index % 2) * 0.08, duration: 0.7 }}
      whileHover={{ y: -10 }}
      className="group relative flex cursor-default flex-col overflow-hidden rounded-2xl border border-black/10 bg-white/50 p-7 backdrop-blur transition-shadow hover:shadow-2xl"
    >
      <div className="pointer-events-none absolute -right-16 -top-16 h-40 w-40 rounded-full bg-accent/10 blur-3xl opacity-0 transition-opacity duration-500 group-hover:opacity-100" />

      <div className="mb-5 flex items-start justify-between gap-3">
        <span className="font-mono text-[11px] uppercase tracking-[2px] text-accent">
          {project.category}
        </span>
        <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-black/10 text-lg text-black/40">
          {TYPE_ICON[project.type]}
        </span>
      </div>

      <h3 className="text-xl font-bold leading-tight text-ink">{project.title}</h3>
      <p className="mt-3 flex-1 text-sm leading-relaxed text-black/55">{project.summary}</p>

      <div className="mt-5 flex flex-wrap gap-2">
        {project.tags.slice(0, 4).map((t) => (
          <span key={t} className="rounded-full border border-black/10 px-3 py-1 font-mono text-[10px] uppercase tracking-[1px] text-black/50">
            {t}
          </span>
        ))}
        {project.tags.length > 4 && (
          <span className="rounded-full border border-black/10 px-3 py-1 font-mono text-[10px] text-black/30">
            +{project.tags.length - 4}
          </span>
        )}
      </div>

      <div className="mt-6 flex items-center justify-between">
        <span className="font-mono text-[10px] uppercase tracking-[2px] text-black/35">
          {project.date}
        </span>
        <button
          onClick={() => onDetail(project)}
          className="group/btn inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-[2px] text-ink transition-all duration-300 hover:text-accent"
        >
          Ver detalhes
          <span className="transition-transform duration-300 group-hover/btn:translate-x-1">→</span>
        </button>
      </div>
    </motion.article>
  );
}

/* ─── Seção principal ─── */
export function Projects() {
  const [expanded, setExpanded] = useState(false);
  const [detail, setDetail] = useState<Project | null>(null);
  const [report, setReport] = useState<Project | null>(null);
  const [code, setCode] = useState<{ label: string; file: string } | null>(null);

  const visible = expanded ? [...featuredProjects, ...extraProjects] : featuredProjects;

  return (
    <section id="projetos" className="relative overflow-hidden bg-paper py-32 text-ink md:py-44">
      <div className="absolute inset-0 tech-grid-dark opacity-40" />

      <div className="relative mx-auto max-w-shell px-6">
        <SectionLabel index="07" dark>PROJETOS & CASES</SectionLabel>
        <SplitReveal
          as="h2"
          mode="chars"
          className="max-w-3xl text-balance text-4xl font-bold leading-[1.05] md:text-6xl"
        >
          Soluções que unem segurança, dados e IA.
        </SplitReveal>

        <div className="mt-16 grid gap-6 md:grid-cols-2">
          <AnimatePresence mode="popLayout">
            {visible.map((p, i) => (
              <ProjectCard key={p.id} project={p} index={i} onDetail={setDetail} />
            ))}
          </AnimatePresence>
        </div>

        {extraProjects.length > 0 && (
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="mt-10 flex justify-center"
          >
            <button
              onClick={() => setExpanded((v) => !v)}
              className="flex items-center gap-3 rounded-full border border-black/20 px-8 py-4 font-mono text-[11px] uppercase tracking-[2px] text-ink transition-all hover:border-accent hover:text-accent"
            >
              <motion.span animate={{ rotate: expanded ? 180 : 0 }} transition={{ duration: 0.35 }} className="inline-block">
                ↓
              </motion.span>
              {expanded ? "Ver menos" : `Ver mais (${extraProjects.length})`}
            </button>
          </motion.div>
        )}
      </div>

      <AnimatePresence>
        {detail && (
          <ProjectModal
            project={detail}
            onClose={() => setDetail(null)}
            onReport={() => { setDetail(null); setReport(detail); }}
            onCode={(label, file) => { setDetail(null); setCode({ label, file }); }}
          />
        )}
      </AnimatePresence>

      <AnimatePresence>
        {report && <ReportModal project={report} onClose={() => setReport(null)} />}
      </AnimatePresence>

      <AnimatePresence>
        {code && <CodeModal label={code.label} file={code.file} onClose={() => setCode(null)} />}
      </AnimatePresence>
    </section>
  );
}
