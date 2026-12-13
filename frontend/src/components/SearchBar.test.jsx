import { describe, expect, it, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Route, Routes, useLocation } from 'react-router-dom';
import SearchBar from './SearchBar';
import { renderWithProviders } from '../test/utils';

function Where() {
  const { pathname, search } = useLocation();
  return <output data-testid="where">{pathname + search}</output>;
}

const setup = (props = {}) =>
  renderWithProviders(
    <>
      <SearchBar {...props} />
      <Routes><Route path="*" element={<Where />} /></Routes>
    </>
  );

describe('SearchBar suggestions', () => {
  it('suggests matching listings while typing', async () => {
    setup();
    await userEvent.type(screen.getByRole('combobox', { name: 'Search products' }), 'calc');
    const option = await screen.findByRole('option', { name: /Casio/ });
    expect(option).toBeInTheDocument();
    expect(screen.getByRole('combobox')).toHaveAttribute('aria-expanded', 'true');
  });

  it('offers a spelling correction', async () => {
    setup();
    await userEvent.type(screen.getByRole('combobox'), 'calculater');
    const fix = await screen.findByRole('button', { name: /Did you mean calculator/ });
    await userEvent.click(fix);
    expect(screen.getByTestId('where')).toHaveTextContent('/marketplace?search=calculator');
  });

  it('opens a suggestion with the arrow keys and Enter', async () => {
    setup();
    const box = screen.getByRole('combobox');
    await userEvent.type(box, 'calc');
    await screen.findByRole('option', { name: /Casio/ });
    await userEvent.keyboard('{ArrowDown}');
    expect(screen.getAllByRole('option')[0]).toHaveAttribute('aria-selected', 'true');
    await userEvent.keyboard('{Enter}');
    expect(screen.getByTestId('where').textContent).toMatch(/^\/product\/\d+$/);
  });

  it('Escape closes the list and Enter then searches for the text', async () => {
    const onSearch = vi.fn();
    setup({ onSearch });
    await userEvent.type(screen.getByRole('combobox'), 'calc');
    await screen.findByRole('option', { name: /Casio/ });
    await userEvent.keyboard('{Escape}');
    await waitFor(() => expect(screen.queryByRole('listbox')).not.toBeInTheDocument());
    await userEvent.keyboard('{Enter}');
    expect(onSearch).toHaveBeenCalledWith('calc');
  });
});
