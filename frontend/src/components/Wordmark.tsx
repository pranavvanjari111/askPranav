/**
 * Wordmark — the brand logotype (e.g. askPranav). Always a plain link home; it never clears the chat.
 */
import { Link } from "wouter";
import { cn } from "@/lib/utils";
import { PROFILE } from "@/data/portfolio";
import { brandName } from "@/lib/brand";

interface WordmarkProps {
  className?: string;
}

export function Wordmark({ className }: WordmarkProps) {
  return (
    <Link
      href="/"
      aria-label={`${brandName()} home`}
      className={cn("font-mono text-foreground transition-opacity hover:opacity-70", className)}
    >
      {PROFILE.brand.prefix}<span className="text-accent">{PROFILE.nickname}</span>
    </Link>
  );
}
