import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import FilterSidebar from './FilterSidebar';

const filters = { search: '', categories: [], condition: [], minPrice: '', maxPrice: '', availability: 'all', sort: 'newest' };

describe('FilterSidebar', () => {
  it('reports category, condition, price and availability changes', async () => {
    const onChange = vi.fn();
    render(<FilterSidebar filters={filters} onChange={onChange} onReset={() => {}} counts={{ books: 3 }} />);

    await userEvent.click(screen.getByLabelText(/Books/));
    expect(onChange).toHaveBeenLastCalledWith({ categories: ['books'] });

    await userEvent.click(screen.getByLabelText('Like New'));
    expect(onChange).toHaveBeenLastCalledWith({ condition: ['Like New'] });

    await userEvent.click(screen.getByRole('button', { name: 'Under ₹500' }));
    expect(onChange).toHaveBeenLastCalledWith({ minPrice: '', maxPrice: 500 });

    await userEvent.click(screen.getByLabelText('Available only'));
    expect(onChange).toHaveBeenLastCalledWith({ availability: 'available' });
  });

  it('resets all filters', async () => {
    const onReset = vi.fn();
    render(<FilterSidebar filters={filters} onChange={() => {}} onReset={onReset} />);
    await userEvent.click(screen.getByRole('button', { name: 'Reset all' }));
    expect(onReset).toHaveBeenCalled();
  });
});
