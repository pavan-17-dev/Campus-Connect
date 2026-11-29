import api, { USE_API } from '../api/axios';
import { normalizeProduct } from '../api/normalize';
import sampleProducts from '../data/products';

// Simulated network latency so loading states are visible with sample data.
const delay = (ms = 450) => new Promise((r) => setTimeout(r, ms));

// Listings created locally while running without a backend.
const LOCAL_KEY = 'cc_local_listings';
const readLocal = () => {
  try {
    return JSON.parse(localStorage.getItem(LOCAL_KEY)) || [];
  } catch {
    return [];
  }
};
const allSample = () => [...readLocal(), ...sampleProducts];

export const PAGE_SIZE = 9;

/**
 * Applies the same filters the Django `ProductViewSet` will support via
 * query params: ?search=&category=&min_price=&max_price=&available=&ordering=&page=
 */
export const filterProducts = (list, params = {}) => {
  const { search = '', categories = [], minPrice, maxPrice, availability = 'all', sort = 'newest', condition = [] } = params;
  const q = search.trim().toLowerCase();
  let result = list.filter((p) => {
    if (q) {
      const haystack = [p.name, p.description, p.category, p.campus, ...(p.tags || [])].join(' ').toLowerCase();
      if (!haystack.includes(q)) return false;
    }
    if (categories.length && !categories.includes(p.category)) return false;
    if (condition.length && !condition.includes(p.condition)) return false;
    if (minPrice !== '' && minPrice != null && p.price < Number(minPrice)) return false;
    if (maxPrice !== '' && maxPrice != null && p.price > Number(maxPrice)) return false;
    if (availability === 'available' && !p.available) return false;
    if (availability === 'sold' && p.available) return false;
    return true;
  });
  const sorters = {
    newest: (a, b) => new Date(b.postedAt) - new Date(a.postedAt),
    oldest: (a, b) => new Date(a.postedAt) - new Date(b.postedAt),
    price_asc: (a, b) => a.price - b.price,
    price_desc: (a, b) => b.price - a.price,
  };
  result = [...result].sort(sorters[sort] || sorters.newest);
  return result;
};

// Query parameters understood by the Django ProductViewSet / ProductFilter.
const CONDITION_CODES = { New: 'new', 'Like New': 'like_new', Good: 'good', Used: 'used' };
const toQuery = (params) => ({
  search: params.search || undefined,
  category: params.categories?.join(',') || undefined,
  condition: params.condition?.map((c) => CONDITION_CODES[c] || c).join(',') || undefined,
  min_price: params.minPrice || undefined,
  max_price: params.maxPrice || undefined,
  available: params.availability === 'all' || !params.availability ? undefined : params.availability === 'available',
  ordering: { newest: '-created_at', oldest: 'created_at', price_asc: 'price', price_desc: '-price' }[params.sort],
  page: params.page || 1,
  page_size: PAGE_SIZE,
});

const unpage = (data) => (Array.isArray(data) ? data : data.results);

/** Returns one page: { results, count, hasMore }. */
export const getProducts = async (params = {}) => {
  const page = params.page || 1;
  if (USE_API) {
    const { data } = await api.get('/products/', { params: toQuery(params) });
    return { results: data.results.map(normalizeProduct), count: data.count, hasMore: Boolean(data.next) };
  }
  await delay();
  const all = filterProducts(allSample(), params);
  return { results: all.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE), count: all.length, hasMore: page * PAGE_SIZE < all.length };
};

export const getFeaturedProducts = async () => {
  if (USE_API) return (await api.get('/products/featured/')).data.map(normalizeProduct);
  await delay(350);
  return sampleProducts.filter((p) => p.featured);
};

export const getProductById = async (id) => {
  if (USE_API) return normalizeProduct((await api.get(`/products/${id}/`)).data);
  await delay(350);
  const product = allSample().find((p) => String(p.id) === String(id));
  if (!product) throw new Error('Product not found');
  return product;
};

export const getRelatedProducts = async (product, limit = 4) => {
  if (USE_API) return (await api.get(`/products/${product.id}/related/`, { params: { limit } })).data.map(normalizeProduct);
  await delay(250);
  return allSample()
    .filter((p) => p.id !== product.id && p.category === product.category)
    .concat(allSample().filter((p) => p.id !== product.id && p.category !== product.category))
    .slice(0, limit);
};

export const reportProduct = async (productId, reason = 'other', details = '') => {
  if (USE_API) return (await api.post(`/products/${productId}/report/`, { reason, details })).data;
  await delay(300);
  return { detail: 'Reported' };
};

/**
 * Recommendations are generated server-side (Django + Gemini) from the user's
 * interests and browsing history. Locally we approximate it from viewed categories.
 */
export const getRecommendations = async (interests = [], limit = 4) => {
  if (USE_API) {
    const { data } = await api.get('/recommendations/', { params: { limit, categories: interests.join(',') || undefined } });
    return data.map(normalizeProduct);
  }
  await delay(500);
  const pool = sampleProducts.filter((p) => p.available && !p.featured);
  if (!interests.length) return pool.slice(0, limit);
  const scored = pool
    .map((p) => ({ p, score: interests.indexOf(p.category) === -1 ? 0 : interests.length - interests.indexOf(p.category) }))
    .sort((a, b) => b.score - a.score);
  return scored.slice(0, limit).map((s) => s.p);
};

export const getMyListings = async (user) => {
  if (USE_API) return unpage((await api.get('/products/my-products/', { params: { page_size: 100 } })).data).map(normalizeProduct);
  await delay(300);
  const mine = readLocal();
  return mine.length ? mine : sampleProducts.filter((p) => p.seller.id === (user?.id ?? 1)).slice(0, 4);
};

export const createProduct = async (values, user) => {
  if (USE_API) {
    // multipart/form-data so the images upload together with the listing
    const form = new FormData();
    form.append('title', values.name);
    form.append('description', values.description);
    form.append('category', values.category);
    form.append('price', values.price);
    form.append('condition', values.condition);
    form.append('location', values.location);
    values.images.forEach((file) => form.append('uploaded_images', file));
    const { data } = await api.post('/products/', form, { headers: { 'Content-Type': 'multipart/form-data' } });
    return normalizeProduct(data);
  }
  await delay(700);
  const product = {
    id: Date.now(),
    name: values.name,
    description: values.description,
    category: values.category,
    price: Number(values.price),
    condition: values.condition,
    images: values.previews,
    location: values.location,
    campus: user?.college || 'BMS College of Engineering',
    seller: {
      id: user?.id ?? 0,
      name: user?.fullName || 'You',
      college: user?.college || 'BMS College of Engineering',
      avatar: (user?.fullName || 'You').split(' ').map((s) => s[0]).join('').slice(0, 2).toUpperCase(),
      rating: 5,
      listings: 1,
      joined: new Date().toISOString(),
      responseTime: 'within an hour',
    },
    postedAt: new Date().toISOString(),
    available: true,
    featured: false,
    tags: [],
  };
  try {
    localStorage.setItem(LOCAL_KEY, JSON.stringify([product, ...readLocal()].slice(0, 20)));
  } catch {
    // Storage can be full (large image previews) – the listing still "succeeds" for the demo.
  }
  return product;
};

/** Item counts per category slug, e.g. { books: 3, electronics: 4 }. */
export const getCategoryCounts = async () => {
  if (USE_API) {
    const { data } = await api.get('/categories/');
    return Object.fromEntries(data.map((c) => [c.slug, c.product_count]));
  }
  return allSample().reduce((acc, p) => ({ ...acc, [p.category]: (acc[p.category] || 0) + 1 }), {});
};

// --------------------------------------------------------------------------- //
// Managing your own listings
// --------------------------------------------------------------------------- //
const CONDITION_CODE = { New: 'new', 'Like New': 'like_new', Good: 'good', Used: 'used' };

/** PATCH /api/products/<id>/ – edit text fields and append new photos. */
export const updateProduct = async (id, values) => {
  if (!USE_API) {
    await delay(500);
    return { ...values, id };
  }
  const form = new FormData();
  form.append('title', values.name);
  form.append('description', values.description);
  form.append('category', values.category);
  form.append('price', values.price);
  form.append('condition', CONDITION_CODE[values.condition] || values.condition);
  form.append('location', values.location);
  (values.images || []).forEach((file) => form.append('uploaded_images', file));
  const { data } = await api.patch(`/products/${id}/`, form, { headers: { 'Content-Type': 'multipart/form-data' } });
  return normalizeProduct(data);
};

/** DELETE /api/products/<id>/images/<imageId>/ */
export const deleteProductImage = async (productId, imageId) => {
  if (USE_API) await api.delete(`/products/${productId}/images/${imageId}/`);
};

/** DELETE /api/products/<id>/ */
export const deleteProduct = async (id) => {
  if (!USE_API) {
    await delay(300);
    try {
      localStorage.setItem(LOCAL_KEY, JSON.stringify(readLocal().filter((p) => p.id !== id)));
    } catch {
      /* ignore */
    }
    return;
  }
  await api.delete(`/products/${id}/`);
};

/** PATCH /api/products/<id>/status/ – available | reserved | sold */
export const updateProductStatus = async (id, status) => {
  if (!USE_API) {
    await delay(250);
    return { status, available: status === 'available' };
  }
  return normalizeProduct((await api.patch(`/products/${id}/status/`, { status })).data);
};

// --------------------------------------------------------------------------- //
// Sellers
// --------------------------------------------------------------------------- //
export const getSeller = async (id) => {
  if (USE_API) {
    const { data } = await api.get(`/sellers/${id}/`);
    return { id: data.id, name: data.name, avatar: data.avatar, college: data.college, joined: data.joined, listings: data.listings, profilePicture: data.profile_picture };
  }
  await delay(250);
  const product = allSample().find((p) => String(p.seller.id) === String(id));
  if (!product) throw new Error('Seller not found');
  return product.seller;
};

export const getSellerProducts = async (id) => {
  if (USE_API) return unpage((await api.get(`/sellers/${id}/products/`, { params: { page_size: 100 } })).data).map(normalizeProduct);
  await delay(250);
  return allSample().filter((p) => String(p.seller.id) === String(id));
};

// --------------------------------------------------------------------------- //
// Wishlist (stored on the server for logged-in users)
// --------------------------------------------------------------------------- //
export const getWishlist = async () => (await api.get('/wishlist/')).data.map(normalizeProduct);
export const addToWishlist = async (productId) => api.post('/wishlist/', { product: productId });
export const removeFromWishlist = async (productId) => api.delete(`/wishlist/${productId}/`);
