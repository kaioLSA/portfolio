"use client";

import { motion } from "framer-motion";
import { SectionLabel } from "@/components/ui/SectionLabel";
import { SplitReveal } from "@/components/typography/SplitReveal";

const nodes = [
  { label: "Input", x: 13, y: 50 },
  { label: "Agente", x: 40, y: 26 },
  { label: "LangChain", x: 40, y: 74 },
  { label: "Tools / APIs", x: 66, y: 40 },
  { label: "Output", x: 87, y: 60 },
];

const edges = [
  [0, 1],
  [0, 2],
  [1, 3],
  [2, 3],
  [3, 4],
];

const features = [
  { t: "Agentes de IA", d: "Sistemas autônomos que raciocinam, decidem e executam." },
  { t: "LangChain", d: "Orquestração de modelos, memória e ferramentas." },
  { t: "Automações", d: "Fluxos inteligentes que eliminam trabalho repetitivo." },
  { t: "Integrações", d: "Conexão fluida entre sistemas, dados e modelos." },
];

export function AIautomation() {
  return (
    <section
      id="ia"
      className="relative overflow-hidden bg-gradient-to-b from-ink via-[#0a0a12] to-ink py-32 md:py-44"
    >
      <div className="pointer-events-none absolute right-0 top-0 h-[500px] w-[500px] rounded-full bg-accent/15 blur-[160px]" />

      <div className="relative mx-auto max-w-shell px-6">
        <SectionLabel index="04">IA & AUTOMAÇÃO</SectionLabel>
        <SplitReveal
          as="h2"
          mode="words"
          className="max-w-4xl text-balance text-4xl font-bold leading-[1.05] md:text-6xl"
        >
          Agentes que pensam. Fluxos que trabalham por você.
        </SplitReveal>

        <div className="mt-16 grid gap-10 lg:grid-cols-[1.3fr_1fr] lg:items-center">
          {/* grafo de agentes */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
            transition={{ duration: 1 }}
            className="glass relative aspect-[16/10] overflow-hidden rounded-2xl"
          >
            <svg viewBox="0 0 100 100" className="h-full w-full" preserveAspectRatio="none">
              {edges.map(([a, b], i) => (
                <motion.line
                  key={i}
                  x1={nodes[a].x}
                  y1={nodes[a].y}
                  x2={nodes[b].x}
                  y2={nodes[b].y}
                  stroke="#3b82f6"
                  strokeWidth={0.4}
                  initial={{ pathLength: 0, opacity: 0 }}
                  whileInView={{ pathLength: 1, opacity: 0.6 }}
                  viewport={{ once: true }}
                  transition={{ delay: 0.3 + i * 0.2, duration: 1 }}
                />
              ))}
            </svg>
            {nodes.map((n, i) => (
              <div
                key={n.label}
                className="absolute"
                style={{
                  left: `${n.x}%`,
                  top: `${n.y}%`,
                  transform: "translate(-50%, -50%)",
                }}
              >
                <motion.div
                  className="relative"
                  initial={{ opacity: 0, scale: 0 }}
                  whileInView={{ opacity: 1, scale: 1 }}
                  viewport={{ once: true }}
                  transition={{ delay: 0.2 + i * 0.15, type: "spring", stiffness: 200 }}
                >
                  <span className="absolute inset-0 animate-pulse-glow rounded-full bg-accent/40 blur-md" />
                  <span className="relative block whitespace-nowrap rounded-full border border-accent/40 bg-ink px-3 py-1.5 font-mono text-[10px] uppercase tracking-[1px] text-white">
                    {n.label}
                  </span>
                </motion.div>
              </div>
            ))}
          </motion.div>

          <div className="grid gap-4 sm:grid-cols-2">
            {features.map((f, i) => (
              <motion.div
                key={f.t}
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.1 }}
                whileHover={{ y: -6 }}
                className="glass rounded-xl p-5"
              >
                <h3 className="text-base font-semibold text-white">{f.t}</h3>
                <p className="mt-2 text-xs leading-relaxed text-white/50">{f.d}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
