/** AIExpertiseSection — RAG, LLMs, LangGraph, AI agents, multi-agent systems. */
import { AI_EXPERTISE } from "@/data/portfolio";

export function AIExpertiseSection() {
  return (
    <div className="space-y-3">
      {AI_EXPERTISE.map((item) => (
        <div key={item.title} className="rounded-lg border border-border p-4">
          <h3 className="scaled-heading font-semibold text-foreground">{item.title}</h3>
          <p className="scaled-body mt-1.5 text-muted-foreground">{item.description}</p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {item.tools.map((tool) => (
              <span key={tool} className="scaled-xs rounded bg-muted px-1.5 py-0.5 font-mono text-muted-foreground">{tool}</span>
            ))}
          </div>
          {item.usedIn.length > 0 && (
            <p className="scaled-xs mt-3 font-mono text-muted-foreground">
              Used in: <span className="text-foreground">{item.usedIn.join(" · ")}</span>
            </p>
          )}
        </div>
      ))}
    </div>
  );
}
