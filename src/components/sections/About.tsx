"use client";

import { motion } from "framer-motion";
import { SplitReveal } from "@/components/typography/SplitReveal";
import { SectionLabel } from "@/components/ui/SectionLabel";
import { Reveal } from "@/components/animations/Reveal";

export function About() {
  return (
    <section
      id="sobre"
      className="relative overflow-hidden bg-paper py-32 text-ink md:py-44"
    >
      <div className="absolute inset-0 tech-grid-dark opacity-50" />
      <div className="pointer-events-none absolute -right-40 top-1/4 h-[400px] w-[400px] rounded-full bg-accent/10 blur-[120px]" />

      <div className="relative mx-auto max-w-shell px-6">
        <SectionLabel index="01" dark>
          SOBRE MIM
        </SectionLabel>

        <SplitReveal
          as="h2"
          mode="chars"
          className="max-w-4xl text-balance text-4xl font-bold leading-[1.05] tracking-tight md:text-6xl"
        >
          Construo segurança e inteligência — do código ofensivo à defesa em tempo real.
        </SplitReveal>

        <div className="mt-16 grid gap-12 md:grid-cols-[1.2fr_1fr]">
          <Reveal>
            <p className="text-lg leading-relaxed text-black/60">
              Sou Analista de Cibersegurança com base sólida em segurança ofensiva e
              defensiva. Atuo de forma técnica, conectando{" "}
              <span className="text-ink">SOC, pentest, automações</span> e{" "}
              <span className="text-ink">agentes de IA</span> para resolver problemas
              reais de segurança e engenharia.
            </p>
            <p className="mt-6 text-lg leading-relaxed text-black/60">
              Minha programação é fortemente voltada para segurança, com TypeScript e
              Python na linha de frente, fluxos automatizados e IA aplicada para
              transformar dados em decisão.
            </p>
          </Reveal>

          <Reveal delay={0.15}>
            <div className="space-y-px overflow-hidden rounded-2xl border border-black/10 bg-white/40 backdrop-blur">
              {[
                ["Localização", "Osasco — SP, Brasil"],
                ["Formação", "Cyber Security — FIAP"],
                ["Foco", "Red & Blue Team · IA"],
                ["Idioma", "Português · Inglês"],
              ].map(([k, v], i) => (
                <motion.div
                  key={k}
                  initial={{ opacity: 0, x: 20 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: i * 0.08 }}
                  className="flex items-center justify-between px-6 py-5"
                >
                  <span className="font-mono text-[11px] uppercase tracking-[2px] text-black/40">
                    {k}
                  </span>
                  <span className="text-sm font-medium">{v}</span>
                </motion.div>
              ))}
            </div>
          </Reveal>
        </div>
      </div>
    </section>
  );
}
