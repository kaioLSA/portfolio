"use client";

import { useRef } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";

const SHARDS = [
  "167,0 0,126 0,271 167,166",
  "510,0 338,0 196,150 196,329",
  "167,200 0,305 0,472 40,497 167,360",
  "290,271 197,370 251,452 267,467 501,575",
  "167,403 66,512 165,575 167,575",
];

// profundidade relativa de cada caco (parallax)
const DEPTH = [22, 40, 16, 34, 12];

export function AnimatedLogo({ className = "" }: { className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const mx = useMotionValue(0);
  const my = useMotionValue(0);
  const sx = useSpring(mx, { stiffness: 80, damping: 18, mass: 0.6 });
  const sy = useSpring(my, { stiffness: 80, damping: 18, mass: 0.6 });

  const handleMove = (e: React.MouseEvent) => {
    const el = ref.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    mx.set((e.clientX - (r.left + r.width / 2)) / (r.width / 2));
    my.set((e.clientY - (r.top + r.height / 2)) / (r.height / 2));
  };

  const reset = () => {
    mx.set(0);
    my.set(0);
  };

  return (
    <div
      ref={ref}
      onMouseMove={handleMove}
      onMouseLeave={reset}
      className={className}
      style={{ perspective: 1200 }}
    >
      <motion.svg
        viewBox="0 0 510 576"
        className="h-full w-full overflow-visible"
        initial="hidden"
        animate="visible"
      >
        <defs>
          <linearGradient id="kgrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="60%" stopColor="#e6e6e6" />
            <stop offset="100%" stopColor="#3b82f6" />
          </linearGradient>
          <filter id="kglow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="14" result="b" />
            <feMerge>
              <feMergeNode in="b" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {/* halo pulsante */}
        <motion.g
          filter="url(#kglow)"
          opacity={0.5}
          animate={{ opacity: [0.25, 0.6, 0.25] }}
          transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
        >
          {SHARDS.map((p, i) => (
            <polygon key={`g-${i}`} points={p} fill="#3b82f6" />
          ))}
        </motion.g>

        {SHARDS.map((points, i) => {
          const px = useTransform(sx, [-1, 1], [-DEPTH[i], DEPTH[i]]);
          const py = useTransform(sy, [-1, 1], [-DEPTH[i], DEPTH[i]]);
          return (
            <motion.polygon
              key={i}
              points={points}
              fill={i === 3 ? "url(#kgrad)" : "#ffffff"}
              style={{ x: px, y: py }}
              variants={{
                hidden: {
                  opacity: 0,
                  scale: 0.4,
                  filter: "blur(18px)",
                  rotate: i % 2 ? -12 : 12,
                },
                visible: {
                  opacity: 1,
                  scale: 1,
                  filter: "blur(0px)",
                  rotate: 0,
                  transition: {
                    delay: 0.2 + i * 0.14,
                    duration: 1.1,
                    ease: [0.16, 1, 0.3, 1],
                  },
                },
              }}
            />
          );
        })}
      </motion.svg>
    </div>
  );
}
