/** ContactSection — email, LinkedIn and GitHub. */
import { Github, Linkedin, Mail } from "lucide-react";
import { PROFILE } from "@/data/portfolio";

const LINK_CLASSES =
  "scaled-sm inline-flex items-center gap-2 rounded-full border border-border px-3.5 py-2 font-mono text-foreground transition-colors hover:border-foreground";

export function ContactSection() {
  return (
    <div className="flex flex-wrap gap-2">
      <a href={`mailto:${PROFILE.email}`} className={LINK_CLASSES}>
        <Mail size={15} aria-hidden />
        {PROFILE.email}
      </a>
      <a href={PROFILE.linkedin} target="_blank" rel="noopener noreferrer" className={LINK_CLASSES}>
        <Linkedin size={15} aria-hidden />
        LinkedIn
      </a>
      <a href={PROFILE.github} target="_blank" rel="noopener noreferrer" className={LINK_CLASSES}>
        <Github size={15} aria-hidden />
        GitHub
      </a>
    </div>
  );
}
