import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import ProductGrid from '../components/ProductGrid';
import EmptyState from '../components/EmptyState';
import Loader from '../components/Loader';
import { getSeller, getSellerProducts } from '../services/productService';

/** /sellers/:id – public seller page: name, college, member since and their listings. */
export default function SellerProfile() {
  const { id } = useParams();
  const [seller, setSeller] = useState(null);
  const [products, setProducts] = useState([]);
  const [status, setStatus] = useState('loading');

  useEffect(() => {
    setStatus('loading');
    Promise.all([getSeller(id), getSellerProducts(id)])
      .then(([s, p]) => {
        setSeller(s);
        setProducts(p);
        setStatus('ready');
      })
      .catch(() => setStatus('notfound'));
  }, [id]);

  if (status === 'loading') return <Loader label="Loading seller…" fullPage />;
  if (status === 'notfound') {
    return (
      <div className="container py-5">
        <EmptyState icon="bi-person-x" title="Seller not found" message="This account may no longer be active." action={<Link to="/marketplace" className="btn btn-primary">Browse Marketplace</Link>} />
      </div>
    );
  }

  const available = products.filter((p) => p.available);
  return (
    <>
      <section className="page-header">
        <div className="container d-flex align-items-center gap-3 flex-wrap">
          {seller.profilePicture ? (
            <img src={seller.profilePicture} alt="" className="avatar avatar-lg cc-avatar-img" />
          ) : (
            <span className="avatar avatar-lg">{seller.avatar}</span>
          )}
          <div>
            <h1 className="mb-1">{seller.name} <i className="bi bi-patch-check-fill fs-5 text-info" title="Student account" /></h1>
            <p className="mb-0">
              <i className="bi bi-building me-1" />{seller.college}
              <span className="mx-2">·</span>
              Member since {new Date(seller.joined).toLocaleDateString('en-IN', { month: 'short', year: 'numeric' })}
              <span className="mx-2">·</span>
              {seller.listings} listing{seller.listings === 1 ? '' : 's'}
            </p>
          </div>
        </div>
      </section>
      <div className="container py-4 py-lg-5">
        <h2 className="h5 mb-3">Available now ({available.length})</h2>
        <ProductGrid products={available} emptyTitle="No items for sale right now" emptyMessage="Check back later." />
        {products.length > available.length && (
          <>
            <h2 className="h5 mt-5 mb-3 text-muted-cc">Sold or reserved</h2>
            <ProductGrid products={products.filter((p) => !p.available)} />
          </>
        )}
      </div>
    </>
  );
}
