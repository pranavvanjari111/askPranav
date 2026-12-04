/** AboutSection — introduction, professional summary and career goals. */
import { ABOUT } from "@/data/portfolio";

const LABEL_CLASSES = "scaled-xs mb-2 font-mono uppercase tracking-wider text-muted-foreground";

export function AboutSection() {
  return (
    <div className="space-y-6">
      <div>
        <p className={LABEL_CLASSES}>Introduction</p>
        <div className="space-y-3">
          {ABOUT.introduction.map((p) => (
            <p key={p} className="scaled-body text-foreground">{p}</p>
          ))}
        </div>
      </div>
      <div>
        <p className={LABEL_CLASSES}>Professional summary</p>
        <div className="space-y-3">
          {ABOUT.summary.map((p) => (
            <p key={p} className="scaled-body text-foreground">{p}</p>
          ))}
        </div>
      </div>
      <div>
        <p className={LABEL_CLASSES}>Career goals</p>
        <ul className="space-y-2">
          {ABOUT.careerGoals.map((goal) => (
            <li key={goal} className="scaled-body flex gap-3 text-foreground">
              <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-accent" aria-hidden />
              <span>{goal}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
