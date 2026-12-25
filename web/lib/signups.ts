/** Nobody new gets an account unless SIGNUPS_PAUSED is 0. */
export const signupsPaused = () => process.env.SIGNUPS_PAUSED?.trim() !== "0";

export const PAUSED = "New sign-ups are paused. If you already have an account, sign in.";
