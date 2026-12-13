import axios from 'axios';

// Where the Django API lives.
// - Locally (npm run dev / npm start) leave VITE_API_BASE_URL empty: requests go to
//   "/api" on the same address and Vite forwards them to Django.
// - On Vercel set VITE_API_BASE_URL=https://<your-service>.onrender.com/api
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

// The app uses the Django API. Set VITE_USE_API=false only for an offline demo
// with the built-in sample data (no backend needed).
export const USE_API = import.meta.env.VITE_USE_API !== 'false';

const TOKEN_KEY = 'cc_access_token';
const REFRESH_KEY = 'cc_refresh_token';

export const tokenStorage = {
  get access() {
    return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY);
  },
  get refresh() {
    return localStorage.getItem(REFRESH_KEY) || sessionStorage.getItem(REFRESH_KEY);
  },
  set({ access, refresh }, remember = true) {
    const store = remember ? localStorage : sessionStorage;
    if (access) store.setItem(TOKEN_KEY, access);
    if (refresh) store.setItem(REFRESH_KEY, refresh);
  },
  clear() {
    [localStorage, sessionStorage].forEach((s) => {
      s.removeItem(TOKEN_KEY);
      s.removeItem(REFRESH_KEY);
    });
  },
};

// A free Render server sleeps when nobody uses it and needs about a minute to wake
// up, so requests may take that long once. Normal requests answer in well under a second.
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
});

// --- Waking a sleeping server ----------------------------------------------------
// GET requests that fail because the server is still starting (no answer, or 502/503/504
// from the host) are retried for up to WAKE_BUDGET_MS. Requests still running after
// SLOW_AFTER_MS are counted, and ServerWakeNotice shows "Waking up the server…" meanwhile.
export const SLOW_AFTER_MS = 5000;
export const WAKE_BUDGET_MS = 90000;
const RETRY_METHODS = ['get', 'head', 'options'];
const tracked = new Map(); // request id → { timer, slow }
let nextId = 1;
let slowCount = 0;

const emitSlow = () => window.dispatchEvent(new CustomEvent('cc:slow-requests', { detail: slowCount }));

function startTracking(config) {
  if (config._ccId) return; // a retry of a request that is already tracked
  const id = nextId++;
  config._ccId = id;
  config._ccStart = Date.now();
  const entry = { slow: false };
  entry.timer = setTimeout(() => {
    entry.slow = true;
    slowCount += 1;
    emitSlow();
  }, SLOW_AFTER_MS);
  tracked.set(id, entry);
}

function stopTracking(config) {
  const entry = config && tracked.get(config._ccId);
  if (!entry) return;
  tracked.delete(config._ccId);
  clearTimeout(entry.timer);
  if (entry.slow) {
    slowCount -= 1;
    emitSlow();
  }
}

function shouldRetryWhileWaking(error) {
  const config = error.config;
  if (!config || !RETRY_METHODS.includes((config.method || 'get').toLowerCase())) return false;
  if (error.code === 'ERR_CANCELED') return false;
  const waking = error.response
    ? [502, 503, 504].includes(error.response.status)
    : ['ERR_NETWORK', 'ECONNABORTED', 'ETIMEDOUT'].includes(error.code);
  return waking && Date.now() - (config._ccStart || Date.now()) < WAKE_BUDGET_MS;
}

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// --- Wrong server address ----------------------------------------------------------
// The Django API always answers with JSON. A web page (HTML) or a bare "405" means the
// request reached the site that hosts the pages (e.g. Vercel), not Django: usually
// VITE_API_BASE_URL is missing. Say so, instead of "Invalid email or password".
export const NOT_API_MESSAGE =
  'The app is not connected to its server. Whoever runs this site: set VITE_API_BASE_URL ' +
  '(the Render address ending in /api) in Vercel and redeploy.';

const isHtml = (response) => /text\/html/i.test(response?.headers?.['content-type'] || '');

function notApiError(config, response) {
  const err = new Error(NOT_API_MESSAGE);
  err.code = 'ERR_NOT_API';
  err.config = config;
  err.status = response?.status;
  return err;
}

// Attach the JWT access token (djangorestframework-simplejwt) to every request.
api.interceptors.request.use((config) => {
  startTracking(config);
  const token = tokenStorage.access;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Transparently refresh an expired access token once, then retry the request.
let refreshPromise = null;
api.interceptors.response.use(
  (response) => {
    stopTracking(response.config);
    if (isHtml(response)) return Promise.reject(notApiError(response.config, response));
    return response;
  },
  async (error) => {
    const original = error.config;
    if (error.response?.status === 405 && (isHtml(error.response) || typeof error.response.data !== 'object')) {
      stopTracking(original);
      return Promise.reject(notApiError(original, error.response));
    }
    if (shouldRetryWhileWaking(error)) {
      original._ccAttempt = (original._ccAttempt || 0) + 1;
      await wait(Math.min(2000 * 2 ** (original._ccAttempt - 1), 5000));
      return api(original);
    }
    if (error.response?.status === 401 && tokenStorage.refresh && !original._retry) {
      original._retry = true;
      try {
        refreshPromise =
          refreshPromise ||
          axios.post(`${API_BASE_URL}/auth/token/refresh/`, { refresh: tokenStorage.refresh });
        const { data } = await refreshPromise;
        // The backend rotates refresh tokens, so store the new one as well.
        tokenStorage.set({ access: data.access, refresh: data.refresh }, !!localStorage.getItem(REFRESH_KEY));
        original.headers.Authorization = `Bearer ${data.access}`;
        return api(original);
      } catch (refreshError) {
        stopTracking(original);
        tokenStorage.clear();
        window.dispatchEvent(new Event('cc:session-expired')); // AuthContext logs the user out
        return Promise.reject(refreshError);
      } finally {
        refreshPromise = null;
      }
    }
    stopTracking(original);
    return Promise.reject(error);
  }
);

// The backend always answers errors as {detail, errors?}. Turn that into one readable message.
export const getErrorMessage = (error, fallback = 'Something went wrong. Please try again.') => {
  if (!error?.response) return error?.code === 'ERR_NETWORK' ? 'Cannot reach the server. Check your connection.' : error?.message || fallback;
  const data = error.response.data;
  if (!data || typeof data === 'string') return fallback;
  if (data.detail) return data.detail;
  const first = Object.values(data)[0];
  return Array.isArray(first) ? first[0] : fallback;
};

// Field errors from DRF ({errors: {price: ["..."]}}) mapped to {price: "..."} for forms.
export const getFieldErrors = (error, fieldMap = {}) => {
  const errors = error?.response?.data?.errors || {};
  return Object.fromEntries(
    Object.entries(errors).map(([key, value]) => [fieldMap[key] || key, Array.isArray(value) ? String(value[0]) : String(value)])
  );
};

export default api;
