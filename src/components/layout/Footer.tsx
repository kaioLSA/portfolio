"use client";

import { FullLogo } from "@/components/svg/FullLogo";
import { siteConfig } from "@/config/site";
import { scrollToSection } from "@/lib/utils/scrollTo";

export function Footer() {
  const year = new Date().getFullYear();
  return (
    <footer className="relative border-t border-white/10 bg-black py-16">
      <div className="mx-auto max-w-shell px-6">
        <div className="flex flex-col items-center gap-8 md:flex-row md:justify-between">
          <button
            onClick={() => scrollToSection("hero")}
            className="text-white"
            aria-label="Topo"
          >
            <FullLogo className="h-12 w-auto md:h-14" />
          </button>

          <div className="flex flex-wrap items-center justify-center gap-6 font-mono text-[11px] uppercase tracking-[2px] text-white/40">
            <a href={siteConfig.socials.github} className="hover:text-white">
              GitHub
            </a>
            <a href={siteConfig.socials.linkedin} className="hover:text-white">
              LinkedIn
            </a>
            <a href={`mailto:${siteConfig.email}`} className="hover:text-white">
              Email
            </a>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-center justify-between gap-3 border-t border-white/5 pt-8 text-center font-mono text-[10px] uppercase tracking-[2px] text-white/30 md:flex-row md:text-left">
          <span>© {year} {siteConfig.name} — Cyber Security</span>
          <span>{siteConfig.location}</span>
        </div>
      </div>
    </footer>
  );
}
