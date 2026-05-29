"use client";

import { motion } from "framer-motion";
import { stats } from "@/data/content";
import { Counter } from "@/components/ui/Counter";

export function Stats() {
  return (
    <section className="relative overflow-hidden bg-ink py-24">
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-accent/5 via-transparent to-accent/5" />
      <div className="relative mx-auto max-w-shell px-6">
        <div className="grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-white/10 md:grid-cols-4">
          {stats.map((s, i) => (
            <motion.div
              key={s.label}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1 }}
              className="bg-white/[0.02] px-6 py-12 text-center"
            >
              <div className="text-5xl font-extrabold tracking-tight text-white md:text-6xl">
                <Counter value={s.value} suffix={s.suffix} />
              </div>
              <p className="mt-3 font-mono text-[10px] uppercase tracking-[2px] text-white/40">
                {s.label}
              </p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
