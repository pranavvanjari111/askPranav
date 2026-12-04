/** ProblemSolvingSection — LeetCode and CodeChef profiles plus the DSA topics practised. */
import { ExternalLink } from "lucide-react";
import { PROBLEM_SOLVING } from "@/data/portfolio";

export function ProblemSolvingSection() {
  return (
    <div className="space-y-5">
      <p className="scaled-body text-foreground">{PROBLEM_SOLVING.summary}</p>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {PROBLEM_SOLVING.platforms.map((p) => (
          <a
            key={p.name}
            href={p.url}
            target="_blank"
            rel="noopener noreferrer"
            className="group rounded-lg border border-border p-4 transition-colors hover:border-foreground"
          >
            <div className="flex items-center justify-between gap-2">
              <h3 className="scaled-heading font-semibold text-foreground">{p.name}</h3>
              <ExternalLink size={14} aria-hidden className="text-muted-foreground transition-colors group-hover:text-foreground" />
            </div>
            <p className="mt-2 font-mono text-2xl font-bold text-accent">{p.stat}</p>
            <p className="scaled-xs font-mono text-muted-foreground">{p.statLabel}</p>
            <p className="scaled-xs mt-2 font-mono text-muted-foreground">@{p.handle}</p>
          </a>
        ))}
      </div>
      <div>
        <p className="scaled-xs mb-2 font-mono uppercase tracking-wider text-muted-foreground">DSA topics</p>
        <div className="flex flex-wrap gap-2">
          {PROBLEM_SOLVING.topics.map((topic) => (
            <span key={topic} className="scaled-sm rounded-md border border-border px-2.5 py-1 font-mono text-foreground">{topic}</span>
          ))}
        </div>
      </div>
    </div>
  );
}
