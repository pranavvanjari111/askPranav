/**
 * ProfileAvatar — the single studio portrait used across the site.
 * Served from /avatar as small WebP files; the browser picks the size it needs.
 * File names come from the profile: {avatarBase}-96.webp, -320, -640, -960.
 */
import { cn } from "@/lib/utils";
import { PROFILE } from "@/data/portfolio";

interface ProfileAvatarProps {
  /** Rendered width and height in CSS pixels */
  size: number;
  className?: string;
}

export function ProfileAvatar({ size, className }: ProfileAvatarProps) {
  const base = PROFILE.avatarBase;
  return (
    <img
      src={`${base}-320.webp`}
      srcSet={`${base}-96.webp 96w, ${base}-320.webp 320w, ${base}-640.webp 640w`}
      sizes={`${size}px`}
      width={size}
      height={size}
      alt={PROFILE.name}
      decoding="async"
      className={cn("shrink-0 bg-muted object-cover", className)}
      style={{ width: size, height: size }}
    />
  );
}
