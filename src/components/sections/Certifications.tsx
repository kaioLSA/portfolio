"use client";

import { motion } from "framer-motion";
import { certifications } from "@/data/content";
import { SectionLabel } from "@/components/ui/SectionLabel";
import { SplitReveal } from "@/components/typography/SplitReveal";

export function Certifications() {
  return (
    <section className="relative overflow-hidden bg-ink py-32 md:py-40">
      <div className="absolute inset-0 tech-grid opacity-30" />
      <div className="relative mx-auto max-w-shell px-6">
        <SectionLabel index="06">CERTIFICAÇÕES</SectionLabel>
        <SplitReveal
          as="h2"
          mode="words"
          className="max-w-3xl text-balance text-4xl font-bold leading-[1.05] md:text-5xl"
        >
          Trilhas que comprovam ofensiva, defensiva e dados.
        </SplitReveal>

        <div className="mt-14 flex flex-wrap gap-3">
          {certifications.map((c, i) => (
            <motion.span
              key={c}
              initial={{ opacity: 0, scale: 0.9, filter: "blur(8px)" }}
              whileInView={{ opacity: 1, scale: 1, filter: "blur(0px)" }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.07, duration: 0.5 }}
              whileHover={{ y: -4, borderColor: "rgba(59,130,246,0.6)" }}
              className="glass rounded-full px-5 py-3 font-mono text-[11px] uppercase tracking-[1px] text-white/70"
            >
              {c}
            </motion.span>
          ))}
        </div>
      </div>
    </section>
  );
}
