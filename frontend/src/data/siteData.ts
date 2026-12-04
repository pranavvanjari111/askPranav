/*
 * Loads the portfolio content from the API (MongoDB) before the first render.
 *
 * The same content is bundled from /data at build time, so the site still renders if the API is
 * down. Arrays and objects are updated IN PLACE, so components that already imported them
 * (data/portfolio.ts, data/projects.ts) see the fresh values.
 */

import {
  ABOUT, AI_EXPERTISE, CERTIFICATIONS, CHAT_CONFIG, EDUCATION, GENERATIVE_CHIPS, HEADLINE_HIGHLIGHTS, HIGHLIGHTS,
  PROBLEM_SOLVING, PROFILE, PROMPT_CARDS, SECTIONS, SKILLS,
} from "@/data/portfolio";
import { FEATURED_PROJECTS } from "@/data/projects";

function replace<T>(target: T[], next: unknown) {
  if (Array.isArray(next)) target.splice(0, target.length, ...(next as T[]));
}

export function applySiteData(site: Record<string, any>) {
  if (site.profile) Object.assign(PROFILE, site.profile);
  if (site.about) Object.assign(ABOUT, site.about);
  if (site.problem_solving) Object.assign(PROBLEM_SOLVING, site.problem_solving);
  replace(SKILLS, site.skills);
  replace(EDUCATION, site.education);
  replace(CERTIFICATIONS, site.certifications);
  replace(AI_EXPERTISE, site.ai_expertise);
  replace(HIGHLIGHTS, site.highlights);
  replace(HEADLINE_HIGHLIGHTS, HIGHLIGHTS.slice(0, 4));
  if (site.chat) {
    Object.assign(CHAT_CONFIG, site.chat);
    replace(SECTIONS, site.chat.sections);
    replace(PROMPT_CARDS, site.chat.promptCards);
    replace(GENERATIVE_CHIPS, site.chat.generativeChips);
  }
  if (site.projects) replace(FEATURED_PROJECTS, site.projects.featured);
}

/** Never throws and never waits long: on any problem the bundled content is used. */
export async function loadSiteData(timeoutMs = 4000): Promise<void> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch("/api/site", { signal: controller.signal });
    if (res.ok) applySiteData(await res.json());
  } catch {
    /* API unreachable: keep the bundled content */
  } finally {
    clearTimeout(timer);
  }
  if (typeof document !== "undefined") document.title = PROFILE.brand.siteTitle;
}
