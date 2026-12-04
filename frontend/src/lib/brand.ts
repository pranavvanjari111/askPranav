import { PROFILE } from "@/data/portfolio";

/** "askPranav": read at call time so it follows the profile loaded from the API. */
export const brandName = () => `${PROFILE.brand.prefix}${PROFILE.nickname}`;
