import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import type { Plugin } from "vite";
import { defineConfig } from "vitest/config";

const here = path.dirname(fileURLToPath(import.meta.url));
const dataDir = path.resolve(here, "..", "data");
const readData = (name: string) => JSON.parse(readFileSync(path.join(dataDir, name), "utf-8"));

const esc = (v: string) => v.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");

/** Fills the {{TOKENS}} in index.html (title, social cards, JSON-LD) from the /data folder. */
function htmlFromData(): Plugin {
  return {
    name: "html-from-data",
    transformIndexHtml(html) {
      const profile = readData("profile.json");
      const education: { school: string }[] = readData("education.json");
      const skills: { name: string }[] = readData("skills.json");

      const brand = `${profile.brand.prefix}${profile.nickname}`;
      const jsonLd = {
        "@context": "https://schema.org",
        "@type": "Person",
        name: profile.name,
        jobTitle: profile.title,
        description: profile.summary,
        url: profile.brand.domain,
        sameAs: [profile.linkedin, profile.github].filter(Boolean),
        ...(education[0] && { alumniOf: { "@type": "CollegeOrUniversity", name: education[0].school } }),
        knowsAbout: skills.map(s => s.name),
      };
      const tokens: Record<string, string> = {
        SITE_TITLE: esc(profile.brand.siteTitle),
        BRAND: esc(brand),
        DESCRIPTION: esc(`${profile.title}. Ask my AI assistant anything about my projects, skills, AI expertise and education.`),
        OG_TITLE: esc(`${brand} — go ahead, ask me anything`),
        OG_DESCRIPTION: esc("An AI assistant that knows everything about my projects, skills and AI expertise. Ask it anything — it doesn't bite."),
        DOMAIN: esc(profile.brand.domain.replace(/\/$/, "")),
        JSON_LD: JSON.stringify(jsonLd, null, 2).replace(/</g, "\\u003c"),
      };
      return html.replace(/\{\{(\w+)\}\}/g, (match, key) => tokens[key] ?? match);
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss(), htmlFromData()],
  resolve: {
    alias: {
      "@": path.resolve(here, "src"),
      "@data": dataDir,
    },
  },
  build: { outDir: "dist", emptyOutDir: true },
  test: { environment: "jsdom", setupFiles: ["./src/test/setup.ts"], css: false },
  server: {
    port: 5173,
    // In development the API runs separately (uvicorn on :8000); Vite forwards /api to it.
    proxy: { "/api": { target: "http://127.0.0.1:8000", changeOrigin: true } },
    fs: { allow: [path.resolve(here, "..")], deny: ["**/.*"] },
  },
});
