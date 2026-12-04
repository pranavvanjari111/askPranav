import profile from "@data/profile.json";
import about from "@data/about.json";
import skills from "@data/skills.json";
import education from "@data/education.json";
import certifications from "@data/certifications.json";
import aiExpertise from "@data/ai_expertise.json";
import problemSolving from "@data/problem_solving.json";
import highlights from "@data/highlights.json";
import projects from "@data/projects.json";
import chat from "@data/chat.json";

export const bundledSite = {
  profile, about, skills, education, certifications, ai_expertise: aiExpertise,
  problem_solving: problemSolving, highlights, projects, chat,
};

export const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

/** A text/event-stream response that delivers the given events one chunk at a time. */
export function sse(events: object[]) {
  const enc = new TextEncoder();
  const stream = new ReadableStream({
    start(controller) {
      for (const e of events) controller.enqueue(enc.encode(`data: ${JSON.stringify(e)}\n\n`));
      controller.close();
    },
  });
  return new Response(stream, { status: 200, headers: { "content-type": "text/event-stream" } });
}

type Handler = (url: string, init?: RequestInit) => Response | Promise<Response>;

/** Replaces fetch with a router keyed by URL path (query string ignored). Unknown paths fail loudly. */
export function mockApi(routes: Record<string, Handler>) {
  const calls: { url: string; init?: RequestInit }[] = [];
  globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    calls.push({ url, init });
    const handler = routes[url.split("?")[0]];
    if (!handler) throw new Error(`Unmocked fetch: ${url}`);
    return handler(url, init);
  }) as typeof fetch;
  return calls;
}
