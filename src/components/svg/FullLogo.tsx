"use client";

import { motion } from "framer-motion";

const SHARDS = [
  "167,0 0,126 0,271 167,166",
  "510,0 338,0 196,150 196,329",
  "167,200 0,305 0,472 40,497 167,360",
  "290,271 197,370 251,452 267,467 501,575",
  "167,403 66,512 165,575 167,575",
];

/** Logo oficial completa: símbolo "K" + "Kaio Laurindo" + "CYBER SECURITY". */
export function FullLogo({ className = "" }: { className?: string }) {
  return (
    <motion.svg
      viewBox="0 0 1850 576"
      className={className}
      fontFamily="Arial, Helvetica, sans-serif"
      initial="rest"
      whileHover="hover"
      animate="idle"
      role="img"
      aria-label="Kaio Laurindo — Cyber Security"
    >
      <g fill="#ffffff">
        {SHARDS.map((points, i) => (
          <motion.polygon
            key={i}
            points={points}
            variants={{
              rest: { y: 0 },
              idle: {
                y: [0, i % 2 === 0 ? -3 : 3, 0],
                transition: {
                  duration: 3 + i * 0.35,
                  repeat: Infinity,
                  ease: "easeInOut",
                },
              },
              hover: {
                x: i % 2 === 0 ? -8 : 8,
                transition: { type: "spring", stiffness: 240, damping: 16 },
              },
            }}
          />
        ))}
      </g>
      <text x="570" y="342" fontSize="202" fill="#ffffff">
        Kaio Laurindo
      </text>
      <text x="583" y="450" fontSize="73" letterSpacing="44" fill="#ffffff">
        CYBER SECURITY
      </text>
    </motion.svg>
  );
}
