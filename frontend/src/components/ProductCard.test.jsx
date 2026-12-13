import { describe, expect, it } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ProductCard from './ProductCard';
import products from '../data/products';
import { renderWithProviders } from '../test/utils';

describe('ProductCard', () => {
  const product = products[0]; // Engineering Mathematics, ₹450

  it('shows name, price in rupees, category, seller and campus', () => {
    renderWithProviders(<ProductCard product={product} />);
    expect(screen.getByText(product.name)).toBeInTheDocument();
    expect(screen.getByText('₹450')).toBeInTheDocument();
    expect(screen.getByText('Books')).toBeInTheDocument();
    expect(screen.getByText(product.seller.name)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'View Details' })).toHaveAttribute('href', `/product/${product.id}`);
  });

  it('marks sold items', () => {
    renderWithProviders(<ProductCard product={{ ...product, available: false }} />);
    expect(screen.getByText('Sold')).toBeInTheDocument();
  });

  it('shows how many units are left on multi-unit listings', () => {
    const { unmount } = renderWithProviders(<ProductCard product={{ ...product, quantity: 4 }} />);
    expect(screen.getByText('4 left')).toBeInTheDocument();
    unmount();
    renderWithProviders(<ProductCard product={{ ...product, quantity: 1 }} />);
    expect(screen.queryByText(/left$/)).not.toBeInTheDocument();
  });

  it('marks reserved items', () => {
    renderWithProviders(<ProductCard product={{ ...product, available: false, status: 'reserved' }} />);
    expect(screen.getByText('Reserved')).toBeInTheDocument();
  });

  it('toggles the wishlist heart', async () => {
    renderWithProviders(<ProductCard product={product} />);
    const heart = screen.getByRole('button', { name: 'Add to wishlist' });
    await userEvent.click(heart);
    expect(screen.getByRole('button', { name: 'Remove from wishlist' })).toHaveAttribute('aria-pressed', 'true');
  });
});
