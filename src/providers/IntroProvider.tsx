"use client";

import {
  createContext,
  useCallback,
  useContext,
  useRef,
  useState,
  type RefObject,
} from "react";
import { Intro } from "@/components/intro/Intro";

type IntroContextValue = {
  /** Anexe ao container da logo do herói — é o alvo do FLIP de entrada. */
  heroLogoRef: RefObject<HTMLDivElement | null>;
  /** Vira `true` quando a cortina sobe; use para revelar o conteúdo do herói. */
  introDone: boolean;
};

const IntroContext = createContext<IntroContextValue | null>(null);

export function useIntro(): IntroContextValue {
  const ctx = useContext(IntroContext);
  if (!ctx) throw new Error("useIntro deve ser usado dentro de <IntroProvider>");
  return ctx;
}

export function IntroProvider({ children }: { children: React.ReactNode }) {
  const heroLogoRef = useRef<HTMLDivElement>(null);
  const [introDone, setIntroDone] = useState(false);

  const handleDone = useCallback(() => setIntroDone(true), []);

  return (
    <IntroContext.Provider value={{ heroLogoRef, introDone }}>
      {children}
      <Intro heroLogoRef={heroLogoRef} onDone={handleDone} />
    </IntroContext.Provider>
  );
}
