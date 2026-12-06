/**
 * Window events that tell the UI a session is about to be ended.
 * ApiClient (a plain service) dispatches them; SessionExpiryNotice renders them.
 */
export const SESSION_COUNTDOWN_EVENT = 'riderpro:session-countdown';
export const SESSION_COUNTDOWN_END_EVENT = 'riderpro:session-countdown-end';

export interface SessionCountdownDetail {
  reason: string;
  seconds: number;
}
