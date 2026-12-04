/*
 * ============================================================================
 * Portfolio data — types and the exported collections the components read.
 *
 * The content itself lives in the project's /data folder (JSON). It is bundled here as
 * a default and refreshed from the API (MongoDB) at startup, see data/siteData.ts.
 * The arrays and objects below are updated in place, so every component that imports them
 * sees the fresh values without any change.
 *
 * The site has eight sections: About Me, Skills, Projects, AI Expertise, Education,
 * Certifications, Problem Solving and Contact. Their order and labels are in data/chat.json.
 * ============================================================================
 */

import profileJson from "@data/profile.json";
import aboutJson from "@data/about.json";
import skillsJson from "@data/skills.json";
import educationJson from "@data/education.json";
import certificationsJson from "@data/certifications.json";
import aiExpertiseJson from "@data/ai_expertise.json";
import problemSolvingJson from "@data/problem_solving.json";
import highlightsJson from "@data/highlights.json";
import chatJson from "@data/chat.json";

export interface Profile {
  brand: { prefix: string; siteTitle: string; domain: string };
  name: string;
  nickname: string;
  title: string;
  tagline: string;
  summary: string;
  /** One line on where he is in his career, e.g. "Final-year student at ..." */
  status: string;
  /** Shown next to the location, e.g. "Open to internships & fresher roles" */
  availability: string;
  location: string;
  email: string;
  phone: string;
  linkedin: string;
  github: string;
  cvUrl: string;
  cvFilename: string;
  avatarBase: string;
  profileImage: string;
  profileImageAlt: string;
}

export interface About {
  introduction: string[];
  summary: string[];
  careerGoals: string[];
}

export interface Skill {
  name: string;
  category: "language" | "framework" | "database" | "tool";
}

export interface Education {
  school: string;
  degree: string;
  year: string;
  /** CGPA or percentage, when there is one */
  score?: string;
}

export interface Certification {
  title: string;
  issuer: string;
  note?: string;
}

export interface AIExpertise {
  title: string;
  description: string;
  tools: string[];
  /** Titles of projects (see data/projects.json) that use this skill */
  usedIn: string[];
}

export interface ProblemSolvingPlatform {
  name: string;
  handle: string;
  url: string;
  stat: string;
  statLabel: string;
}

export interface ProblemSolving {
  summary: string;
  platforms: ProblemSolvingPlatform[];
  topics: string[];
}

export interface Highlight {
  metric: string;
  label: string;
  context: string;
  /** Question asked when this metric is clicked */
  prompt: string;
}

export interface SectionInfo {
  /** Anchor id on the Portfolio page */
  id: string;
  label: string;
  /** Question asked when this section is clicked in the dossier */
  prompt: string;
}

export interface ChatConfig {
  placeholders: string[];
  promptCards: { label: string; question: string }[];
  generativeChips: string[];
  defaultFollowUps: string[];
  sections: SectionInfo[];
  topics: Record<string, { keywords: string[]; followUps: string[] }>;
}

export const PROFILE: Profile = { ...profileJson };
export const ABOUT: About = { ...aboutJson };
export const SKILLS: Skill[] = [...(skillsJson as Skill[])];
export const EDUCATION: Education[] = [...(educationJson as Education[])];
export const CERTIFICATIONS: Certification[] = [...(certificationsJson as Certification[])];
export const AI_EXPERTISE: AIExpertise[] = [...(aiExpertiseJson as AIExpertise[])];
export const PROBLEM_SOLVING: ProblemSolving = { ...problemSolvingJson };
export const HIGHLIGHTS: Highlight[] = [...(highlightsJson as Highlight[])];

/** The four metrics shown as proof on the home page and the portfolio header */
export const HEADLINE_HIGHLIGHTS: Highlight[] = HIGHLIGHTS.slice(0, 4);

export const CHAT_CONFIG: ChatConfig = { ...(chatJson as ChatConfig) };

// The eight sections, in order (dossier rows and Portfolio page contents list)
export const SECTIONS: SectionInfo[] = [...CHAT_CONFIG.sections];

// Prompt cards on the home page — labelled starting questions
export const PROMPT_CARDS = [...CHAT_CONFIG.promptCards];

// Generative UI chips — trigger interactive components
export const GENERATIVE_CHIPS = [...CHAT_CONFIG.generativeChips];

/** "Open to internships & fresher roles · Pune, India" */
export const availabilityLine = () => `${PROFILE.availability || "Available for hire"} · ${PROFILE.location}`;
