"use client";

import { motion } from "framer-motion";
import { stack } from "@/data/content";
import { SectionLabel } from "@/components/ui/SectionLabel";
import { SplitReveal } from "@/components/typography/SplitReveal";

export function Stack() {
  return (
    <section
      id="stack"
      className="relative overflow-hidden bg-gradient-to-b from-paper via-[#1a1a1a] to-ink py-32 md:py-44"
    >
      <div className="relative mx-auto max-w-shell px-6">
        <div className="mb-16 text-white">
          <SectionLabel index="02">MINHA STACK</SectionLabel>
          <SplitReveal
            as="h2"
            mode="words"
            className="max-w-3xl text-balance text-4xl font-bold leading-[1.05] md:text-6xl"
          >
            As ferramentas que uso para atacar, defender e automatizar.
          </SplitReveal>
        </div>

        <div className="grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-white/10 md:grid-cols-3 lg:grid-cols-5">
          {stack.map((t, i) => (
            <motion.div
              key={t.name}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: (i % 5) * 0.06, duration: 0.6 }}
              whileHover={{ y: -6 }}
              className="group relative flex flex-col gap-3 bg-white/[0.02] p-6 transition-colors hover:bg-accent/10"
            >
              <span className="font-mono text-[10px] uppercase tracking-[2px] text-accent">
                {t.group}
              </span>
              <span className="text-lg font-semibold text-white">{t.name}</span>
              <span className="text-xs text-white/40">{t.level}</span>
              <div className="absolute inset-x-0 bottom-0 h-px scale-x-0 bg-accent transition-transform duration-500 group-hover:scale-x-100" />
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
