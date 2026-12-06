import { useEffect, useState } from 'react';
import {
  SESSION_COUNTDOWN_END_EVENT,
  SESSION_COUNTDOWN_EVENT,
  type SessionCountdownDetail,
} from '@/lib/sessionExpiryEvents';

/**
 * Shows the "Session Expiring" countdown before an automatic logout.
 * Driven by window events from ApiClient; all content is rendered by React,
 * so the server-supplied reason is escaped.
 */
export function SessionExpiryNotice() {
  const [countdown, setCountdown] = useState<SessionCountdownDetail | null>(null);

  useEffect(() => {
    const onCountdown = (event: Event) => {
      setCountdown((event as CustomEvent<SessionCountdownDetail>).detail);
    };
    const onEnd = () => setCountdown(null);

    window.addEventListener(SESSION_COUNTDOWN_EVENT, onCountdown);
    window.addEventListener(SESSION_COUNTDOWN_END_EVENT, onEnd);
    return () => {
      window.removeEventListener(SESSION_COUNTDOWN_EVENT, onCountdown);
      window.removeEventListener(SESSION_COUNTDOWN_END_EVENT, onEnd);
    };
  }, []);

  if (!countdown) return null;

  return (
    <div
      role="alert"
      className="fixed right-5 top-5 z-[9999] max-w-[300px] rounded-lg bg-red-600 px-5 py-4 text-sm text-white shadow-lg animate-in fade-in slide-in-from-right duration-300"
    >
      <div className="mb-1 font-semibold">Session Expiring</div>
      <div className="mb-2">{countdown.reason}</div>
      <div className="text-xs opacity-90">
        Logging out in <span>{countdown.seconds}</span> seconds...
      </div>
    </div>
  );
}
