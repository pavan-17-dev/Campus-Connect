import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes, useLocation, useParams } from 'react-router-dom';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import AIAssistant from './components/AIAssistant';
import ServerWakeNotice from './components/ServerWakeNotice';
import ScrollToTop from './components/ScrollToTop';
import ProtectedRoute from './components/ProtectedRoute';
import Loader from './components/Loader';
import Home from './pages/Home';

// Route-level code splitting keeps the initial bundle small.
const Marketplace = lazy(() => import('./pages/Marketplace'));
const Categories = lazy(() => import('./pages/Categories'));
const ProductDetails = lazy(() => import('./pages/ProductDetails'));
const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const ForgotPassword = lazy(() => import('./pages/ForgotPassword'));
const SellProduct = lazy(() => import('./pages/SellProduct'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Wishlist = lazy(() => import('./pages/Wishlist'));
const Messages = lazy(() => import('./pages/Messages'));
const Admin = lazy(() => import('./pages/Admin'));
const About = lazy(() => import('./pages/About'));
const InfoPage = lazy(() => import('./pages/InfoPage'));
const NotFound = lazy(() => import('./pages/NotFound'));
const EditProduct = lazy(() => import('./pages/EditProduct'));
const SellerProfile = lazy(() => import('./pages/SellerProfile'));
const VerifyEmail = lazy(() => import('./pages/VerifyEmail'));
const ResetPassword = lazy(() => import('./pages/ResetPassword'));

// /categories/books → the marketplace filtered to that category
function CategoryRedirect() {
  const { slug } = useParams();
  return <Navigate to={`/marketplace?category=${slug}`} replace />;
}

export default function App() {
  const { pathname } = useLocation();
  const isAdmin = pathname.startsWith('/admin');
  // Full-height app-like screens: no footer and no floating assistant (it would cover the chat input).
  const hideFooter = isAdmin || pathname.startsWith('/messages');

  return (
    <div className="app-shell">
      <ScrollToTop />
      <Navbar />
      <main className="app-main">
        <Suspense fallback={<Loader fullPage />}>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/marketplace" element={<Marketplace />} />
            <Route path="/search" element={<Marketplace />} />
            <Route path="/categories" element={<Categories />} />
            <Route path="/categories/:slug" element={<CategoryRedirect />} />
            <Route path="/product/:id" element={<ProductDetails />} />
            <Route path="/product/:id/edit" element={<ProtectedRoute message="Log in to edit your listing."><EditProduct /></ProtectedRoute>} />
            <Route path="/sellers/:id" element={<SellerProfile />} />
            <Route path="/verify-email" element={<VerifyEmail />} />
            <Route path="/reset-password" element={<ResetPassword />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/wishlist" element={<Wishlist />} />
            <Route path="/about" element={<About />} />
            <Route path="/contact" element={<InfoPage type="contact" />} />
            <Route path="/help" element={<InfoPage type="help" />} />
            <Route path="/privacy" element={<InfoPage type="privacy" />} />
            <Route path="/terms" element={<InfoPage type="terms" />} />
            <Route path="/sell" element={<ProtectedRoute message="Log in to list an item for sale."><SellProduct /></ProtectedRoute>} />
            <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="/profile" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="/my-products" element={<Navigate to="/dashboard?tab=listings" replace />} />
            <Route path="/orders" element={<Navigate to="/dashboard?tab=orders" replace />} />
            <Route path="/notifications" element={<Navigate to="/dashboard?tab=notifications" replace />} />
            <Route path="/messages" element={<ProtectedRoute message="Log in to view your messages."><Messages /></ProtectedRoute>} />
            {/* In production this route should also require user.isAdmin (enforced by DRF permissions). */}
            <Route path="/admin-panel" element={<ProtectedRoute message="Log in with an admin account."><Admin /></ProtectedRoute>} />
            {/* /admin/ is Django's own admin site when one server runs everything */}
            <Route path="/admin" element={<Navigate to="/admin-panel" replace />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </main>
      {!hideFooter && <Footer />}
      {!hideFooter && <AIAssistant />}
      <ServerWakeNotice />
    </div>
  );
}
