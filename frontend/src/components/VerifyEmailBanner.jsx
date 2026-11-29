import { useState } from 'react';
import { USE_API, getErrorMessage } from '../api/axios';
import { useAuth } from '../context/AuthContext';
import { resendVerification } from '../services/authService';

/** Reminds unverified students to confirm their college email (with a resend button). */
export default function VerifyEmailBanner({ compact = false }) {
  const { user } = useAuth();
  const [state, setState] = useState({ sending: false, message: '', error: false });

  if (!USE_API || !user || user.isEmailVerified || user.isAdmin) return null;

  const resend = async () => {
    setState({ sending: true, message: '', error: false });
    try {
      const { detail } = await resendVerification();
      setState({ sending: false, message: detail, error: false });
    } catch (err) {
      setState({ sending: false, message: getErrorMessage(err, 'Could not send the email.'), error: true });
    }
  };

  const required = user.emailVerificationRequired;
  return (
    <div className={`alert ${required ? 'alert-warning' : 'alert-info'} d-flex gap-3 align-items-start ${compact ? 'py-2' : ''}`} role="status">
      <i className="bi bi-envelope-exclamation fs-4" />
      <div className="flex-grow-1">
        <strong className="d-block">Verify your college email</strong>
        <span className="small">
          {required
            ? 'You need to verify your email before you can sell, buy or message other students. '
            : 'Verified students get a badge and more trust from buyers. '}
          We sent a link to <strong>{user.email}</strong>.
        </span>
        {state.message && <div className={`small mt-1 ${state.error ? 'text-danger' : 'text-success'}`}>{state.message}</div>}
      </div>
      <button type="button" className="btn btn-sm btn-outline-dark text-nowrap" onClick={resend} disabled={state.sending}>
        {state.sending ? 'Sending…' : 'Resend link'}
      </button>
    </div>
  );
}
