export const stack = [
  { name: "TypeScript", level: "Avançado", group: "Linguagem" },
  { name: "Python", level: "Avançado", group: "Linguagem" },
  { name: "JavaScript", level: "Avançado", group: "Linguagem" },
  { name: "LangChain", level: "Aplicado", group: "IA" },
  { name: "Agentes de IA", level: "Aplicado", group: "IA" },
  { name: "Automações", level: "Avançado", group: "Eng." },
  { name: "Power BI", level: "Avançado", group: "Dados" },
  { name: "HTML & CSS", level: "Avançado", group: "Web" },
  { name: "SOC / Blue Team", level: "Operacional", group: "Security" },
  { name: "Pentest / Red Team", level: "Júnior", group: "Security" },
];

export const skills = [
  {
    title: "Segurança Defensiva",
    tag: "BLUE TEAM",
    desc: "Monitoramento contínuo, análise de incidentes e resposta em ambiente SOC.",
    items: ["SOC Level 1", "Threat Monitoring", "Log Analysis", "Indicadores de Risco"],
  },
  {
    title: "Segurança Ofensiva",
    tag: "RED TEAM",
    desc: "Testes de intrusão e simulação de adversário com foco em superfícies reais.",
    items: ["Junior Penetration Tester", "Offensive Pentesting", "Red Teaming", "Recon"],
  },
  {
    title: "IA & Automação",
    tag: "AI ENGINEERING",
    desc: "Agentes inteligentes, fluxos automatizados e integrações orquestradas.",
    items: ["LangChain", "Agentes Autônomos", "Pipelines", "Integrações API"],
  },
  {
    title: "Dados & Visualização",
    tag: "DATA",
    desc: "Transformação de dados de segurança em decisões com dashboards claros.",
    items: ["Power BI", "Dashboards", "Métricas de Risco", "Storytelling de Dados"],
  },
];

export const experiences = [
  {
    period: "2024 — Atual",
    role: "Polo Tecnológico",
    org: "Prefeitura de Osasco",
    desc: "Apoio à tecnologia e segurança da informação, análise de dados e elaboração de relatórios técnicos.",
  },
  {
    period: "2024 — 2026",
    role: "Cyber Security",
    org: "FIAP",
    desc: "Formação superior em segurança, com base sólida em ofensiva, defensiva e infraestrutura.",
  },
  {
    period: "2021 — 2023",
    role: "Ensino Médio",
    org: "Fundação Bradesco",
    desc: "Base técnica e analítica que originou o foco em tecnologia e segurança.",
  },
];

export const certifications = [
  "SOC Level 1",
  "Junior Penetration Tester",
  "Offensive Pentesting",
  "Red Teaming",
  "Cisco Packet Tracer",
  "Power BI — Análise e Visualização de Dados",
];

export const stats = [
  { value: 15, suffix: "+", label: "Certificações & Trilhas" },
  { value: 3, suffix: "", label: "Anos em tecnologia" },
  { value: 2, suffix: "", label: "Frentes — Red & Blue Team" },
  { value: 100, suffix: "%", label: "Foco em segurança & IA" },
];

// projetos migrados para src/data/projects.ts
