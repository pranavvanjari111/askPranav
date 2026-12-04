/*
 * The four major projects shown on the Portfolio page.
 * Content comes from /data/projects.json (see data/siteData.ts for how it is refreshed from the API).
 *
 * `demoUrl` is a live site; `repoUrl` is a public repository. A project with neither is shown
 * without a link; set `isPrivate` when the code is in a private repository.
 */

import projectsJson from "@data/projects.json";

export interface FeaturedProject {
  title: string;
  description: string;
  tags: string[];
  tech: string[];
  image: string;
  /** Live site, when one is up */
  demoUrl?: string;
  /** Public repository; omitted for private ones */
  repoUrl?: string;
  /** True when the code is in a private repository */
  isPrivate?: boolean;
}

export const FEATURED_PROJECTS: FeaturedProject[] = [...(projectsJson.featured as FeaturedProject[])];
