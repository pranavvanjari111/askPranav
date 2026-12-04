/**
 * SectionList — the portfolio's sections as a numbered rail (About Me ... Contact).
 * Each row asks the assistant about that section. Labels and prompts live in data/chat.json.
 */
import { SECTIONS } from "@/data/portfolio";
import { cn } from "@/lib/utils";

interface SectionListProps {
  onAsk: (prompt: string) => void;
}

export function SectionList({ onAsk }: SectionListProps) {
  const lastIndex = SECTIONS.length - 1;

  return (
    <ol>
      {SECTIONS.map((section, i) => (
        <li key={section.id}>
          <button
            type="button"
            onClick={() => onAsk(section.prompt)}
            aria-label={`${section.label}. Ask about this section`}
            className="flex w-full items-center gap-3 rounded-md px-2 py-2.5 text-left transition-colors hover:bg-muted lg:py-1.5"
          >
            {/* Dot and connecting line; the line runs through the row padding so it reads as one rail */}
            <span className="relative -my-2.5 flex w-2 shrink-0 items-center justify-center self-stretch lg:-my-1.5">
              <span
                className={cn(
                  "absolute w-px bg-foreground",
                  i === 0 ? "top-1/2" : "top-0",
                  i === lastIndex ? "bottom-1/2" : "bottom-0"
                )}
              />
              <span className={cn("relative h-2 w-2 rounded-full", i === 0 ? "bg-accent" : "bg-foreground")} />
            </span>
            <span className="scaled-sm min-w-0 flex-1 truncate font-medium text-foreground">{section.label}</span>
            <span className="scaled-xs shrink-0 font-mono text-muted-foreground">{String(i + 1).padStart(2, "0")}</span>
          </button>
        </li>
      ))}
    </ol>
  );
}
