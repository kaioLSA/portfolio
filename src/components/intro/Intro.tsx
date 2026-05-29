"use client";

import { useEffect, useRef, type RefObject } from "react";
import { gsap } from "gsap";

/** Mesmos 5 cacos do símbolo "K" (viewBox 0 0 510 576) — idêntico ao AnimatedLogo. */
const SHARDS = [
  "167,0 0,126 0,271 167,166",
  "510,0 338,0 196,150 196,329",
  "167,200 0,305 0,472 40,497 167,360",
  "290,271 197,370 251,452 267,467 501,575",
  "167,403 66,512 165,575 167,575",
];

/** De onde cada caco entra voando (em unidades do viewBox). */
const FLY = [
  { x: -170, y: -130, rotation: -100 },
  { x: 150, y: -180, rotation: 95 },
  { x: -160, y: 120, rotation: 90 },
  { x: 190, y: 160, rotation: -100 },
  { x: -110, y: 200, rotation: 70 },
];

// pivô comum (centro visual do "K") para o giro de entrada e o "pop"
const SVG_ORIGIN = "200 290";

export function Intro({
  heroLogoRef,
  onDone,
}: {
  heroLogoRef: RefObject<HTMLDivElement | null>;
  onDone: () => void;
}) {
  const rootRef = useRef<HTMLDivElement>(null);
  const bgRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const shardRefs = useRef<(SVGPolygonElement | null)[]>([]);
  const wordRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // flag local à montagem (não persiste em hot-reload) — evita concluir 2x
    let finished = false;

    const revealHero = () => {
      const hero = heroLogoRef.current;
      if (hero) hero.style.opacity = "1";
    };

    const finish = () => {
      if (finished) return;
      finished = true;
      if (rootRef.current) rootRef.current.style.display = "none";
      onDone();
    };

    // Acessibilidade: sem animação → revela tudo na hora.
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      revealHero();
      finish();
      return;
    }

    // Rede de segurança: nunca deixar a página presa atrás da cortina.
    const fallback = window.setTimeout(() => {
      revealHero();
      finish();
    }, 7000);

    const ctx = gsap.context(() => {
      const shards = shardRefs.current.filter(Boolean) as SVGPolygonElement[];

      // estado inicial: espalhado, girado, pequeno e invisível
      shards.forEach((el, i) => {
        gsap.set(el, {
          opacity: 0,
          scale: 0.3,
          svgOrigin: SVG_ORIGIN,
          ...FLY[i],
        });
      });
      gsap.set(wordRef.current, { opacity: 0, y: 14 });

      const tl = gsap.timeline({
        defaults: { ease: "power3.out" },
        onComplete: () => {
          // ===== FLIP: leva o "K" do splash até a logo real do herói =====
          const hero = heroLogoRef.current;
          const svg = svgRef.current;
          if (!hero || !svg) {
            window.clearTimeout(fallback);
            revealHero();
            finish();
            return;
          }
          const h = hero.getBoundingClientRect();
          const s = svg.getBoundingClientRect();
          const dx = h.left + h.width / 2 - (s.left + s.width / 2);
          const dy = h.top + h.height / 2 - (s.top + s.height / 2);
          const scale = h.width / s.width;

          const flip = gsap.timeline({
            onComplete: () => {
              window.clearTimeout(fallback);
              finish();
            },
          });
          flip
            .to(wordRef.current, { opacity: 0, duration: 0.3, ease: "power2.in" }, 0)
            .to(svg, { x: dx, y: dy, scale, duration: 0.8, ease: "power3.inOut" }, 0)
            .to(bgRef.current, { opacity: 0, duration: 0.5, ease: "power2.inOut" }, "-=0.4")
            .call(revealHero, undefined, "-=0.15")
            .to(svg, { opacity: 0, duration: 0.3, ease: "power2.in" }, "-=0.15");
        },
      });

      // 1) cacos voam para o lugar, em sequência
      shards.forEach((el, i) => {
        tl.to(
          el,
          {
            opacity: 1,
            x: 0,
            y: 0,
            rotation: 0,
            scale: 1,
            duration: 0.6,
            ease: "back.out(1.4)",
          },
          0.15 * i
        );
      });

      // 2) "pop" do conjunto montado
      tl.to(shards, { scale: 1.08, duration: 0.25, ease: "power2.out" }, ">-0.1").to(
        shards,
        { scale: 1, duration: 0.3, ease: "power2.inOut" }
      );

      // 3) assinatura aparece
      tl.to(wordRef.current, { opacity: 1, y: 0, duration: 0.6, ease: "power3.out" }, ">-0.15");

      // 4) respiro antes do FLIP
      tl.to({}, { duration: 0.7 });
    }, rootRef);

    return () => {
      window.clearTimeout(fallback);
      ctx.revert();
    };
  }, [heroLogoRef, onDone]);

  return (
    <div
      ref={rootRef}
      className="fixed inset-0 z-[110] flex items-center justify-center"
      aria-hidden
    >
      <div ref={bgRef} className="absolute inset-0 bg-black" />
      <div className="relative z-10 flex flex-col items-center">
        <svg
          ref={svgRef}
          viewBox="0 0 510 576"
          className="h-auto w-[140px] overflow-visible sm:w-[170px]"
        >
          {SHARDS.map((points, i) => (
            <polygon
              key={i}
              ref={(el) => {
                shardRefs.current[i] = el;
              }}
              points={points}
              fill="#ffffff"
              style={{ opacity: 0 }}
            />
          ))}
        </svg>

        <div ref={wordRef} className="mt-8 flex flex-col items-center" style={{ opacity: 0 }}>
          <span className="text-2xl font-extrabold tracking-tight text-white sm:text-3xl">
            Kaio Laurindo
          </span>
          <span className="mt-2 font-mono text-[10px] uppercase tracking-[6px] text-white/55">
            Cyber Security
          </span>
        </div>
      </div>
    </div>
  );
}
