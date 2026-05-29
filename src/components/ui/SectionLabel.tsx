"use client";

import { motion } from "framer-motion";

export function SectionLabel({
  index,
  children,
  dark = false,
}: {
  index: string;
  children: string;
  dark?: boolean;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      whileInView={{ opacity: 1, x: 0 }}
      viewport={{ once: true }}
      transition={{ duration: 0.7 }}
      className="mb-6 flex items-center gap-3 font-mono text-[11px] uppercase tracking-[3px]"
    >
      <span className="text-accent">{index}</span>
      <span className={`h-px w-10 ${dark ? "bg-black/20" : "bg-white/20"}`} />
      <span className={dark ? "text-black/50" : "text-white/50"}>{children}</span>
    </motion.div>
  );
}
