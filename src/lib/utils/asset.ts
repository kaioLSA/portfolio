/**
 * Prefixa um caminho absoluto (que começa com "/") com o basePath do deploy.
 * Em produção no GitHub Pages o site fica em "/portfolio", então um
 * `fetch("/reports/x.md")` precisa virar `fetch("/portfolio/reports/x.md")`.
 * Localmente / na Vercel (raiz) o basePath é vazio e nada muda.
 */
const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

export function withBasePath(path: string): string {
  if (!path.startsWith("/")) return path;
  return `${BASE_PATH}${path}`;
}
