"use client";

import { motion, useScroll, useTransform } from "framer-motion";
import { useRef } from "react";
import { experiences } from "@/data/content";
import { SectionLabel } from "@/components/ui/SectionLabel";
import { SplitReveal } from "@/components/typography/SplitReveal";

export function Experience() {
  const ref = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start center", "end center"],
  });
  const scaleY = useTransform(scrollYProgress, [0, 1], [0, 1]);

  return (
    <section
      id="experiencia"
      className="relative overflow-hidden bg-paper py-32 text-ink md:py-44"
    >
      <div className="absolute inset-0 tech-grid-dark opacity-40" />
      <div className="relative mx-auto max-w-shell px-6">
        <SectionLabel index="05" dark>
          TRAJETÓRIA
        </SectionLabel>
        <SplitReveal
          as="h2"
          mode="chars"
          className="max-w-3xl text-balance text-4xl font-bold leading-[1.05] md:text-6xl"
        >
          Formação e experiência construindo segurança.
        </SplitReveal>

        <div ref={ref} className="relative mt-16 pl-8 md:pl-0">
          {/* linha central */}
          <div className="absolute left-0 top-0 h-full w-px bg-black/10 md:left-1/2">
            <motion.div
              style={{ scaleY }}
              className="h-full w-full origin-top bg-accent"
            />
          </div>

          <div className="space-y-12">
            {experiences.map((e, i) => (
              <motion.div
                key={e.role}
                initial={{ opacity: 0, y: 40 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: "-100px" }}
                transition={{ duration: 0.7 }}
                className={`relative md:w-1/2 ${
                  i % 2 === 0 ? "md:pr-12" : "md:ml-auto md:pl-12"
                }`}
              >
                {/* mobile: a bolinha fica na linha (gutter pl-8=32px + metade da
                    bolinha 6px → -37.5px); desktop: centralizada na linha central */}
                <span
                  className={`absolute top-1.5 h-3 w-3 -translate-x-[37.5px] rounded-full border-2 border-accent bg-paper md:-translate-x-1/2 ${
                    i % 2 === 0 ? "left-0 md:left-full" : "left-0 md:left-0"
                  }`}
                />
                <span className="font-mono text-[11px] uppercase tracking-[2px] text-accent">
                  {e.period}
                </span>
                <h3 className="mt-2 text-2xl font-bold">{e.role}</h3>
                <p className="text-sm font-medium text-black/50">{e.org}</p>
                <p className="mt-3 text-sm leading-relaxed text-black/55">{e.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
