import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import AuthLayout from '../components/AuthLayout';
import { verifyEmail } from '../services/authService';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../api/axios';

/** /verify-email?uid=…&token=… – opened from the link in the welcome email. */
export default function VerifyEmail() {
  const [params] = useSearchParams();
  const { isAuthenticated, refreshUser } = useAuth();
  const [state, setState] = useState({ status: 'loading', message: '' });

  useEffect(() => {
    const uid = params.get('uid');
    const token = params.get('token');
    if (!uid || !token) {
      setState({ status: 'error', message: 'This verification link is incomplete. Open the link from your email again.' });
      return;
    }
    verifyEmail(uid, token)
      .then(({ detail, user }) => {
        refreshUser(user);
        setState({ status: 'success', message: detail });
      })
      .catch((err) => setState({ status: 'error', message: getErrorMessage(err, 'This verification link is invalid or has expired.') }));
  }, [params, refreshUser]);

  return (
    <AuthLayout title="Email verification" subtitle="Confirming your college email address.">
      <div className="text-center py-3" aria-live="polite">
        {state.status === 'loading' && <><span className="spinner-border text-primary mb-3" /><p>Verifying…</p></>}
        {state.status === 'success' && (
          <>
            <span className="avatar avatar-lg mb-3" style={{ background: '#dcfce7', color: '#16a34a' }}><i className="bi bi-patch-check" /></span>
            <h2 className="h5">You&apos;re verified!</h2>
            <p className="text-muted-cc">{state.message}</p>
            <Link to={isAuthenticated ? '/sell' : '/login'} className="btn btn-primary">{isAuthenticated ? 'Sell your first item' : 'Log in'}</Link>
          </>
        )}
        {state.status === 'error' && (
          <>
            <span className="avatar avatar-lg mb-3" style={{ background: '#fee2e2', color: '#dc2626' }}><i className="bi bi-x-lg" /></span>
            <h2 className="h5">Link not valid</h2>
            <p className="text-muted-cc">{state.message}</p>
            <Link to="/dashboard" className="btn btn-primary">Request a new link from your dashboard</Link>
          </>
        )}
      </div>
    </AuthLayout>
  );
}
