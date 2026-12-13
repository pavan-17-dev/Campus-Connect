import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import PageHeader from '../components/PageHeader';
import ProductForm from '../components/ProductForm';
import Loader from '../components/Loader';
import EmptyState from '../components/EmptyState';
import { deleteProductImage, getProductById, updateProduct } from '../services/productService';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { getErrorMessage, getFieldErrors } from '../api/axios';

/** /product/:id/edit – only the seller can open this page (the API also enforces it). */
export default function EditProduct() {
  const { id } = useParams();
  const { user } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [product, setProduct] = useState(null);
  const [images, setImages] = useState([]);
  const [status, setStatus] = useState('loading');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});

  useEffect(() => {
    getProductById(id)
      .then((p) => {
        const mine = p.isOwner ?? p.seller.id === user?.id;
        setProduct(p);
        setImages(p.imageObjects || []);
        setStatus(mine ? 'ready' : 'forbidden');
      })
      .catch(() => setStatus('notfound'));
  }, [id, user?.id]);

  const removeImage = async (imageId) => {
    if (images.length <= 1) {
      toast('Keep at least one photo. Add a new one first, then remove this.', 'info');
      return;
    }
    if (!window.confirm('Remove this photo?')) return;
    try {
      await deleteProductImage(product.id, imageId);
      setImages((list) => list.filter((img) => img.id !== imageId));
      toast('Photo removed', 'info');
    } catch (err) {
      toast(getErrorMessage(err, 'Could not remove the photo.'), 'danger');
    }
  };

  const handleSubmit = async (values) => {
    setSaving(true);
    setError('');
    setFieldErrors({});
    try {
      await updateProduct(product.id, values, { quantity: product.quantity });
      toast('Listing updated');
      navigate(`/product/${product.id}`);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not save your changes.'));
      setFieldErrors(getFieldErrors(err, { title: 'name', uploaded_images: 'images' }));
    } finally {
      setSaving(false);
    }
  };

  if (status === 'loading') return <Loader label="Loading listing…" fullPage />;
  if (status !== 'ready') {
    return (
      <div className="container py-5">
        <EmptyState
          icon={status === 'forbidden' ? 'bi-lock' : 'bi-box-seam'}
          title={status === 'forbidden' ? 'You can only edit your own listings' : 'Listing not found'}
          action={<Link to="/my-products" className="btn btn-primary">Go to My Listings</Link>}
        />
      </div>
    );
  }

  return (
    <>
      <PageHeader title="Edit Listing" subtitle={product.name} crumbs={[{ label: 'My Listings', to: '/my-products' }, { label: 'Edit' }]} />
      <div className="container py-4">
        {error && <div className="alert alert-danger"><i className="bi bi-exclamation-triangle me-2" />{error}</div>}
        <ProductForm
          onSubmit={handleSubmit}
          submitting={saving}
          serverErrors={fieldErrors}
          submitLabel="Save Changes"
          initialValues={{
            name: product.name,
            description: product.description,
            category: product.category,
            price: product.price,
            quantity: product.quantity,
            condition: product.condition,
            location: product.location,
          }}
          quantityHint={product.quantity === 0 ? 'All units are reserved or sold. Add more to sell again.' : ''}
          existingImages={images}
          onRemoveExisting={removeImage}
        />
      </div>
    </>
  );
}
