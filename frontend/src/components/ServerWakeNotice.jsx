import { useEffect, useState } from 'react';
import './ServerWakeNotice.css';

// Shown while a request takes longer than usual, which on free hosting almost always
// means the server was asleep and is starting up (see api/axios.js).
export default function ServerWakeNotice() {
  const [slow, setSlow] = useState(0);

  useEffect(() => {
    const onSlow = (event) => setSlow(event.detail || 0);
    window.addEventListener('cc:slow-requests', onSlow);
    return () => window.removeEventListener('cc:slow-requests', onSlow);
  }, []);

  if (!slow) return null;
  return (
    <div className="cc-wake" role="status" aria-live="polite">
      <span className="spinner-border spinner-border-sm text-primary flex-shrink-0" aria-hidden="true" />
      <div>
        <strong className="d-block">Waking up the server…</strong>
        <span>It sleeps when nobody uses it, so the first page can take up to a minute.</span>
      </div>
    </div>
  );
}
