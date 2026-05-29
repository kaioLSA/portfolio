/** @type {import('next').NextConfig} */
const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";

const nextConfig = {
  // export estático (GitHub Pages serve arquivos estáticos)
  output: "export",
  images: { unoptimized: true },
  // no GitHub Pages o site fica sob "/portfolio"; o workflow injeta esse valor.
  // Local e Vercel (raiz) ficam com basePath vazio.
  basePath: basePath || undefined,
  reactStrictMode: true,
  transpilePackages: ["react-markdown", "remark-gfm", "remark-parse", "unified", "vfile", "vfile-message", "unist-util-visit", "unist-util-visit-parents", "unist-util-is", "unist-util-stringify-position", "mdast-util-from-markdown", "mdast-util-to-string", "mdast-util-gfm", "micromark", "micromark-util-combine-extensions", "micromark-extension-gfm", "decode-named-character-reference", "character-entities"],
};

module.exports = nextConfig;
