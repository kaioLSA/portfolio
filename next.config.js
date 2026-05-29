/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  transpilePackages: ["react-markdown", "remark-gfm", "remark-parse", "unified", "vfile", "vfile-message", "unist-util-visit", "unist-util-visit-parents", "unist-util-is", "unist-util-stringify-position", "mdast-util-from-markdown", "mdast-util-to-string", "mdast-util-gfm", "micromark", "micromark-util-combine-extensions", "micromark-extension-gfm", "decode-named-character-reference", "character-entities"],
};

module.exports = nextConfig;
