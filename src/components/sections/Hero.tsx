"use client";

import { motion, useScroll, useTransform, type Variants } from "framer-motion";
import { useRef } from "react";
import { AnimatedLogo } from "@/components/svg/AnimatedLogo";
import { Particles } from "@/components/backgrounds/Particles";
import { siteConfig } from "@/config/site";
import { scrollToSection } from "@/lib/utils/scrollTo";
import { useIntro } from "@/providers/IntroProvider";

const title = "KAIO LAURINDO";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

const container: Variants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.12, delayChildren: 0.15 } },
};
const item: Variants = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.8, ease: EASE } },
};
const titleGroup: Variants = {
  hidden: {},
  // espaça as palavras (≈ nº de letras de "KAIO" × stagger das letras) p/ a
  // animação fluir contínua de uma palavra para a outra
  show: { transition: { staggerChildren: 0.14 } },
};
const wordGroup: Variants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.035 } },
};
const letter: Variants = {
  hidden: { opacity: 0, y: 120, rotateX: -90, filter: "blur(14px)" },
  show: {
    opacity: 1,
    y: 0,
    rotateX: 0,
    filter: "blur(0px)",
    transition: { duration: 1, ease: EASE },
  },
};

export function Hero() {
  const ref = useRef<HTMLElement>(null);
  const { heroLogoRef, introDone } = useIntro();
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start start", "end start"],
  });
  const y = useTransform(scrollYProgress, [0, 1], [0, 240]);
  const opacity = useTransform(scrollYProgress, [0, 0.7], [1, 0]);
  const scale = useTransform(scrollYProgress, [0, 1], [1, 1.15]);

  return (
    <section
      ref={ref}
      id="hero"
      className="relative flex min-h-[100svh] items-center justify-center overflow-hidden bg-ink"
    >
      {/* camadas de fundo */}
      <div className="absolute inset-0 tech-grid animate-grid-flow opacity-60" />
      <Particles density={64} />
      <div className="pointer-events-none absolute left-1/2 top-1/3 h-[600px] w-[600px] -translate-x-1/2 rounded-full bg-accent/20 blur-[140px]" />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-ink/0 via-ink/0 to-ink" />

      <motion.div
        style={{ y, opacity, scale }}
        variants={container}
        initial="hidden"
        animate={introDone ? "show" : "hidden"}
        className="relative z-10 flex flex-col items-center px-6 text-center"
      >
        {/* logo animada — alvo do FLIP do Intro (revelada via GSAP) */}
        <div
          ref={heroLogoRef}
          data-hero-logo
          className="mb-10 h-28 w-28 animate-float opacity-0 md:h-36 md:w-36"
        >
          <AnimatedLogo className="h-full w-full" />
        </div>

        <motion.span
          variants={item}
          className="mb-6 font-mono text-[11px] uppercase tracking-[5px] text-accent"
        >
          {siteConfig.role}
        </motion.span>

        {/* tipografia cinetica gigante — mobile: 2 linhas (Kaio / Laurindo); desktop: 1 linha */}
        <motion.h1
          variants={titleGroup}
          className="flex flex-col items-center text-[12.5vw] font-extrabold leading-[0.85] tracking-tight md:flex-row md:items-baseline md:justify-center md:gap-x-[0.22em] md:text-[8.5vw]"
        >
          {title.split(" ").map((word, wi) => (
            <motion.span
              key={wi}
              variants={wordGroup}
              className="inline-block whitespace-nowrap"
            >
              {[...word].map((c, ci) => (
                <motion.span
                  key={ci}
                  className="inline-block"
                  variants={letter}
                  style={{ transformPerspective: 800 }}
                >
                  {c}
                </motion.span>
              ))}
            </motion.span>
          ))}
        </motion.h1>

        <motion.p
          variants={item}
          className="mt-8 max-w-xl text-balance text-base text-white/55 md:text-lg"
        >
          Engenharia de software com foco em{" "}
          <span className="text-white">Cyber Security</span>, automações e{" "}
          <span className="text-white">agentes de IA</span>. Segurança ofensiva e
          defensiva, dados e sistemas inteligentes.
        </motion.p>

        <motion.div
          variants={item}
          className="mt-10 flex flex-wrap items-center justify-center gap-4"
        >
          <button
            onClick={() => scrollToSection("projetos")}
            className="rounded-full bg-accent px-8 py-4 font-mono text-[12px] uppercase tracking-[2px] text-white transition-colors hover:bg-accent-hover glow-accent"
          >
            Ver Projetos
          </button>
          <button
            onClick={() => scrollToSection("contato")}
            className="rounded-full border border-white/20 px-8 py-4 font-mono text-[12px] uppercase tracking-[2px] text-white transition-colors hover:bg-white/5"
          >
            Fale Comigo
          </button>
        </motion.div>
      </motion.div>

      {/* scroll indicator */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: introDone ? 1 : 0 }}
        transition={{ delay: introDone ? 0.8 : 0, duration: 0.8 }}
        className="absolute bottom-8 left-1/2 z-10 -translate-x-1/2"
      >
        <div className="flex h-10 w-6 items-start justify-center rounded-full border border-white/20 p-1.5">
          <motion.span
            className="h-2 w-1 rounded-full bg-accent"
            animate={{ y: [0, 12, 0] }}
            transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
          />
        </div>
      </motion.div>
    </section>
  );
}
