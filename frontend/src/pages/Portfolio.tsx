/*
 * ============================================================================
 * Portfolio Page — the traditional view: About Me, Skills, Projects, AI Expertise,
 * Education, Certifications, Problem Solving and Contact.
 * Sticky contents list on desktop, collapsible sections, and the same avatar,
 * metric tiles and CV button as the home page. Text follows the font size toggle.
 * ============================================================================
 */

import { useEffect, useRef, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Link } from "wouter";
import { ArrowUp, Menu } from "lucide-react";
import { EDUCATION, HEADLINE_HIGHLIGHTS, PROFILE, SECTIONS, SKILLS, availabilityLine } from "@/data/portfolio";
import { FEATURED_PROJECTS } from "@/data/projects";
import { DownloadCVLink } from "@/components/DownloadCVLink";
import FontScaleToggle from "@/components/FontScaleToggle";
import { ProfileAvatar } from "@/components/ProfileAvatar";
import { MetricTile } from "@/components/MetricTile";
import ThemeToggle from "@/components/ThemeToggle";
import { Wordmark } from "@/components/Wordmark";
import { usePageTitle } from "@/hooks/usePageTitle";
import { AboutSection } from "@/components/portfolio/AboutSection";
import { AIExpertiseSection } from "@/components/portfolio/AIExpertiseSection";
import { CertificationsSection } from "@/components/portfolio/CertificationsSection";
import { ContactSection } from "@/components/portfolio/ContactSection";
import { FeaturedProjectCard } from "@/components/portfolio/FeaturedProjectCard";
import { PortfolioSection } from "@/components/portfolio/PortfolioSection";
import { ProblemSolvingSection } from "@/components/portfolio/ProblemSolvingSection";
import { cn } from "@/lib/utils";
import { brandName } from "@/lib/brand";

const GRAIN_TEXTURE = `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E")`;

const SKILL_GROUPS = [
  { category: "language", label: "Languages" },
  { category: "framework", label: "Frameworks" },
  { category: "database", label: "Databases" },
  { category: "tool", label: "Tools" },
];

const ENTRY_CLASSES = "border-b border-border py-4 first:pt-0 last:border-0 last:pb-0";
const FAB_CLASSES =
  "flex h-11 w-11 items-center justify-center rounded-full bg-foreground text-background shadow-lg transition-transform hover:scale-105 active:scale-95";

/** What each section shows, by id (the ids, order and labels come from data/chat.json) */
const SECTION_CONTENT: Record<string, () => ReactNode> = {
  about: () => <AboutSection />,
  skills: () => (
    <div className="space-y-4">
      {SKILL_GROUPS.map(({ category, label }) => (
        <div key={category}>
          <p className="scaled-xs mb-2 font-mono uppercase tracking-wider text-muted-foreground">{label}</p>
          <div className="flex flex-wrap gap-2">
            {SKILLS.filter((s) => s.category === category).map((s) => (
              <span key={s.name} className="scaled-sm rounded-md border border-border px-2.5 py-1 font-mono text-foreground">
                {s.name}
              </span>
            ))}
          </div>
        </div>
      ))}
    </div>
  ),
  projects: () => (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      {FEATURED_PROJECTS.map((project) => (
        <FeaturedProjectCard key={project.title} project={project} />
      ))}
    </div>
  ),
  "ai-expertise": () => <AIExpertiseSection />,
  education: () => (
    <>
      {EDUCATION.map((edu) => (
        <div key={edu.school} className={ENTRY_CLASSES}>
          <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h3 className="scaled-heading font-semibold text-foreground">{edu.school}</h3>
            <span className="scaled-xs whitespace-nowrap font-mono text-muted-foreground">{edu.year}</span>
          </div>
          <p className="scaled-sm mt-0.5 text-muted-foreground">{edu.degree}</p>
          {edu.score && <p className="scaled-xs mt-1 font-mono text-foreground">{edu.score}</p>}
        </div>
      ))}
    </>
  ),
  certifications: () => <CertificationsSection />,
  "problem-solving": () => <ProblemSolvingSection />,
  contact: () => <ContactSection />,
};

export default function Portfolio() {
  const [activeSection, setActiveSection] = useState(SECTIONS[0]?.id ?? "about");
  const [showBackToTop, setShowBackToTop] = useState(false);
  const [showMobileNav, setShowMobileNav] = useState(false);
  const [openSections, setOpenSections] = useState<Record<string, boolean>>(() =>
    Object.fromEntries(SECTIONS.map(({ id }) => [id, true]))
  );

  // A closed section that the reader asked to jump to; scrolled to once it has opened
  const pendingJumpRef = useRef<string | null>(null);
  usePageTitle(`Portfolio — ${brandName()}`);

  const toggleSection = (id: string) => {
    pendingJumpRef.current = null;
    setOpenSections((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const scrollToSection = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  // Jumping to a closed section opens it first, so the reader never lands on a closed heading.
  // The scroll waits for the section to finish opening: scrolling while it grows gets cancelled.
  const jumpToSection = (id: string) => {
    setShowMobileNav(false);
    if (openSections[id]) {
      pendingJumpRef.current = null;
      scrollToSection(id);
      return;
    }
    pendingJumpRef.current = id;
    setOpenSections((prev) => ({ ...prev, [id]: true }));
  };

  const handleSectionOpened = (id: string) => {
    if (pendingJumpRef.current !== id) return;
    pendingJumpRef.current = null;
    scrollToSection(id);
  };

  // Track scroll position for back-to-top button
  useEffect(() => {
    const handleScroll = () => setShowBackToTop(window.scrollY > 400);
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  // Track active section on scroll
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) setActiveSection(entry.target.id);
        }
      },
      { rootMargin: "-20% 0px -60% 0px" }
    );
    SECTIONS.forEach(({ id }) => {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    });
    return () => observer.disconnect();
  }, []);

  return (
    <div className="relative flex min-h-screen flex-col">
      {/* Background grain */}
      <div className="pointer-events-none fixed inset-0 z-0 opacity-[0.015]" style={{ backgroundImage: GRAIN_TEXTURE }} />

      {/* Header */}
      <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center justify-between gap-3 border-b border-border bg-card px-4 sm:px-6">
        <div className="flex min-w-0 items-center gap-3">
          <Wordmark className="text-xl" />
          <span className="font-mono text-[13px] text-muted-foreground">
            / <span className="text-foreground">Portfolio</span>
          </span>
        </div>
        <div className="flex shrink-0 items-center gap-2 sm:gap-4">
          <Link href="/" className="hidden font-mono text-[13px] text-foreground underline-offset-4 hover:underline sm:inline">
            Chat with {brandName()}
          </Link>
          <DownloadCVLink variant="outline" className="hidden sm:inline-flex" />
          <FontScaleToggle />
          <ThemeToggle />
        </div>
      </header>

      {/* Main layout: contents list + content */}
      <div className="relative z-10 flex flex-1">
        <aside className="sticky top-14 hidden h-[calc(100vh-3.5rem)] w-48 shrink-0 overflow-y-auto border-r border-border px-3 py-8 md:block">
          <p className="mb-3 px-2 font-mono text-xs uppercase tracking-wider text-muted-foreground">Contents</p>
          <nav className="space-y-0.5">
            {SECTIONS.map(({ id, label }) => (
              <button
                key={id}
                type="button"
                onClick={() => jumpToSection(id)}
                className={cn(
                  "block w-full rounded-r border-l-2 px-2 py-2 text-left font-mono text-[13px] transition-colors",
                  activeSection === id
                    ? "border-accent bg-muted font-bold text-foreground"
                    : "border-transparent text-muted-foreground hover:text-foreground"
                )}
              >
                {label}
              </button>
            ))}
          </nav>
        </aside>

        <div className="min-w-0 flex-1 px-4 sm:px-6">
          <main className="mx-auto w-full max-w-3xl pb-16 pt-8 sm:pt-12">
            {/* Profile header */}
            <div className="flex items-center gap-4">
              <ProfileAvatar size={80} className="rounded-xl border border-border" />
              <div className="min-w-0">
                <h1 className="scaled-lg text-foreground">{PROFILE.name}</h1>
                <p className="scaled-sm mt-0.5 text-muted-foreground">{PROFILE.title}</p>
                <p className="scaled-xs mt-1.5 flex items-center gap-2 font-mono text-foreground">
                  <span className="h-2 w-2 shrink-0 rounded-full bg-green-600" aria-hidden />
                  {availabilityLine()}
                </p>
              </div>
            </div>

            {/* Key metrics */}
            <div className="mb-8 mt-6 grid grid-cols-2 gap-2 sm:grid-cols-4">
              {HEADLINE_HIGHLIGHTS.map((h) => (
                <MetricTile key={h.metric} metric={h.metric} label={h.label} />
              ))}
            </div>

            {SECTIONS.map(({ id, label }) => (
              <PortfolioSection key={id} id={id} title={label} isOpen={openSections[id]} onToggle={() => toggleSection(id)} onOpened={handleSectionOpened}>
                {SECTION_CONTENT[id]?.()}
              </PortfolioSection>
            ))}
          </main>
        </div>
      </div>

      {/* Small screens: CV and chat stay one tap away */}
      <div className="sticky bottom-0 z-20 flex shrink-0 gap-3 border-t border-border bg-background px-4 py-3 sm:hidden">
        <DownloadCVLink variant="primary" className="flex-1" />
        <Link
          href="/"
          className="inline-flex h-11 items-center justify-center rounded-lg border border-foreground px-5 font-mono text-sm text-foreground transition-colors hover:bg-muted active:scale-[0.98]"
        >
          Chat
        </Link>
      </div>

      {/* Section menu — small screens only */}
      <div className="fixed bottom-24 left-4 z-30 md:hidden">
        <button
          type="button"
          onClick={() => setShowMobileNav(!showMobileNav)}
          aria-label="Jump to section"
          aria-expanded={showMobileNav}
          className={FAB_CLASSES}
        >
          <Menu size={18} aria-hidden />
        </button>
        <AnimatePresence>
          {showMobileNav && (
            <motion.div
              initial={{ opacity: 0, y: 10, scale: 0.95 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 10, scale: 0.95 }}
              transition={{ duration: 0.15 }}
              className="absolute bottom-14 left-0 min-w-[168px] rounded-lg border border-border bg-background px-1 py-2 shadow-xl"
            >
              {SECTIONS.map(({ id, label }) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => jumpToSection(id)}
                  className={cn(
                    "block w-full rounded px-3 py-2 text-left font-mono text-[13px] transition-colors",
                    activeSection === id ? "bg-muted font-bold text-foreground" : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  {label}
                </button>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Back to top */}
      <AnimatePresence>
        {showBackToTop && (
          <motion.button
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            transition={{ duration: 0.15 }}
            onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
            aria-label="Back to top"
            className={cn(FAB_CLASSES, "fixed bottom-24 right-4 z-30 sm:bottom-8 sm:right-8")}
          >
            <ArrowUp size={18} aria-hidden />
          </motion.button>
        )}
      </AnimatePresence>
    </div>
  );
}
