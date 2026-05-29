"use client";

import { motion } from "framer-motion";

/**
 * Símbolo "K" oficial do Kaio — 5 polígonos independentes.
 * Recortado do SVG original (viewBox da logo completa era 1850x576).
 * Aqui usamos só a região do símbolo: 0 0 510 576.
 */

const SHARDS = [
  "167,0 0,126 0,271 167,166",
  "510,0 338,0 196,150 196,329",
  "167,200 0,305 0,472 40,497 167,360",
  "290,271 197,370 251,452 267,467 501,575",
  "167,403 66,512 165,575 167,575",
];

export function LogoIcon({ className = "" }: { className?: string }) {
  return (
    <motion.svg
      viewBox="0 0 510 576"
      className={className}
      initial="rest"
      whileHover="hover"
      animate="idle"
      role="img"
      aria-label="Kaio Laurindo"
    >
      {SHARDS.map((points, i) => (
        <motion.polygon
          key={i}
          points={points}
          fill="currentColor"
          variants={{
            rest: { opacity: 1, x: 0, y: 0 },
            idle: {
              y: [0, i % 2 === 0 ? -2.5 : 2.5, 0],
              transition: {
                duration: 3 + i * 0.35,
                repeat: Infinity,
                ease: "easeInOut",
              },
            },
            hover: {
              x: i % 2 === 0 ? -6 : 6,
              y: i < 2 ? -5 : 5,
              transition: { type: "spring", stiffness: 260, damping: 16 },
            },
          }}
          style={{ transformOrigin: "center" }}
        />
      ))}
    </motion.svg>
  );
}
