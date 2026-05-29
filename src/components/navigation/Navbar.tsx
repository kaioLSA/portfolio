"use client";

import { useEffect, useState } from "react";
import { LogoIcon } from "@/components/svg/LogoIcon";
import { navConfig } from "@/config/site";
import { scrollToSection } from "@/lib/utils/scrollTo";

const linkCls =
  "font-mono text-[11px] tracking-[2px] uppercase text-white/60 hover:text-white transition-colors cursor-pointer bg-transparent border-none outline-none";

export function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [visible, setVisible] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 40);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    const t = setTimeout(() => setVisible(true), 600);
    return () => {
      window.removeEventListener("scroll", onScroll);
      clearTimeout(t);
    };
  }, []);

  const go = (target: string) => {
    setOpen(false);
    scrollToSection(target);
  };

  const allLinks = [...navConfig.left, ...navConfig.right, navConfig.cta];

  return (
    <>
      <nav
        className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
          scrolled
            ? "bg-black/90 backdrop-blur-xl py-3 border-b border-white/5"
            : "bg-transparent py-5"
        }`}
        style={{ opacity: visible ? 1 : 0, pointerEvents: visible ? undefined : "none" }}
      >
        <div className="max-w-shell mx-auto px-6">
          {/* Desktop */}
          <div className="hidden md:flex items-center justify-center gap-8">
            {navConfig.left.map((e) => (
              <button key={e.target} onClick={() => go(e.target)} className={linkCls}>
                {e.label}
              </button>
            ))}

            <button
              onClick={() => go("hero")}
              className="mx-4 bg-transparent border-none cursor-pointer text-white"
              aria-label="Kaio Laurindo"
            >
              <LogoIcon className="h-8 w-auto" />
            </button>

            {navConfig.right.map((e) => (
              <button key={e.target} onClick={() => go(e.target)} className={linkCls}>
                {e.label}
              </button>
            ))}

            <button
              onClick={() => go(navConfig.cta.target)}
              className="bg-accent text-white px-5 py-2 rounded font-mono text-[11px] tracking-[2px] uppercase hover:bg-accent-hover transition-colors cursor-pointer border-none"
            >
              {navConfig.cta.label}
            </button>
          </div>

          {/* Mobile */}
          <div className="md:hidden flex items-center justify-between">
            <button
              onClick={() => go("hero")}
              className="bg-transparent border-none cursor-pointer text-white"
              aria-label="Kaio Laurindo"
            >
              <LogoIcon className="h-6 w-auto" />
            </button>
            <button
              onClick={() => setOpen((v) => !v)}
              className="flex flex-col gap-1.5 p-1"
              aria-label="Menu"
            >
              <span className={`w-6 h-0.5 bg-white transition-all ${open ? "rotate-45 translate-y-2" : ""}`} />
              <span className={`w-6 h-0.5 bg-white transition-all ${open ? "opacity-0" : ""}`} />
              <span className={`w-6 h-0.5 bg-white transition-all ${open ? "-rotate-45 -translate-y-2" : ""}`} />
            </button>
          </div>
        </div>
      </nav>

      {/* Overlay */}
      <div
        className={`fixed inset-0 z-40 bg-black/60 backdrop-blur-sm transition-opacity duration-300 md:hidden ${
          open ? "opacity-100 pointer-events-auto" : "opacity-0 pointer-events-none"
        }`}
        onClick={() => setOpen(false)}
      />

      {/* Drawer */}
      <div
        className={`fixed top-0 right-0 bottom-0 z-40 w-[65%] max-w-[300px] bg-black/95 backdrop-blur-xl border-l border-white/10 flex flex-col pt-24 px-8 gap-6 transition-transform duration-300 ease-out md:hidden overscroll-none ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
      >
        {allLinks.map((e, t) => (
          <button
            key={e.target}
            onClick={() => go(e.target)}
            className="font-mono text-sm tracking-widest uppercase text-white/70 hover:text-white transition-all bg-transparent border-none cursor-pointer text-left"
            style={{
              transitionDelay: open ? `${t * 50}ms` : "0ms",
              opacity: open ? 1 : 0,
              transform: open ? "translateX(0)" : "translateX(20px)",
            }}
          >
            {e.label}
          </button>
        ))}
      </div>
    </>
  );
}
