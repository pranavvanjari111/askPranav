/*
 * ============================================================================
 * Built-in answers — used only when the server cannot be reached.
 * Answers are assembled from the portfolio data (data/portfolio.ts), so there is
 * nothing to maintain here when the content in /data changes.
 * ============================================================================
 */

import {
  ABOUT, AI_EXPERTISE, CERTIFICATIONS, EDUCATION, PROBLEM_SOLVING, PROFILE, SKILLS,
} from "@/data/portfolio";
import { FEATURED_PROJECTS } from "@/data/projects";

interface ChatResponse {
  text: string;
  toolUse?: { action: string; status: string };
  showProfileImage?: boolean;
}

const APPEARANCE = ["handsome", "good looking", "good-looking", "attractive", "cute", "gorgeous", "pretty", "beautiful", "appearance", "look like", "looks like"];

const has = (lower: string, words: string[]) => words.some(w => lower.includes(w));
const contact = () => `**[${PROFILE.email}](mailto:${PROFILE.email})** or on **[LinkedIn](${PROFILE.linkedin})**`;

function hello(): ChatResponse {
  return {
    text: `Hey there! 👋 I'm ${PROFILE.nickname}'s AI portfolio assistant. I can tell you about his projects, skills, AI expertise and education.\n\nTry asking:\n- **"What are his four major projects?"**\n- **"What's his AI expertise?"**\n- **"What's his tech stack?"**\n\nOr reach him at ${contact()}.`,
  };
}

function unknown(): ChatResponse {
  return {
    text: `That's a great question! You should reach ${PROFILE.nickname} directly at ${contact()} to discuss it.\n\nIn the meantime, I can help with his **projects**, **skills**, **AI expertise**, **education** and **certifications**.`,
  };
}

export function getResponse(query: string): ChatResponse {
  const lower = query.toLowerCase();

  if (has(lower, APPEARANCE)) {
    return { text: `I'll let the photo do the talking. What I can vouch for is the work: ask about ${PROFILE.nickname}'s projects or skills.`, showProfileImage: true };
  }

  if (has(lower, ["project", "built", "build"])) {
    return {
      text: FEATURED_PROJECTS.map(p => `**${p.title}**\n${p.description}\n*Tech:* ${p.tech.join(", ")}`).join("\n\n"),
    };
  }

  if (has(lower, ["ai expertise", "rag", "langgraph", "agent", "llm", "generative"])) {
    return { text: AI_EXPERTISE.map(a => `**${a.title}** — ${a.description}`).join("\n\n") };
  }

  if (has(lower, ["stack", "skill", "technolog", "tools", "framework", "language", "database"])) {
    return { text: `${PROFILE.nickname}'s skills: ${SKILLS.map(s => s.name).join(", ")}.` };
  }

  if (has(lower, ["education", "university", "degree", "college", "cgpa", "study"])) {
    return { text: EDUCATION.map(e => `**${e.school}** (${e.year}${e.score ? ` · ${e.score}` : ""}) — ${e.degree}`).join("\n\n") };
  }

  if (has(lower, ["certif", "udemy", "hackerrank"])) {
    return { text: CERTIFICATIONS.map(c => `- **${c.title}** — ${c.issuer}${c.note ? ` · ${c.note}` : ""}`).join("\n") };
  }

  if (has(lower, ["problem solving", "leetcode", "codechef", "dsa", "competitive"])) {
    return { text: `${PROBLEM_SOLVING.summary}\n\n${PROBLEM_SOLVING.platforms.map(p => `- **[${p.name}](${p.url})** — ${p.stat} ${p.statLabel}`).join("\n")}` };
  }

  if (has(lower, ["email", "contact", "reach", "linkedin", "github"])) {
    return { text: `You can reach ${PROFILE.nickname} at ${contact()}. His GitHub is [${PROFILE.github.replace(/^https?:\/\//, "")}](${PROFILE.github}).` };
  }

  if (has(lower, ["about", "who is", "goals", "introduce", "why should i hire", "why hire"])) {
    return { text: `${PROFILE.summary}\n\n**Career goals**\n${ABOUT.careerGoals.map(g => `- ${g}`).join("\n")}` };
  }

  if (/\b(hello|hi|hey|help)\b/.test(lower)) return hello();
  return unknown();
}

// Resume requests show a small "tool use" step before the answer
export function shouldSimulateToolUse(query: string): boolean {
  const lower = query.toLowerCase();
  return /\bcv\b/.test(lower) || has(lower, ["resume", "download", "pdf", "document"]);
}

export function getToolUseResponse(): ChatResponse {
  return {
    text: `Here's ${PROFILE.nickname}'s latest resume. Use the **Download CV** button to get the PDF.\n\nFor the most up-to-date version or to discuss opportunities, reach out at **[${PROFILE.email}](mailto:${PROFILE.email})**.`,
    toolUse: { action: "Retrieving document...", status: "Resume loaded successfully" },
  };
}
