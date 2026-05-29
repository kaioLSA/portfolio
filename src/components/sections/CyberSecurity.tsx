"use client";

import { motion } from "framer-motion";
import { skills } from "@/data/content";
import { SectionLabel } from "@/components/ui/SectionLabel";
import { SplitReveal } from "@/components/typography/SplitReveal";

const logLines = [
  "[SOC] monitor :: stream conectado",
  "[ALERT] anomalia detectada — 02:14:33",
  "[SCAN] superfície mapeada — 1.842 hosts",
  "[BLUE] correlação de eventos :: OK",
  "[RED] payload validado em ambiente isolado",
  "[RISK] indicador atualizado — score 7.2",
];

export function CyberSecurity() {
  return (
    <section
      id="cyber"
      className="relative overflow-hidden bg-ink py-32 md:py-44"
    >
      <div className="absolute inset-0 tech-grid opacity-40" />
      <div className="pointer-events-none absolute inset-x-0 top-0 h-px overflow-hidden">
        <div className="h-px w-full animate-scan bg-gradient-to-r from-transparent via-accent to-transparent" />
      </div>
      <div className="pointer-events-none absolute -left-40 top-1/2 h-[500px] w-[500px] rounded-full bg-accent/15 blur-[140px]" />

      <div className="relative mx-auto max-w-shell px-6">
        <SectionLabel index="03">CYBER SECURITY</SectionLabel>
        <SplitReveal
          as="h2"
          mode="chars"
          className="max-w-4xl text-balance text-4xl font-bold leading-[1.05] md:text-6xl"
        >
          Defesa em tempo real. Ofensiva com método.
        </SplitReveal>

        <div className="mt-16 grid gap-6 lg:grid-cols-[1fr_1fr]">
          {/* terminal SOC */}
          <motion.div
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.8 }}
            className="glass overflow-hidden rounded-2xl"
          >
            <div className="flex items-center gap-2 border-b border-white/10 px-5 py-3">
              <span className="h-2.5 w-2.5 rounded-full bg-red-500/70" />
              <span className="h-2.5 w-2.5 rounded-full bg-yellow-500/70" />
              <span className="h-2.5 w-2.5 rounded-full bg-green-500/70" />
              <span className="ml-3 font-mono text-[11px] tracking-[2px] text-white/40">
                soc-monitor — live
              </span>
            </div>
            <div className="space-y-2 p-6 font-mono text-[12px] leading-relaxed">
              {logLines.map((l, i) => (
                <motion.p
                  key={l}
                  initial={{ opacity: 0, x: -10 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: 0.3 + i * 0.18 }}
                  className={
                    l.includes("ALERT")
                      ? "text-red-400"
                      : l.includes("RED")
                        ? "text-accent"
                        : "text-white/55"
                  }
                >
                  {l}
                </motion.p>
              ))}
              <motion.span
                className="inline-block h-4 w-2 bg-accent align-middle"
                animate={{ opacity: [1, 0, 1] }}
                transition={{ duration: 1, repeat: Infinity }}
              />
            </div>
          </motion.div>

          {/* cards de capacidade */}
          <div className="grid gap-6 sm:grid-cols-2">
            {skills.slice(0, 2).map((s, i) => (
              <motion.div
                key={s.title}
                initial={{ opacity: 0, y: 40 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.12, duration: 0.7 }}
                whileHover={{ y: -8 }}
                className="glass group relative flex flex-col rounded-2xl p-6"
              >
                <span className="font-mono text-[10px] uppercase tracking-[2px] text-accent">
                  {s.tag}
                </span>
                <h3 className="mt-3 text-xl font-semibold">{s.title}</h3>
                <p className="mt-3 text-sm leading-relaxed text-white/50">{s.desc}</p>
                <ul className="mt-5 space-y-2">
                  {s.items.map((it) => (
                    <li
                      key={it}
                      className="flex items-center gap-2 text-xs text-white/60"
                    >
                      <span className="h-1 w-1 rounded-full bg-accent" />
                      {it}
                    </li>
                  ))}
                </ul>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
