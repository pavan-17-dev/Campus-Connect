import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import AuthLayout from '../components/AuthLayout';
import { PasswordField } from '../components/FormField';
import { confirmPasswordReset } from '../services/authService';
import { useToast } from '../context/ToastContext';
import { getErrorMessage, getFieldErrors } from '../api/axios';
import { passwordStrength } from '../utils/validation';

/** /reset-password?uid=…&token=… – opened from the "reset your password" email. */
export default function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [values, setValues] = useState({ password: '', confirm: '' });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const uid = params.get('uid');
  const token = params.get('token');

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (values.password.length < 8) errs.password = 'Password must be at least 8 characters.';
    if (values.confirm !== values.password) errs.confirm = 'Passwords do not match.';
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setSubmitting(true);
    setServerError('');
    try {
      await confirmPasswordReset(uid, token, values.password);
      toast('Password changed. Please log in.');
      navigate('/login', { state: { message: 'Your password has been reset. Log in with your new password.' } });
    } catch (err) {
      setErrors(getFieldErrors(err, { new_password: 'password' }));
      setServerError(getErrorMessage(err, 'This reset link is invalid or has expired.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (!uid || !token) {
    return (
      <AuthLayout title="Reset password" subtitle="This link is incomplete.">
        <p className="text-muted-cc">Open the link from your email again, or request a new one.</p>
        <Link to="/forgot-password" className="btn btn-primary">Request a new link</Link>
      </AuthLayout>
    );
  }

  const strength = values.password ? passwordStrength(values.password) : null;
  return (
    <AuthLayout title="Choose a new password" subtitle="Use at least 8 characters with letters and numbers.">
      <form onSubmit={submit} noValidate>
        {serverError && <div className="alert alert-danger py-2 small">{serverError}</div>}
        <PasswordField id="rp-password" label="New password" autoComplete="new-password" value={values.password} onChange={(e) => setValues((v) => ({ ...v, password: e.target.value }))} error={errors.password} />
        {strength && <small className={`d-block mb-3 mt-n2 text-${strength.tone}`}>Password strength: {strength.label}</small>}
        <PasswordField id="rp-confirm" label="Confirm new password" autoComplete="new-password" value={values.confirm} onChange={(e) => setValues((v) => ({ ...v, confirm: e.target.value }))} error={errors.confirm} />
        <button type="submit" className="btn btn-primary btn-lg w-100" disabled={submitting}>
          {submitting ? <><span className="spinner-border spinner-border-sm me-2" />Saving…</> : 'Reset password'}
        </button>
      </form>
    </AuthLayout>
  );
}
