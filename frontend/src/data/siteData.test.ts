import { beforeEach, describe, expect, it } from "vitest";
import {
  ABOUT, AI_EXPERTISE, CERTIFICATIONS, EDUCATION, HEADLINE_HIGHLIGHTS, HIGHLIGHTS, PROBLEM_SOLVING, PROFILE,
  PROMPT_CARDS, SECTIONS, SKILLS,
} from "@/data/portfolio";
import { FEATURED_PROJECTS } from "@/data/projects";
import { getFollowUps } from "@/data/followUps";
import { getResponse, shouldSimulateToolUse } from "@/data/chatEngine";
import { applySiteData, loadSiteData } from "@/data/siteData";
import { bundledSite, json, mockApi } from "@/test/helpers";

describe("bundled content (from /data)", () => {
  it("is available before any network call", () => {
    expect(PROFILE.name).toBe("Pranav Vanjari");
    expect(FEATURED_PROJECTS).toHaveLength(4);
    expect(HEADLINE_HIGHLIGHTS).toHaveLength(4);
    expect(FEATURED_PROJECTS[0].image).toMatch(/^\/thumbnails\//);
  });

  it("has exactly the eight requested sections, in order", () => {
    expect(SECTIONS.map(s => s.label)).toEqual([
      "About Me", "Skills", "Projects", "AI Expertise", "Education", "Certifications", "Problem Solving", "Contact",
    ]);
  });

  it("covers each section's content", () => {
    expect(ABOUT.introduction.length && ABOUT.summary.length && ABOUT.careerGoals.length).toBeTruthy();
    expect([...new Set(SKILLS.map(s => s.category))].sort()).toEqual(["database", "framework", "language", "tool"]);
    expect(AI_EXPERTISE.map(a => a.title)).toEqual([
      "Retrieval-Augmented Generation (RAG)", "Large Language Models (LLMs)", "LangGraph", "AI Agents", "Multi-Agent Systems",
    ]);
    expect(EDUCATION.map(e => e.degree.split(" ")[0])).toEqual(["Bachelor", "Higher", "Secondary"]); // BE, HSC, SSC
    expect(CERTIFICATIONS.map(c => `${c.title}/${c.issuer}`)).toEqual(["Data Science with Generative AI/Udemy", "Python/HackerRank", "Java/HackerRank"]);
    expect(PROBLEM_SOLVING.platforms.map(p => p.name)).toEqual(["LeetCode", "CodeChef"]);
    expect(PROBLEM_SOLVING.platforms[0].stat).toBe("300+");
    expect([PROFILE.email, PROFILE.linkedin, PROFILE.github].every(Boolean)).toBe(true);
  });
});

describe("loadSiteData", () => {
  beforeEach(() => applySiteData(bundledSite)); // reset to the bundled content

  it("updates the exported collections in place", async () => {
    const certsRef = CERTIFICATIONS; // a component holds this reference
    mockApi({
      "/api/site": () =>
        json({
          ...bundledSite,
          profile: { ...bundledSite.profile, nickname: "Zed" },
          certifications: [{ title: "From Mongo", issuer: "Atlas" }],
          problem_solving: { ...bundledSite.problem_solving, summary: "Updated summary" },
          highlights: [...bundledSite.highlights].reverse(),
        }),
    });
    await loadSiteData();
    expect(PROFILE.nickname).toBe("Zed");
    expect(CERTIFICATIONS).toBe(certsRef); // same array object, new contents
    expect(CERTIFICATIONS.map(c => c.title)).toEqual(["From Mongo"]);
    expect(PROBLEM_SOLVING.summary).toBe("Updated summary");
    expect(HEADLINE_HIGHLIGHTS).toEqual(HIGHLIGHTS.slice(0, 4));
    expect(HIGHLIGHTS[0].metric).toBe(bundledSite.highlights.at(-1)!.metric);
  });

  it("keeps the bundled content when the API is down, without throwing", async () => {
    mockApi({ "/api/site": () => { throw new Error("connection refused"); } });
    await expect(loadSiteData()).resolves.toBeUndefined();
    expect(PROFILE.name).toBe("Pranav Vanjari");
    expect(SKILLS.length).toBe(bundledSite.skills.length);
  });

  it("keeps the bundled content on an error status or a partial response", async () => {
    mockApi({ "/api/site": () => json({ detail: "boom" }, 500) });
    await loadSiteData();
    expect(AI_EXPERTISE.length).toBe(bundledSite.ai_expertise.length);
    applySiteData({ profile: { nickname: "Only" } }); // missing keys leave the rest alone
    expect(PROFILE.nickname).toBe("Only");
    expect(AI_EXPERTISE.length).toBe(bundledSite.ai_expertise.length);
  });
});

describe("follow-ups and built-in answers are driven by the data", () => {
  beforeEach(() => applySiteData(bundledSite));

  it("picks follow-ups by topic, with whole-word matching for short keywords", () => {
    expect(getFollowUps("tell me about his tech stack")).toEqual(bundledSite.chat.topics.stack.followUps);
    expect(getFollowUps("zzz unrelated")).toEqual(bundledSite.chat.defaultFollowUps);
    // "hi" is a keyword of the greeting topic but must not fire inside "this"
    expect(getFollowUps("this is unrelated")).toEqual(bundledSite.chat.defaultFollowUps);
  });

  it("answers from the data when the server is unreachable", () => {
    expect(getResponse("what are his projects").text).toContain("MERN Real-Time Chat Application");
    expect(getResponse("what is his ai expertise").text).toContain("LangGraph");
    expect(getResponse("what is his education").text).toContain("8.30/10 CGPA");
    expect(getResponse("what certifications does he have").text).toContain("Udemy");
    expect(getResponse("tell me about leetcode").text).toContain("300+");
    expect(getResponse("what is his email").text).toContain(PROFILE.email);
    expect(getResponse("what does he look like").showProfileImage).toBe(true);
    expect(getResponse("quantum chromodynamics?").text).toContain(PROFILE.email); // unknown -> contact
    expect(shouldSimulateToolUse("send me the cv")).toBe(true);
    expect(shouldSimulateToolUse("recovery plan")).toBe(false);
  });

  it("prompt cards come from the data", () => {
    expect(PROMPT_CARDS.map(c => c.label)).toEqual(bundledSite.chat.promptCards.map(c => c.label));
  });
});
