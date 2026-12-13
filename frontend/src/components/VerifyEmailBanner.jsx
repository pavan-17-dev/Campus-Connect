import { useState } from 'react';
import { USE_API, getErrorMessage } from '../api/axios';
import { useAuth } from '../context/AuthContext';
import { fetchProfile, resendVerification } from '../services/authService';

/** True when the backend requires this student to verify their college email before selling, buying or messaging. */
export const needsEmailVerification = (user) =>
  Boolean(USE_API && user && user.emailVerificationRequired && !user.isEmailVerified && !user.isAdmin);

/** Reminds unverified students to confirm their college email (resend the link, or refresh once verified). */
export default function VerifyEmailBanner({ compact = false }) {
  const { user, refreshUser } = useAuth();
  const [state, setState] = useState({ busy: '', message: '', error: false });

  if (!USE_API || !user || user.isEmailVerified || user.isAdmin) return null;

  const resend = async () => {
    setState({ busy: 'resend', message: '', error: false });
    try {
      const { detail } = await resendVerification();
      setState({ busy: '', message: detail, error: false });
    } catch (err) {
      setState({ busy: '', message: getErrorMessage(err, 'Could not send the email.'), error: true });
    }
  };

  // The link may have been opened on another device or tab: ask the server.
  const recheck = async () => {
    setState({ busy: 'check', message: '', error: false });
    try {
      const fresh = await fetchProfile();
      refreshUser(fresh);
      if (!fresh?.isEmailVerified) setState({ busy: '', message: 'Not verified yet. Open the link in the email first.', error: true });
    } catch (err) {
      setState({ busy: '', message: getErrorMessage(err, 'Could not check right now.'), error: true });
    }
  };

  const required = user.emailVerificationRequired;
  return (
    <div className={`alert ${required ? 'alert-warning' : 'alert-info'} d-flex flex-wrap gap-3 align-items-start ${compact ? 'py-2 small' : ''}`} role="status">
      <i className={`bi bi-envelope-exclamation ${compact ? 'fs-5' : 'fs-4'}`} />
      <div className="flex-grow-1" style={{ minWidth: '12rem' }}>
        <strong className="d-block">Verify your college email</strong>
        <span className="small">
          {required
            ? 'Verify your email to sell, buy or message other students. '
            : 'Verified students get a badge and more trust from buyers. '}
          We sent a link to <strong>{user.email}</strong> (check the spam folder too).
        </span>
        {state.message && <div className={`small mt-1 ${state.error ? 'text-danger' : 'text-success'}`}>{state.message}</div>}
      </div>
      <div className="d-flex gap-2 flex-wrap">
        <button type="button" className="btn btn-sm btn-outline-dark text-nowrap" onClick={resend} disabled={!!state.busy}>
          {state.busy === 'resend' ? 'Sending…' : 'Resend link'}
        </button>
        <button type="button" className="btn btn-sm btn-link text-nowrap px-1" onClick={recheck} disabled={!!state.busy}>
          {state.busy === 'check' ? 'Checking…' : "I've verified"}
        </button>
      </div>
    </div>
  );
}
