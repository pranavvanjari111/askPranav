/*
 * Contextual follow-up suggestions based on the last topic discussed.
 * Shown after each AI response to keep the conversation flowing.
 * Topics and suggestions live in /data/chat.json.
 */

import { CHAT_CONFIG } from "@/data/portfolio";

/** Very short keywords ("ai", "hi") must match whole words, or "hi" would fire inside "this". */
function mentions(lowered: string, keyword: string): boolean {
  if (keyword.length <= 3) {
    return new RegExp(`\\b${keyword.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`).test(lowered);
  }
  return lowered.includes(keyword);
}

export function getFollowUps(lastQuery: string): string[] {
  const lower = lastQuery.toLowerCase();
  for (const topic of Object.values(CHAT_CONFIG.topics)) {
    if (topic.keywords.some(keyword => mentions(lower, keyword))) return topic.followUps;
  }
  return CHAT_CONFIG.defaultFollowUps;
}
