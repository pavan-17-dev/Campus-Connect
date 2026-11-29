import { useState } from 'react';
import { PasswordField } from './FormField';
import { useToast } from '../context/ToastContext';
import { getErrorMessage, getFieldErrors } from '../api/axios';
import { changePassword } from '../services/authService';

/** POST /api/auth/change-password/ */
export default function ChangePasswordForm() {
  const toast = useToast();
  const [values, setValues] = useState({ current: '', next: '', confirm: '' });
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const set = (k) => (e) => setValues((v) => ({ ...v, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (!values.current) errs.current = 'Enter your current password.';
    if (values.next.length < 8) errs.next = 'New password must be at least 8 characters.';
    else if (!/[A-Za-z]/.test(values.next) || !/\d/.test(values.next)) errs.next = 'Include at least one letter and one number.';
    if (values.confirm !== values.next) errs.confirm = 'Passwords do not match.';
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setSaving(true);
    try {
      await changePassword(values.current, values.next);
      toast('Password changed');
      setValues({ current: '', next: '', confirm: '' });
    } catch (err) {
      setErrors(getFieldErrors(err, { current_password: 'current', new_password: 'next' }));
      toast(getErrorMessage(err, 'Could not change your password.'), 'danger');
    } finally {
      setSaving(false);
    }
  };

  return (
    <form className="cc-card cc-card-pad mt-4" onSubmit={submit} noValidate>
      <h2 className="h6 mb-3"><i className="bi bi-shield-lock me-2" />Change password</h2>
      <div className="row g-3">
        <div className="col-md-4"><PasswordField id="cp-current" label="Current password" autoComplete="current-password" value={values.current} onChange={set('current')} error={errors.current} /></div>
        <div className="col-md-4"><PasswordField id="cp-new" label="New password" autoComplete="new-password" value={values.next} onChange={set('next')} error={errors.next} /></div>
        <div className="col-md-4"><PasswordField id="cp-confirm" label="Confirm new password" autoComplete="new-password" value={values.confirm} onChange={set('confirm')} error={errors.confirm} /></div>
      </div>
      <div className="text-end">
        <button type="submit" className="btn btn-outline-primary" disabled={saving}>{saving ? 'Saving…' : 'Update password'}</button>
      </div>
    </form>
  );
}
