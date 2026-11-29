import api, { USE_API } from '../api/axios';
import { normalizeNotification } from '../api/normalize';

/** Notifications stored by the backend (order updates, new messages). */
export const getNotifications = async ({ unreadOnly = false } = {}) => {
  if (!USE_API) return [];
  const { data } = await api.get('/notifications/', { params: { unread: unreadOnly || undefined, page_size: 30 } });
  return data.results.map(normalizeNotification);
};

export const getUnreadCount = async () => {
  if (!USE_API) return 0;
  return (await api.get('/notifications/unread-count/')).data.unread;
};

export const markNotificationRead = async (id) => {
  if (USE_API) await api.post(`/notifications/${id}/read/`);
};

export const markAllNotificationsRead = async () => {
  if (USE_API) await api.post('/notifications/read-all/');
};

export const deleteNotification = async (id) => {
  if (USE_API) await api.delete(`/notifications/${id}/`);
};
