import { useState } from 'react';
import { Link } from 'react-router-dom';
import EmptyState from './EmptyState';
import { useToast } from '../context/ToastContext';
import { getErrorMessage } from '../api/axios';
import { deleteProduct, updateProductStatus } from '../services/productService';
import { formatPrice, timeAgo } from '../utils/format';
import { handleImageError } from '../utils/image';
import './ListingManager.css';

const statusLabel = { available: 'Available', reserved: 'Reserved', sold: 'Sold' };
const statusTone = { available: 'success', reserved: 'warning', sold: 'secondary' };

/** "My Listings": edit, change availability or delete each of your listings. */
export default function ListingManager({ listings, setListings, loading }) {
  const toast = useToast();
  const [busy, setBusy] = useState(null);

  const statusOf = (p) => p.status || (p.available ? 'available' : 'sold');

  const changeStatus = async (product, status) => {
    setBusy(product.id);
    try {
      const updated = await updateProductStatus(product.id, status);
      setListings((list) => list.map((p) => (p.id === product.id ? { ...p, status, available: updated.available ?? status === 'available' } : p)));
      toast(`Marked as ${statusLabel[status].toLowerCase()}`);
    } catch (err) {
      toast(getErrorMessage(err, 'Could not change the status.'), 'danger');
    } finally {
      setBusy(null);
    }
  };

  const remove = async (product) => {
    if (!window.confirm(`Delete "${product.name}"? This cannot be undone.`)) return;
    setBusy(product.id);
    try {
      await deleteProduct(product.id);
      setListings((list) => list.filter((p) => p.id !== product.id));
      toast('Listing deleted', 'info');
    } catch (err) {
      toast(getErrorMessage(err, 'Could not delete the listing.'), 'danger');
    } finally {
      setBusy(null);
    }
  };

  if (loading) return <div className="cc-card p-4 text-center text-muted-cc">Loading your listings…</div>;
  if (!listings.length) {
    return (
      <EmptyState
        icon="bi-box-seam"
        title="You haven't listed anything yet"
        message="Sell books, gadgets or hostel gear you no longer need."
        action={<Link to="/sell" className="btn btn-primary">Sell your first item</Link>}
      />
    );
  }

  return (
    <div className="cc-card overflow-hidden">
      {listings.map((p) => {
        const status = statusOf(p);
        return (
          <div key={p.id} className="cc-listing-row">
            <Link to={`/product/${p.id}`} className="cc-listing-thumb">
              <img src={p.images[0]} alt="" onError={handleImageError(p.name)} />
            </Link>
            <div className="cc-listing-info">
              <Link to={`/product/${p.id}`} className="fw-semibold text-dark text-truncate d-block">{p.name}</Link>
              <small className="text-muted-cc">{formatPrice(p.price)}{(p.quantity ?? 1) !== 1 && ` · ${p.quantity} left`} · {p.condition} · listed {timeAgo(p.postedAt)}</small>
              <span className={`badge text-bg-${statusTone[status]} mt-1`}>{statusLabel[status]}</span>
            </div>
            <div className="cc-listing-actions">
              <select
                name={`status-${p.id}`}
                className="form-select form-select-sm"
                value={status}
                disabled={busy === p.id}
                onChange={(e) => changeStatus(p, e.target.value)}
                aria-label={`Availability of ${p.name}`}
              >
                <option value="available">Available</option>
                <option value="reserved">Reserved</option>
                <option value="sold">Sold</option>
              </select>
              <Link to={`/product/${p.id}/edit`} className="btn btn-sm btn-soft"><i className="bi bi-pencil me-1" />Edit</Link>
              <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => remove(p)} disabled={busy === p.id} aria-label={`Delete ${p.name}`}>
                <i className="bi bi-trash3" />
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
