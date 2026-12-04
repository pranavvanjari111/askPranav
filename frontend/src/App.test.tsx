import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import App from "@/App";
import { applySiteData, loadSiteData } from "@/data/siteData";
import { bundledSite, json, mockApi, sse } from "@/test/helpers";

const apiSite = { ...bundledSite, profile: { ...bundledSite.profile, nickname: "Zed", name: "Zed Example" } };

async function openApp(path: string, routes: Parameters<typeof mockApi>[0] = {}) {
  window.history.pushState({}, "", path);
  const calls = mockApi({
    "/api/site": () => json(apiSite),
    "/api/track": () => json({ success: true }),
    ...routes,
  });
  await loadSiteData(); // main.tsx does this before the first render
  render(<App />);
  return calls;
}

beforeEach(() => {
  applySiteData(bundledSite);
  localStorage.clear();
  sessionStorage.clear();
});
afterEach(cleanup);

async function ask(question: string) {
  const [input] = await screen.findAllByLabelText(/Ask a question about Zed/);
  await userEvent.type(input, question);
  await userEvent.keyboard("{Enter}");
}

describe("home page", () => {
  it("renders with the content loaded from the API", async () => {
    await openApp("/");
    expect(await screen.findByText(/Ask anything about Zed\./)).toBeTruthy();
    expect(screen.getAllByLabelText(/askZed home/).length).toBeGreaterThan(0); // wordmark follows the profile
    expect(screen.getAllByText(bundledSite.chat.promptCards[0].label).length).toBeGreaterThan(0);
    expect(document.title).toBe("askPranav — AI Portfolio");
  });

  it("still renders from the bundled content when the API is down", async () => {
    window.history.pushState({}, "", "/");
    mockApi({ "/api/site": () => { throw new Error("down"); }, "/api/track": () => json({}) });
    await loadSiteData();
    render(<App />);
    expect(await screen.findByText(/Ask anything about Pranav\./)).toBeTruthy();
  });
});

describe("chat", () => {
  it("shows an instant (JSON) answer and tracks the question", async () => {
    const calls = await openApp("/", {
      "/api/chat/stream": () => json({ type: "structured", content: "You can reach Zed at **zed@example.com**.", retrievalType: "keyword" }),
    });
    await ask("what is his email?");
    expect(await screen.findByText(/zed@example\.com/)).toBeTruthy();
    const sent = calls.find(c => c.url === "/api/chat/stream")!;
    expect(JSON.parse(sent.init!.body as string).messages).toEqual([{ role: "user", content: "what is his email?" }]);
    const tracked = calls.filter(c => c.url === "/api/track").map(c => JSON.parse(c.init!.body as string));
    expect(tracked.some(t => t.event === "chat_message" && t.data === "what is his email?" && t.sessionId)).toBe(true);
  });

  it("streams a model answer token by token and applies 'replace'", async () => {
    await openApp("/", {
      "/api/chat/stream": () =>
        sse([
          { type: "meta", retrievalType: "semantic" },
          { type: "token", content: "Zed builds " },
          { type: "token", content: "assistants." },
          { type: "done", fullContent: "Zed builds assistants." },
        ]),
    });
    await ask("what does he build in general?");
    expect(await screen.findByText(/Zed builds assistants\./)).toBeTruthy();
  });

  it("shows the corrected text when the server replaces a bad answer", async () => {
    await openApp("/", {
      "/api/chat/stream": () =>
        sse([
          { type: "meta", retrievalType: "semantic" },
          { type: "token", content: "He worked at Google." },
          { type: "replace", content: "Zed works at Acme Labs." },
          { type: "done", fullContent: "Zed works at Acme Labs." },
        ]),
    });
    await ask("where does he work in general?");
    expect(await screen.findByText(/Zed works at Acme Labs\./)).toBeTruthy();
    expect(screen.queryByText(/worked at Google/)).toBeNull();
  });

  it("explains a rate limit (429) politely", async () => {
    await openApp("/", { "/api/chat/stream": () => json({ type: "error", content: "" }, 429) });
    await ask("anything about him?");
    expect(await screen.findByText(/message limit for this hour/)).toBeTruthy();
  });

  it("falls back to the built-in answers when the server is unreachable", async () => {
    await openApp("/", { "/api/chat/stream": () => { throw new Error("network down"); } });
    await ask("what is his email?");
    expect(await screen.findByText(/pranavvanjari856@gmail\.com/, {}, { timeout: 4000 })).toBeTruthy();
  });
});

describe("portfolio page", () => {
  it("shows exactly the eight sections, with the data in each", async () => {
    await openApp("/portfolio");
    const headings = (await screen.findAllByRole("heading", { level: 2 })).map(h => h.textContent);
    expect(headings).toEqual(["About Me", "Skills", "Projects", "AI Expertise", "Education", "Certifications", "Problem Solving", "Contact"]);
    // About
    expect(screen.getByText(/Career goals/)).toBeTruthy();
    // Skills: four groups
    for (const group of ["Languages", "Frameworks", "Databases", "Tools"]) expect(screen.getAllByText(group).length).toBeGreaterThan(0);
    // Projects: all four, linked to their repositories
    for (const p of bundledSite.projects.featured) expect(screen.getAllByText(p.title).length).toBeGreaterThan(0);
    expect(document.querySelector('a[href="https://github.com/pranavvanjari111/ChatMe"]')).toBeTruthy();
    // AI expertise, education (BE / HSC / SSC with scores), certifications, problem solving
    expect(screen.getByText("Multi-Agent Systems")).toBeTruthy();
    expect(screen.getByText("8.30/10 CGPA")).toBeTruthy();
    expect(screen.getByText("85%")).toBeTruthy();
    expect(screen.getByText("Data Science with Generative AI")).toBeTruthy();
    expect(screen.getAllByText("300+").length).toBeGreaterThanOrEqual(2); // header tile + LeetCode card
    expect(document.querySelector('a[href="https://www.codechef.com/users/pranavvv01"]')).toBeTruthy();
  });

  it("no longer has the removed sections or anyone's phone number", async () => {
    await openApp("/portfolio");
    await screen.findByRole("heading", { level: 2, name: "About Me" });
    for (const removed of ["Experience", "Game Dev", "Side Projects", "Awards", "Speaking"]) {
      expect(screen.queryByRole("heading", { level: 2, name: removed })).toBeNull();
    }
    expect(document.querySelector('a[href^="tel:"]')).toBeNull();
    expect(document.querySelector('a[href*="wa.me"]')).toBeNull();
  });

  it("contact has email, LinkedIn and GitHub, and the CV link points at the resume", async () => {
    await openApp("/portfolio");
    await screen.findByRole("heading", { level: 2, name: "About Me" });
    expect(document.querySelector(`a[href="mailto:${bundledSite.profile.email}"]`)).toBeTruthy();
    expect(document.querySelector(`a[href="${bundledSite.profile.linkedin}"]`)).toBeTruthy();
    expect(document.querySelector(`a[href="${bundledSite.profile.github}"]`)).toBeTruthy();
    const cv = document.querySelector(`a[href="${bundledSite.profile.cvUrl}"]`);
    expect(cv).toBeTruthy();
    expect(cv!.getAttribute("download")).toBe(bundledSite.profile.cvFilename);
  });
});

describe("home page sections", () => {
  it("the dossier lists the eight sections and each row asks its question", async () => {
    const calls = await openApp("/", {
      "/api/chat/stream": () => json({ type: "structured", content: "Certifications answer **ok**.", retrievalType: "keyword" }),
    });
    const rows = await screen.findAllByRole("button", { name: /Ask about this section/ });
    expect(rows.length).toBeGreaterThanOrEqual(8);
    const certs = rows.find(r => r.getAttribute("aria-label")!.startsWith("Certifications"))!;
    await userEvent.click(certs);
    expect(await screen.findByText(/Certifications answer/)).toBeTruthy();
    const sent = JSON.parse(calls.find(c => c.url === "/api/chat/stream")!.init!.body as string);
    expect(sent.messages.at(-1).content).toBe("What certifications does he have?");
  });
});

describe("admin dashboard", () => {
  const admin = (password: string) => ({
    "/api/admin/verify": (_: string, init?: RequestInit) => json({ valid: JSON.parse(init!.body as string).password === password }),
    "/api/admin/stats": (_: string, init?: RequestInit) => {
      expect((init!.headers as Record<string, string>)["x-admin-password"]).toBe(password);
      return json({ totalEvents: 42, totalVisitors: 7, cvDownloads: 3, chatMessages: 11, chipClicks: 5 });
    },
    "/api/admin/visitors": () => json([{ ip: "1.2.3.4", country: "India", visitCount: 6, firstVisit: "2026-11-01T00:00:00Z", lastVisit: "2026-11-29T00:00:00Z" }]),
    "/api/admin/top-questions": () => json([{ data: "What is his role?", count: 4 }]),
    "/api/admin/recent-events": () => json([{ event: "chat_message", data: "hi", ip: "1.2.3.4", createdAt: "2026-11-29T10:00:00Z" }]),
    "/api/admin/daily-traffic": () => json([{ date: "2026-11-29", events: 9 }]),
  });

  it("rejects a wrong password", async () => {
    await openApp("/admin", admin("s3cret"));
    await userEvent.type(await screen.findByPlaceholderText("Password"), "nope");
    await userEvent.click(screen.getByText("Access Dashboard"));
    expect(await screen.findByText("Invalid password")).toBeTruthy();
  });

  it("logs in and shows the analytics", async () => {
    await openApp("/admin", admin("s3cret"));
    await userEvent.type(await screen.findByPlaceholderText("Password"), "s3cret");
    await userEvent.click(screen.getByText("Access Dashboard"));
    expect(await screen.findByText("42")).toBeTruthy(); // Total Events
    expect(await screen.findByText("India")).toBeTruthy(); // visitor table
    expect(await screen.findByText("What is his role?")).toBeTruthy(); // top questions
  });
});
