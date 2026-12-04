/** CertificationsSection — courses and certifications. */
import { Award } from "lucide-react";
import { CERTIFICATIONS } from "@/data/portfolio";

export function CertificationsSection() {
  return (
    <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2">
      {CERTIFICATIONS.map((cert) => (
        <li key={`${cert.issuer}-${cert.title}`} className="flex items-start gap-3 rounded-lg border border-border p-4">
          <Award size={18} aria-hidden className="mt-0.5 shrink-0 text-accent" />
          <div className="min-w-0">
            <h3 className="scaled-heading font-semibold text-foreground">{cert.title}</h3>
            <p className="scaled-sm mt-0.5 text-muted-foreground">
              {cert.issuer}
              {cert.note && <span className="font-mono"> · {cert.note}</span>}
            </p>
          </div>
        </li>
      ))}
    </ul>
  );
}
