/**
 * Safe CV download — validates the PDF is accessible before triggering download.
 * If the file is missing or corrupted, shows a toast directing users to contact the portfolio owner.
 */

import { toast } from "sonner";
import { analytics } from "./analytics";
import { PROFILE } from "@/data/portfolio";

// Read at call time so they follow the profile (data/profile.json)
export const getCvUrl = () => PROFILE.cvUrl;
export const getCvFilename = () => PROFILE.cvFilename;

export async function downloadCV(e?: React.MouseEvent) {
  // Prevent the default <a> download behavior — we'll handle it manually
  if (e) e.preventDefault();

  analytics.cvDownload();

  try {
    const response = await fetch(getCvUrl(), { method: "HEAD" });

    if (!response.ok || !response.headers.get("content-type")?.includes("pdf")) {
      showFailureToast();
      return;
    }

    // File is valid — trigger the download
    const link = document.createElement("a");
    link.href = getCvUrl();
    link.download = getCvFilename();
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  } catch {
    showFailureToast();
  }
}

function showFailureToast() {
  toast.error("CV temporarily unavailable", {
    description: `Please reach ${PROFILE.nickname} directly for a copy — ${PROFILE.email} or LinkedIn.`,
    duration: 8000,
    action: {
      label: `Email ${PROFILE.nickname}`,
      onClick: () => window.open(`mailto:${PROFILE.email}?subject=Request for CV`, "_blank"),
    },
  });
}
