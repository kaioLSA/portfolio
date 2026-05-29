"use client";

import { useRef, useEffect, ElementType } from "react";
import SplitType from "split-type";
import { gsap, ScrollTrigger } from "@/hooks/useGsapContext";

type Mode = "chars" | "words" | "lines";

interface Props {
  children: string;
  as?: ElementType;
  className?: string;
  mode?: Mode;
  /** blur reveal cinematográfico com profundidade */
  stagger?: number;
  delay?: number;
  duration?: number;
  start?: string;
}

export function SplitReveal({
  children,
  as: Tag = "span",
  className = "",
  mode = "chars",
  stagger = 0.025,
  delay = 0,
  duration = 1,
  start = "top 85%",
}: Props) {
  const ref = useRef<HTMLElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    const split = new SplitType(el, {
      types: mode === "chars" ? ["lines", "words", "chars"] : [mode],
    });

    const targets =
      mode === "chars" ? split.chars : mode === "words" ? split.words : split.lines;
    if (!targets) return;

    gsap.set(targets, {
      yPercent: 120,
      opacity: 0,
      filter: "blur(12px)",
      rotateX: -55,
    });

    const tween = gsap.to(targets, {
      yPercent: 0,
      opacity: 1,
      filter: "blur(0px)",
      rotateX: 0,
      duration,
      delay,
      ease: "power4.out",
      stagger,
      scrollTrigger: {
        trigger: el,
        start,
        once: true,
      },
    });

    return () => {
      tween.scrollTrigger?.kill();
      tween.kill();
      split.revert();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [children]);

  return (
    <Tag
      ref={ref}
      className={className}
      style={{ perspective: 800, display: "block" }}
    >
      {children}
    </Tag>
  );
}
