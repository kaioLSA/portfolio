"use client";

import { motion } from "framer-motion";
import { ReactNode } from "react";
import { useMagnetic } from "@/hooks/useMagnetic";

export function MagneticButton({
  children,
  onClick,
  variant = "solid",
  className = "",
}: {
  children: ReactNode;
  onClick?: () => void;
  variant?: "solid" | "ghost";
  className?: string;
}) {
  const { ref, x, y, onMouseMove, onMouseLeave } = useMagnetic(0.35);

  const base =
    "relative inline-flex items-center gap-3 rounded-full px-8 py-4 font-mono text-[12px] uppercase tracking-[2px] transition-colors cursor-pointer";
  const styles =
    variant === "solid"
      ? "bg-accent text-white hover:bg-accent-hover glow-accent"
      : "border border-current text-current hover:bg-current/5";

  return (
    <motion.button
      ref={ref}
      onClick={onClick}
      onMouseMove={onMouseMove}
      onMouseLeave={onMouseLeave}
      style={{ x, y }}
      className={`${base} ${styles} ${className}`}
    >
      {children}
    </motion.button>
  );
}
