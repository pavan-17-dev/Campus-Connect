import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { USE_API, getErrorMessage } from '../api/axios';
import { addToWishlist, getWishlist, removeFromWishlist } from '../services/productService';
import { useAuth } from './AuthContext';
import { useToast } from './ToastContext';

const WishlistContext = createContext(null);
const KEY = 'cc_wishlist';

const readLocal = () => {
  try {
    return JSON.parse(localStorage.getItem(KEY)) || [];
  } catch {
    return [];
  }
};
const writeLocal = (items) => {
  try {
    localStorage.setItem(KEY, JSON.stringify(items));
  } catch {
    /* ignore quota errors */
  }
};

/**
 * Wishlist state.
 * - Logged in (API mode): stored on the server (/api/wishlist/), so it follows the
 *   student to any device. Items saved before logging in are uploaded once.
 * - Logged out or sample-data mode: kept in this browser.
 */
export function WishlistProvider({ children }) {
  const { isAuthenticated, user } = useAuth();
  const serverMode = USE_API && isAuthenticated;
  const [items, setItems] = useState(readLocal);
  const [loading, setLoading] = useState(false);
  const toast = useToast();
  const itemsRef = useRef(items);
  itemsRef.current = items;

  // Switch between the local and the server wishlist when the user logs in or out.
  useEffect(() => {
    if (!serverMode) {
      setItems(readLocal());
      return;
    }
    let cancelled = false;
    setLoading(true);
    const pending = readLocal();
    Promise.all(pending.map((p) => addToWishlist(p.id).catch(() => null)))
      .then(() => {
        writeLocal([]);
        return getWishlist();
      })
      .then((list) => !cancelled && setItems(list))
      .catch(() => {})
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [serverMode, user?.id]);

  useEffect(() => {
    if (!serverMode) writeLocal(items);
  }, [items, serverMode]);

  const isWishlisted = useCallback((id) => items.some((p) => p.id === id), [items]);

  const toggle = useCallback(
    async (product) => {
      const exists = itemsRef.current.some((p) => p.id === product.id);
      // Optimistic update – undone if the server rejects it.
      setItems((prev) => (exists ? prev.filter((p) => p.id !== product.id) : [product, ...prev]));
      toast(exists ? 'Removed from wishlist' : 'Added to wishlist', exists ? 'info' : 'success');
      if (!serverMode) return;
      try {
        if (exists) await removeFromWishlist(product.id);
        else await addToWishlist(product.id);
      } catch (err) {
        setItems((prev) => (exists ? [product, ...prev] : prev.filter((p) => p.id !== product.id)));
        toast(getErrorMessage(err, 'Could not update your wishlist.'), 'danger');
      }
    },
    [serverMode, toast]
  );

  const remove = useCallback(
    async (id) => {
      const removed = itemsRef.current.find((p) => p.id === id);
      setItems((prev) => prev.filter((p) => p.id !== id));
      if (!serverMode) return;
      try {
        await removeFromWishlist(id);
      } catch (err) {
        if (removed) setItems((prev) => [removed, ...prev]);
        toast(getErrorMessage(err, 'Could not update your wishlist.'), 'danger');
      }
    },
    [serverMode, toast]
  );

  const value = useMemo(
    () => ({ items, count: items.length, loading, isWishlisted, toggle, remove }),
    [items, loading, isWishlisted, toggle, remove]
  );

  return <WishlistContext.Provider value={value}>{children}</WishlistContext.Provider>;
}

export const useWishlist = () => useContext(WishlistContext);
