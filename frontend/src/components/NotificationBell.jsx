import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getErrorMessage } from '../api/axios';
import { getNotifications, getUnreadCount, markAllNotificationsRead, markNotificationRead } from '../services/notificationService';
import { timeAgo } from '../utils/format';
import './NotificationBell.css';

const POLL_MS = 30000;
const icons = {
  order_new: 'bi-bag-plus',
  order_accepted: 'bi-bag-check',
  order_rejected: 'bi-bag-x',
  order_cancelled: 'bi-x-circle',
  order_completed: 'bi-check2-circle',
  message_new: 'bi-chat-dots',
};

/** Bell icon with an unread badge and a dropdown of the latest notifications. */
export default function NotificationBell() {
  const [open, setOpen] = useState(false);
  const [unread, setUnread] = useState(0);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const ref = useRef(null);
  const navigate = useNavigate();

  const refreshCount = useCallback(() => {
    getUnreadCount().then(setUnread).catch(() => {});
  }, []);

  // Poll for new notifications (and refresh when the tab becomes visible again).
  useEffect(() => {
    refreshCount();
    const timer = setInterval(refreshCount, POLL_MS);
    const onFocus = () => document.visibilityState === 'visible' && refreshCount();
    document.addEventListener('visibilitychange', onFocus);
    return () => {
      clearInterval(timer);
      document.removeEventListener('visibilitychange', onFocus);
    };
  }, [refreshCount]);

  useEffect(() => {
    const onClick = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false);
    const onKey = (e) => e.key === 'Escape' && setOpen(false);
    document.addEventListener('mousedown', onClick);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onClick);
      document.removeEventListener('keydown', onKey);
    };
  }, []);

  const toggle = async () => {
    const next = !open;
    setOpen(next);
    if (!next) return;
    setLoading(true);
    setError('');
    try {
      setItems(await getNotifications());
    } catch (err) {
      setError(getErrorMessage(err, 'Could not load notifications.'));
    } finally {
      setLoading(false);
    }
  };

  const openNotification = async (n) => {
    setOpen(false);
    if (!n.isRead) {
      setItems((list) => list.map((x) => (x.id === n.id ? { ...x, isRead: true } : x)));
      setUnread((c) => Math.max(0, c - 1));
      markNotificationRead(n.id).catch(() => {});
    }
    if (n.link) navigate(n.link);
  };

  const readAll = async () => {
    await markAllNotificationsRead().catch(() => {});
    setItems((list) => list.map((x) => ({ ...x, isRead: true })));
    setUnread(0);
  };

  return (
    <div className="cc-bell" ref={ref}>
      <button type="button" className="cc-icon-btn" onClick={toggle} aria-label={`Notifications, ${unread} unread`} aria-expanded={open}>
        <i className={`bi ${unread ? 'bi-bell-fill' : 'bi-bell'}`} />
        {unread > 0 && <span className="cc-icon-badge">{unread > 9 ? '9+' : unread}</span>}
      </button>
      {open && (
        <div className="cc-dropdown cc-bell-panel" role="dialog" aria-label="Notifications">
          <div className="cc-bell-head">
            <strong>Notifications</strong>
            {items.some((n) => !n.isRead) && (
              <button type="button" className="btn btn-link btn-sm p-0" onClick={readAll}>Mark all read</button>
            )}
          </div>
          {loading && <div className="cc-bell-empty"><span className="spinner-border spinner-border-sm me-2" />Loading…</div>}
          {error && <div className="cc-bell-empty text-danger">{error}</div>}
          {!loading && !error && !items.length && (
            <div className="cc-bell-empty"><i className="bi bi-bell-slash d-block fs-3 mb-1" />You&apos;re all caught up.</div>
          )}
          {!loading && !error && (
            <ul className="cc-bell-list">
              {items.map((n) => (
                <li key={n.id}>
                  <button type="button" className={`cc-bell-item ${n.isRead ? '' : 'is-unread'}`} onClick={() => openNotification(n)}>
                    <span className="cc-bell-icon"><i className={`bi ${icons[n.type] || 'bi-bell'}`} /></span>
                    <span className="cc-bell-text">
                      <strong>{n.title}</strong>
                      <span>{n.message}</span>
                      <small>{timeAgo(n.updatedAt || n.createdAt)}</small>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
