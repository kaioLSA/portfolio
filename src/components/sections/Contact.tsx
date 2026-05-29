"use client";

import { motion } from "framer-motion";
import { AnimatedLogo } from "@/components/svg/AnimatedLogo";
import { siteConfig } from "@/config/site";
import { SplitReveal } from "@/components/typography/SplitReveal";

export function Contact() {
  return (
    <section
      id="contato"
      className="relative flex min-h-[90svh] items-center overflow-hidden bg-ink py-32"
    >
      <div className="absolute inset-0 tech-grid opacity-30" />
      <div className="pointer-events-none absolute left-1/2 top-1/2 h-[600px] w-[600px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent/15 blur-[160px]" />

      <div className="relative mx-auto w-full max-w-shell px-6 text-center">
        <motion.div
          className="mx-auto mb-10 h-20 w-20 animate-float"
          initial={{ opacity: 0, scale: 0.6 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 1 }}
        >
          <AnimatedLogo className="h-full w-full" />
        </motion.div>

        <span className="font-mono text-[11px] uppercase tracking-[4px] text-accent">
          Vamos construir algo seguro
        </span>

        <SplitReveal
          as="h2"
          mode="chars"
          className="mx-auto mt-6 max-w-4xl text-balance text-5xl font-extrabold leading-[0.95] tracking-tight md:text-7xl"
        >
          Pronto para o próximo desafio.
        </SplitReveal>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ delay: 0.3 }}
          className="mt-12 flex flex-wrap items-center justify-center gap-4"
        >
          <a
            href={`mailto:${siteConfig.email}`}
            className="rounded-full bg-accent px-8 py-4 font-mono text-[12px] uppercase tracking-[2px] text-white transition-colors hover:bg-accent-hover glow-accent"
          >
            {siteConfig.email}
          </a>
          <a
            href={`tel:${siteConfig.phone.replace(/\D/g, "")}`}
            className="rounded-full border border-white/20 px-8 py-4 font-mono text-[12px] uppercase tracking-[2px] text-white transition-colors hover:bg-white/5"
          >
            {siteConfig.phone}
          </a>
        </motion.div>
      </div>
    </section>
  );
}
