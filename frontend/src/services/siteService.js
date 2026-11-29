import api, { USE_API } from '../api/axios';

/** GET /api/stats/ – real counts for the home page. */
export const getPublicStats = async () => {
  if (!USE_API) return { students: 2847, listings: 1236, campuses: 15 };
  return (await api.get('/stats/')).data;
};

/** POST /api/contact/ – stored in the database, read by admins in the Django admin. */
export const sendContactMessage = async ({ name, email, subject, message }) => {
  if (!USE_API) {
    await new Promise((r) => setTimeout(r, 500));
    return { detail: "Thanks! Your message has been sent. We usually reply within 24 hours." };
  }
  return (await api.post('/contact/', { name, email, subject, message })).data;
};
