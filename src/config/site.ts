export const siteConfig = {
  name: "Kaio Laurindo",
  role: "Cyber Security · IA · Automação",
  title: "Kaio Laurindo — Cyber Security & AI Engineer",
  description:
    "Portfólio de Kaio Laurindo — Analista de Cibersegurança, especialista em segurança ofensiva e defensiva, automações e agentes de IA.",
  url: "https://kaiolaurindo.dev",
  email: "kaiolaurindo12@gmail.com",
  phone: "+55 (11) 91475-9626",
  location: "Osasco — SP, Brasil",
  socials: {
    github: "https://github.com/kaiolsa",
    linkedin: "https://linkedin.com/in/kaiolaurindo",
  },
} as const;

export const navConfig = {
  left: [
    { label: "Sobre", target: "sobre" },
    { label: "Stack", target: "stack" },
    { label: "Cyber", target: "cyber" },
  ],
  right: [
    { label: "IA", target: "ia" },
    { label: "Projetos", target: "projetos" },
  ],
  cta: { label: "Fale Comigo", target: "contato" },
} as const;
