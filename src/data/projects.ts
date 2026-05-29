export type Severity = "Critical" | "High" | "Medium" | "Low" | "Info";

export interface Finding {
  id: string;
  title: string;
  severity: Severity;
  cvss: number;
  desc: string;
}

export interface Project {
  id: string;
  title: string;
  category: string;
  tags: string[];
  desc: string;
  /** resumo de uma linha para o card compacto */
  summary: string;
  highlight?: boolean;
  type: "pentest" | "ctf" | "dfir" | "malware";
  date: string;
  difficulty?: string;
  methodology?: string;
  findings?: Finding[];
  techniques?: string[];
  tools?: string[];
  outcome?: string;
  /** flags capturadas (CTF) */
  flags?: number;
  /** caminho relativo ao /public para o .md do relatório */
  reportFile?: string;
  /** arquivos de código exibidos em botões extras no modal */
  codeFiles?: { label: string; file: string }[];
  /** aviso legal / disclaimer customizado */
  disclaimer?: string;
}

/* ------------------------------------------------------------------ */
/*  RAT C2 Framework                                                   */
/* ------------------------------------------------------------------ */

const rat_c2: Project = {
  id: "rat-c2-klsa",
  highlight: true,
  title: "Trojan C2 Framework — KLSA",
  category: "Red Team · Python · C2 Framework",
  tags: ["AES-256-GCM", "ECDH", "Keylogger", "UAC Bypass", "AMSI Patch", "Pass-the-Hash", "SOCKS5", "Shellcode Injection"],
  summary:
    "Framework C2 completo feito do zero em Python — comunicação criptografada, credential harvesting, screen stream em tempo real, injeção de shellcode e relatório HTML automático.",
  desc:
    "Framework Command & Control desenvolvido inteiramente do zero para operações de Red Team e estudos de segurança ofensiva. Dois componentes Python: o servidor do operador (connect) e o agente implantado no alvo (edge). Toda comunicação é criptografada via ECDH + AES-256-GCM. Desenvolvido exclusivamente para fins educacionais — o autor não se responsabiliza pelo uso indevido do código por terceiros.",
  type: "pentest",
  date: "2026",
  disclaimer:
    "⚠️ Desenvolvido exclusivamente para fins educacionais e estudos de segurança ofensiva em ambientes controlados e autorizados. O autor não se responsabiliza pelo uso indevido deste código por terceiros. Use apenas em ambientes que você possui ou tem autorização expressa para testar.",
  outcome:
    "Framework funcional com 30+ comandos, criptografia ponta-a-ponta, auto-instalação de dependências e geração de relatório HTML profissional.",
  techniques: [
    "ECDH (SECP384R1) para troca de chaves + HKDF → AES-256-GCM em toda comunicação",
    "Credential harvesting: WiFi, Chrome/Edge/Brave (DPAPI + AES-GCM), Credential Manager, SAM hashes",
    "Parser puro de registry hive Windows para extrair boot key e descriptografar SAM",
    "MD4 puro em Python para computar NTLM hashes (fallback para Python 3.10+)",
    "UAC bypass via fodhelper (HKCU registry hijacking)",
    "AMSI + ETW patching via VirtualProtect + memory patching em runtime",
    "Process injection: shellcode (OpenProcess + VirtualAllocEx + WriteProcessMemory + CreateRemoteThread)",
    "Pass-the-Hash via impacket (SMBConnection + DCERPC + SCM para execução remota)",
    "SOCKS5 proxy reverso implementado do zero no agente",
    "Screen stream + audio do sistema em tempo real via ECDH socket",
    "Persistência multi-método: tarefa agendada → pasta Startup → registro Run",
  ],
  tools: ["Python 3.10+", "cryptography", "pynput", "impacket", "mss", "opencv-python", "sounddevice"],
  codeFiles: [
    { label: "EDGE — Agente", file: "/reports/rat-edge.py" },
    { label: "CLIENT — Servidor C2", file: "/reports/rat-client.py" },
  ],
  reportFile: "/reports/rat-guide.md",
};

/* ------------------------------------------------------------------ */
/*  TOP 4 — destaque inicial                                           */
/* ------------------------------------------------------------------ */

const pentest_ceap: Project = {
  id: "ceap-pentest",
  highlight: true,
  title: "Pentest Web — Cliente Educacional",
  category: "Pentest Real · Black-box",
  tags: ["OWASP Top 10", "WordPress", "CORS", "LGPD", "WPScan", "Nuclei"],
  summary:
    "Teste de penetração real em aplicação web educacional — 20 findings documentados, 3 High, metodologia OWASP WSTG.",
  desc:
    "Teste de penetração black-box em plataforma web institucional de uma organização educacional (dados do cliente confidenciais). Conduzido com metodologia OWASP WSTG + OWASP Top 10, cobrindo o domínio principal e subdomínios. O ambiente rodava WordPress com múltiplos plugins ativos, protegido por WAF Cloudflare.",
  type: "pentest",
  date: "Maio 2026",
  methodology: "OWASP WSTG, OWASP Top 10, CVSS v3.1, CWE",
  outcome:
    "20 vulnerabilidades documentadas (3 High, 8 Medium, 6 Low, 3 Info). Relatório técnico completo entregue com PoCs e plano de remediação priorizado.",
  findings: [
    {
      id: "FIND-014",
      title: "CORS Misconfiguration — REST API aceita qualquer Origin + Credentials",
      severity: "High",
      cvss: 7.1,
      desc: "A API REST refletia qualquer Origin com Allow-Credentials: true, permitindo que páginas maliciosas executassem requisições autenticadas em nome de administradores logados.",
    },
    {
      id: "FIND-009",
      title: "Plugin desatualizado — 18 versões atrás, 8+ patches de segurança não aplicados",
      severity: "High",
      cvss: 7.5,
      desc: "Plugin de formulários na versão muito desatualizada com múltiplos patches de segurança críticos pendentes, incluindo histórico de CVEs de SQLi e file upload sem restrição.",
    },
    {
      id: "FIND-010",
      title: "Credencial de administrador exposta publicamente via múltiplas fontes",
      severity: "High",
      cvss: 7.5,
      desc: "Username do administrador confirmado por três fontes independentes (Schema.org, meta tag, página de autor). E-mail do admin identificado via hash MD5 do Gravatar.",
    },
    {
      id: "FIND-011",
      title: "REST API de mídia expõe documentos sensíveis — Risco LGPD Art. 14",
      severity: "Medium",
      cvss: 5.3,
      desc: "Endpoint público retornava listagem de 251 PDFs incluindo listas de candidatos ao processo seletivo com dados pessoais de menores, violando LGPD Art. 14.",
    },
    {
      id: "FIND-019",
      title: "CSRF Nonce completamente estático — proteção CSRF anulada",
      severity: "Medium",
      cvss: 5.4,
      desc: "Formulário de contato utilizava nonce CSRF idêntico para todas as sessões, usuários e IPs, reutilizável indefinidamente.",
    },
    {
      id: "FIND-017",
      title: "Painel de gestão financeira de doadores acessível publicamente",
      severity: "Medium",
      cvss: 5.3,
      desc: "Subdomínio de plataforma de doações (Kubernetes/Rails) com painel administrativo exposto sem restrição de IP, dados LGPD de doadores em risco.",
    },
  ],
  tools: ["WPScan", "Nmap", "Nikto", "Nuclei", "ffuf", "subfinder", "curl", "Burp Suite"],
  reportFile: "/reports/ceap-pentest.md",
};

const rocket_thm: Project = {
  id: "rocket-thm",
  highlight: true,
  title: "TryHackMe: Rocket",
  category: "CTF · Hard · Linux",
  tags: ["SSTI", "RCE", "Seccomp Bypass", "AppArmor Bypass", "cap_setuid", "CVE-2022-43135"],
  summary:
    "SSTI Twig → RCE → bypass de Seccomp via SSH → escalada com cap_setuid contornando AppArmor. Root obtido.",
  desc:
    "Máquina Hard do TryHackMe com Bolt CMS 4.x vulnerável a SSTI via engine Twig. Após RCE inicial como usuário sem privilégios, o filtro Seccomp herdado do Apache bloqueava syscalls — contornado via injeção de chave SSH. A escalada explorou cap_setuid+ep no Ruby 2.5 em cadeia de 3 passos para criar bash SUID root contornando restrições do perfil AppArmor.",
  type: "ctf",
  date: "Maio 2026",
  difficulty: "Hard",
  outcome: "user.txt + root.txt capturadas. Cadeia completa de ataque documentada com PoCs.",
  techniques: [
    "CVE-2022-43135 — SSTI Twig no editor de templates do Bolt CMS",
    "Injeção de chave SSH pública via RCE para escapar do Seccomp herdado",
    "Enumeração de Linux Capabilities (cap_setuid+ep no ruby2.5)",
    "Análise do perfil AppArmor para identificar caminhos permitidos (/tmp/.X[0-9]*-lock)",
    "Criação de bash SUID root em 3 passos: cp → File.chmod(04755) → cp --preserve=mode com setuid(0)",
  ],
  tools: ["Nmap", "Python requests", "ssh-keygen", "ruby2.5", "GTFOBins"],
  reportFile: "/reports/rocket.md",
};

const masterminds: Project = {
  id: "masterminds-dfir",
  highlight: true,
  title: "TryHackMe: MasterMinds — DFIR",
  category: "DFIR · Análise de Malware",
  tags: ["Emotet", "Redline Stealer", "Phorphiex", "PCAP Analysis", "Brim/Zui", "Suricata"],
  summary:
    "Análise forense de 3 PCAPs com 3 famílias de malware distintas identificadas via IOCs de rede.",
  desc:
    "Investigação forense de três capturas de tráfego (PCAPs) de máquinas Windows comprometidas na mesma rede interna. Cada PCAP revelou uma família de malware diferente identificada por análise de tráfego HTTP/DNS e alertas Suricata. Famílias identificadas: Emotet (trojan bancário modular), Redline Stealer (info-stealer) e Phorphiex (worm).",
  type: "dfir",
  date: "Maio 2026",
  difficulty: "Medium",
  outcome: "3 famílias de malware identificadas, 24 respostas corretas, todos os IOCs extraídos.",
  techniques: [
    "Análise de tráfego HTTP com ZQL/Brim — identificação de C2 por volume de requisições",
    "Detecção de beaconing DNS com TTL curto — padrão característico do Emotet",
    "Correlação de alertas Suricata com IPs de C2 — Redline Stealer via conexões POST",
    "Identificação de worm via DNS flood — 986 conexões DNS do Phorphiex em 3 domínios .ru rotativos",
    "OSINT via VirusTotal e URLhaus para identificação das famílias por domínios/hashes",
  ],
  tools: ["Brim/Zui", "tshark", "VirusTotal", "URLhaus", "ThreatFox"],
  reportFile: "/reports/masterminds.md",
};

const ctf_fiap: Project = {
  id: "ctf-fiap",
  highlight: true,
  title: "CTF FIAP — 7 Flags",
  category: "CTF · Multi-técnica",
  tags: ["Caesar Cipher", "GPG", "EXIF XOR", "SMB", "User-Agent Spoofing", "phpinfo"],
  summary:
    "7 desafios resolvidos: criptografia, esteganografia, SMB brute-force, metadados EXIF e misconfigurações.",
  desc:
    "CTF acadêmico da FIAP com 7 desafios cobrindo técnicas variadas de offensive security e análise de configurações inseguras. Todas as 7 flags capturadas, 700 pontos.",
  type: "ctf",
  date: "Maio 2026",
  flags: 7,
  outcome: "7/7 flags capturadas — 700 pontos. Score máximo.",
  techniques: [
    "Esteganografia com cifra de César embutida em texto Lorem Ipsum (ROT-3)",
    "phpinfo() exposto em produção — flag em comentário HTML",
    "Deofuscação de JavaScript com concatenação Base64",
    "Bypass de controle de acesso por User-Agent (BlackBerry spoofing)",
    "GPG: hash MD5 no nome do arquivo como senha → quebra com rockyou.txt + John the Ripper",
    "SMB: enumeração via rpcclient + brute-force de credenciais fracas",
    "EXIF XOR: campo Headline da imagem como chave para decifrar campo Scene",
  ],
  tools: ["curl", "nmap", "exiftool", "gpg", "John the Ripper", "smbclient", "python3"],
  reportFile: "/reports/ctf-fiap.md",
};

/* ------------------------------------------------------------------ */
/*  EXTRAS — exibidos no "Ver mais"                                    */
/* ------------------------------------------------------------------ */

const anthem: Project = {
  id: "anthem-thm",
  highlight: false,
  title: "TryHackMe: Anthem",
  category: "CTF · Easy · Windows",
  tags: ["OSINT", "Umbraco CMS", "robots.txt", "Metadata", "Windows Server"],
  summary:
    "OSINT em blog Umbraco — senha no robots.txt, nome do admin via poema clássico, 4 flags em meta tags ocultas.",
  desc:
    "Máquina Windows com blog Umbraco CMS (plugin Articulate). Reconhecimento revelou senha no robots.txt, domínio e e-mails em posts do blog, e nome do administrador inferido a partir de um poema clássico britânico. Quatro flags encontradas em meta tags og:description, atributo placeholder e href ocultos.",
  type: "ctf",
  date: "Maio 2026",
  difficulty: "Easy",
  flags: 4,
  outcome: "4/4 flags capturadas. Usuário admin identificado por OSINT.",
  techniques: [
    "Análise de robots.txt para identificação de CMS e credenciais expostas",
    "OSINT via posts de blog — padrão de e-mail organizacional deduzido",
    "Identificação de admin via poema Solomon Grundy (referência cultural como pista)",
    "Varredura de HTML por padrão regex THM{...} em meta tags e atributos ocultos",
  ],
  tools: ["nmap", "curl", "grep", "python3", "OpenVPN"],
  reportFile: "/reports/anthem.md",
};

const first_click: Project = {
  id: "first-click-dfir",
  highlight: false,
  title: "FIAP CTF: First Click — Browser Forensics",
  category: "DFIR · Forense de Browser",
  tags: ["NTFS", "Jump List", "OLE", "FILETIME", "Microsoft Edge", "Forense"],
  summary:
    "Forense em imagem Windows 10 — primeira URL acessada identificada via Jump List do Edge e timestamps FILETIME.",
  desc:
    "Desafio de forense digital com imagem de disco Windows 10. A primeira URL acessada pelo usuário foi identificada via análise de Jump List do Microsoft Edge (arquivo OLE/Structured Storage), com confirmação por três métodos independentes: numeração de streams, posição no DestList e timestamps FILETIME.",
  type: "dfir",
  date: "Maio 2026",
  flags: 1,
  outcome: "Flag capturada. Primeira URL identificada com 3 métodos de verificação convergentes.",
  techniques: [
    "Montagem de partição NTFS com offset calculado (mmls + ntfs-3g)",
    "Localização do Jump List do Edge por AppID conhecido (9d1f905ce5044aee)",
    "Extração de arquivo OLE/Structured Storage via icat por inode",
    "Parsing de streams OLE com olefile Python para extração de URLs",
    "Determinação de ordem de acesso por stream number, posição MRU e timestamps FILETIME",
  ],
  tools: ["mmls", "ntfs-3g", "fls", "icat", "olefile (Python)", "python3"],
  reportFile: "/reports/first-click.md",
};

/* ------------------------------------------------------------------ */
/*  EXPORT                                                             */
/* ------------------------------------------------------------------ */

/** Os 4 exibidos por padrão */
export const featuredProjects: Project[] = [
  pentest_ceap,
  rat_c2,
  rocket_thm,
  ctf_fiap,
];

/** Projetos extras (exibidos no "Ver mais") */
export const extraProjects: Project[] = [masterminds, anthem, first_click];

export const allProjects: Project[] = [...featuredProjects, ...extraProjects];
