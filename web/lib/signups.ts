/** Nobody new gets an account unless SIGNUPS_PAUSED is 0. */
export const signupsPaused = () => process.env.SIGNUPS_PAUSED?.trim() !== "0";

export const PAUSED = "New sign-ups are paused. If you already have an account, sign in.";

/** When the pause began, in seconds: 25 December 2026, 07:00 UTC. */
export const PAUSED_SINCE = Date.UTC(2026, 11, 25, 7) / 1000;
