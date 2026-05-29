# Kaio Laurindo — Portfólio Cyber Security & IA

Portfólio cinematográfico construído a partir da logo oficial (símbolo "K" de 5 polígonos animados) e do currículo profissional. Estética inspirada em Apple, Vercel, Linear e Stripe — preto/branco com acento azul, glassmorphism, motion design avançado.

## Stack

- **Next.js 15** (App Router) + **React 19** + **TypeScript**
- **TailwindCSS** — paleta preto/branco + acento `#3b82f6`
- **GSAP + ScrollTrigger** — reveals, timeline, scanline
- **Framer Motion** — parallax, mouse-reactive, stagger, layout
- **Lenis** — smooth scroll
- **SplitType** — tipografia cinética (chars/words/lines com blur + perspective)
- Fontes: **Inter** + **Geist Mono** (idênticas à navbar de referência)

## Rodar

```bash
npm install
npm run dev      # http://localhost:3000
npm run build    # build de produção
```

## Identidade visual a partir da logo

- `components/svg/LogoIcon.tsx` — símbolo "K" recortado (viewBox 0 0 510 576), 5 polígonos com float idle + reação no hover. Usado **centralizado na navbar** (sem título/subtítulo, só o ícone).
- `components/svg/AnimatedLogo.tsx` — versão hero: cacos com reveal em stagger (scale + blur + rotate), parallax 3D reativo ao mouse por profundidade, halo pulsante e gradiente branco→azul.

## Navbar

Réplica fiel de `kaiolsa.github.io/sia`: fixa no topo (transparente → `bg-black/90 backdrop-blur-xl` ao scrollar), links `font-mono` à esquerda/direita, ícone K no centro, CTA azul, drawer mobile com hambúrguer animado.

## Estrutura

```
src/
├── app/            layout, page, loading, error, globals.css
├── components/
│   ├── svg/        LogoIcon, AnimatedLogo
│   ├── navigation/ Navbar
│   ├── sections/   Hero, About, Stack, CyberSecurity, AIautomation,
│   │               Experience, Stats, Certifications, Projects, Contact
│   ├── typography/ SplitReveal
│   ├── animations/ Reveal
│   ├── backgrounds/Particles (canvas)
│   ├── buttons/    MagneticButton
│   ├── ui/         Counter, SectionLabel
│   └── layout/     Footer
├── hooks/          useGsapContext, useMagnetic
├── providers/      SmoothScrollProvider (Lenis + GSAP ticker)
├── data/           content.ts (stack, skills, experiências, certs, projetos)
├── config/         site.ts (config + navegação)
└── lib/utils/      scrollTo
```

## Seções (com alternância cinematográfica de fundo)

Hero (dark + partículas) → Sobre (claro) → Stack (gradiente blend) → Cyber Security (dark SOC/terminal) → IA & Automação (grafo de agentes) → Trajetória (claro, timeline) → Stats (dark, counters) → Certificações (glass) → Projetos (claro) → Contato (dark glow) → Footer.
