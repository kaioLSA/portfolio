"use client";

import { useEffect, useRef } from "react";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

if (typeof window !== "undefined") {
  gsap.registerPlugin(ScrollTrigger);
}

/**
 * Cria um gsap.context com escopo no elemento retornado.
 * Limpa automaticamente animações e ScrollTriggers no unmount.
 */
export function useGsapContext<T extends HTMLElement = HTMLDivElement>(
  setup: (ctx: { self: T }) => void,
  deps: unknown[] = []
) {
  const scope = useRef<T>(null);

  useEffect(() => {
    if (!scope.current) return;
    const el = scope.current;
    const ctx = gsap.context(() => setup({ self: el }), el);
    return () => ctx.revert();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return scope;
}

export { gsap, ScrollTrigger };
