import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import EmptyState from './EmptyState';
import { getErrorMessage } from '../api/axios';
import { deleteNotification, getNotifications, markAllNotificationsRead, markNotificationRead } from '../services/notificationService';
import { timeAgo } from '../utils/format';

/** Full notification history (dashboard tab). */
export default function NotificationList() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    getNotifications()
      .then(setItems)
      .catch((err) => setError(getErrorMessage(err, 'Could not load notifications.')))
      .finally(() => setLoading(false));
  }, []);

  const open = (n) => {
    if (!n.isRead) markNotificationRead(n.id).catch(() => {});
    if (n.link) navigate(n.link);
  };

  const remove = async (id) => {
    await deleteNotification(id).catch(() => {});
    setItems((list) => list.filter((n) => n.id !== id));
  };

  const readAll = async () => {
    await markAllNotificationsRead().catch(() => {});
    setItems((list) => list.map((n) => ({ ...n, isRead: true })));
  };

  if (loading) return <div className="cc-card p-4 text-center text-muted-cc">Loading notifications…</div>;
  if (error) return <div className="alert alert-danger">{error}</div>;
  if (!items.length) return <EmptyState icon="bi-bell" title="No notifications yet" message="Order updates and new messages will appear here." />;

  return (
    <>
      {items.some((n) => !n.isRead) && (
        <div className="text-end mb-2"><button type="button" className="btn btn-sm btn-link" onClick={readAll}>Mark all as read</button></div>
      )}
      <div className="cc-card overflow-hidden">
        {items.map((n) => (
          <div key={n.id} className={`cc-order ${n.isRead ? '' : 'bg-accent'}`}>
            <button type="button" className="btn text-start flex-grow-1 p-0 min-w-0" onClick={() => open(n)}>
              <strong className="d-block">{!n.isRead && <span className="badge text-bg-primary me-2">New</span>}{n.title}</strong>
              <small className="text-muted-cc d-block">{n.message}</small>
              <small className="text-muted-cc">{timeAgo(n.updatedAt || n.createdAt)}</small>
            </button>
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => remove(n.id)} aria-label="Delete notification">
              <i className="bi bi-x-lg" />
            </button>
          </div>
        ))}
      </div>
    </>
  );
}
