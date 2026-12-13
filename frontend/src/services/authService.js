import api, { USE_API, tokenStorage } from '../api/axios';
import { normalizeUser } from '../api/normalize';

const delay = (ms = 600) => new Promise((r) => setTimeout(r, ms));
const USER_KEY = 'cc_user';

/** POST /api/auth/login/ → { access, refresh, user } */
export const login = async ({ email, password, remember }) => {
  if (USE_API) {
    const { data } = await api.post('/auth/login/', { email, password });
    tokenStorage.set(data, remember);
    return normalizeUser(data.user);
  }
  await delay();
  if (password.length < 6) throw new Error('Invalid email or password.');
  const user = {
    id: 1,
    fullName: email.split('@')[0].replace(/[._]/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
    email,
    college: 'BMS College of Engineering',
    studentId: '1BM25CS000',
    isAdmin: email.startsWith('admin'),
    joined: new Date().toISOString(),
  };
  tokenStorage.set({ access: 'demo-access-token', refresh: 'demo-refresh-token' }, remember);
  return user;
};

/**
 * POST /api/auth/register/ → { user, access, refresh }.
 * The new student is logged in straight away; a verification link is emailed.
 * Returns { user, loggedIn }.
 */
export const register = async (values) => {
  if (USE_API) {
    const { data } = await api.post('/auth/register/', {
      full_name: values.fullName,
      email: values.email,
      college: values.college,
      student_id: values.studentId,
      password: values.password,
      confirm_password: values.confirmPassword,
    });
    tokenStorage.set(data, true);
    return { user: normalizeUser(data.user), loggedIn: true, detail: data.detail, emailSent: data.verification_email_sent !== false };
  }
  await delay(800);
  return { user: { ...values, password: undefined }, loggedIn: false };
};

/** POST /api/auth/verify-email/ {uid, token} – the link from the welcome email. */
export const verifyEmail = async (uid, token) => {
  const { data } = await api.post('/auth/verify-email/', { uid, token });
  return { detail: data.detail, user: normalizeUser(data.user) };
};

/** POST /api/auth/verify-email/resend/ */
export const resendVerification = async () => (await api.post('/auth/verify-email/resend/')).data;

/** POST /api/auth/password-reset/confirm/ {uid, token, new_password} */
export const confirmPasswordReset = async (uid, token, newPassword) =>
  (await api.post('/auth/password-reset/confirm/', { uid, token, new_password: newPassword })).data;

/** GET /api/auth/profile/ – refreshes the cached user after a reload. */
export const fetchProfile = async () => {
  if (!USE_API) return null;
  return normalizeUser((await api.get('/auth/profile/')).data);
};

/** PATCH /api/auth/profile/ */
export const updateProfile = async (changes) => {
  if (!USE_API) {
    await delay(300);
    const { profilePictureFile, removeProfilePicture, ...rest } = changes; // eslint-disable-line no-unused-vars
    return rest;
  }
  // multipart/form-data so a new profile picture can be uploaded with the rest
  const form = new FormData();
  const fields = {
    full_name: changes.fullName,
    college: changes.college,
    student_id: changes.studentId,
    department: changes.department,
    year_of_study: changes.yearOfStudy,
    phone: changes.phone,
    bio: changes.bio,
  };
  Object.entries(fields).forEach(([key, value]) => value !== undefined && value !== null && form.append(key, value));
  if (changes.profilePictureFile) form.append('profile_picture', changes.profilePictureFile);
  if (changes.removeProfilePicture) form.append('profile_picture', '');
  const { data } = await api.patch('/auth/profile/', form, { headers: { 'Content-Type': 'multipart/form-data' } });
  return normalizeUser(data);
};

export const changePassword = async (currentPassword, newPassword) => {
  if (!USE_API) return delay(300);
  return (await api.post('/auth/change-password/', { current_password: currentPassword, new_password: newPassword })).data;
};

export const requestPasswordReset = async (email) => {
  if (USE_API) return (await api.post('/auth/password-reset/', { email })).data;
  await delay();
  return { detail: 'Reset link sent' };
};

/** POST /api/auth/logout/ blacklists the refresh token on the server. */
export const logout = async () => {
  const refresh = tokenStorage.refresh;
  if (USE_API && refresh) {
    try {
      await api.post('/auth/logout/', { refresh });
    } catch {
      /* token already invalid – logging out locally is enough */
    }
  }
  tokenStorage.clear();
};

export const saveUser = (user) => localStorage.setItem(USER_KEY, JSON.stringify(user));
export const loadUser = () => {
  try {
    return tokenStorage.access ? JSON.parse(localStorage.getItem(USER_KEY)) : null;
  } catch {
    return null;
  }
};
export const clearUser = () => localStorage.removeItem(USER_KEY);
