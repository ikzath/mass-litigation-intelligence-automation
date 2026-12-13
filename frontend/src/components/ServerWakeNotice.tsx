import { useEffect, useState } from "react";
import { pendingColdStartSince, subscribeServerStatus } from "../api/client";

/** Show the notice only once a request has been pending this long. */
const SHOW_AFTER_MS = 2500;
/** Typical worst-case wake time on Render's free tier. */
const EXPECTED_MS = 50000;

/**
 * Full-width notice shown while the Render backend wakes from sleep.
 * Appears only when a request is slow AND the server hasn't answered
 * recently, so ordinary slow LLM calls don't trigger it.
 */
export default function ServerWakeNotice() {
  const [since, setSince] = useState<number | null>(pendingColdStartSince());
  const [now, setNow] = useState(Date.now());

  useEffect(() => subscribeServerStatus(() => setSince(pendingColdStartSince())), []);

  useEffect(() => {
    if (since === null) return;
    const id = setInterval(() => setNow(Date.now()), 500);
    return () => clearInterval(id);
  }, [since]);

  if (since === null) return null;
  const elapsed = now - since;
  if (elapsed < SHOW_AFTER_MS) return null;

  const secs = Math.floor(elapsed / 1000);
  const pct = Math.min(95, (elapsed / EXPECTED_MS) * 100);
  const overdue = elapsed > EXPECTED_MS;

  return (
    <div className="wake" role="status" aria-live="polite">
      <div className="wake-row">
        <span className="wake-spinner" aria-hidden="true" />
        <div>
          <b>The server is being restarted on Render.com.</b> This can take up to 50 seconds,
          please bear with us.
          <div className="wake-sub">
            {overdue
              ? `Still waking (${secs}s). It's taking longer than usual, but should be ready shortly.`
              : `Waiting ${secs}s. The page will load automatically once the server is up.`}
          </div>
        </div>
      </div>
      <div className="wake-bar" aria-hidden="true">
        <div className="wake-fill" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
