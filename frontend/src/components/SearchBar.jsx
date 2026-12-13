import { useEffect, useId, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import categories from '../data/categories';
import { getSearchSuggestions } from '../services/productService';
import { formatPrice } from '../utils/format';
import { handleImageError } from '../utils/image';
import './SearchBar.css';

const DEBOUNCE_MS = 250;

/**
 * Reusable search input with type-ahead suggestions.
 * - In "navigate" mode (default) it routes to /marketplace?search=…
 * - Pass `onSearch` to handle the query in place (e.g. on the marketplace page).
 * While typing, matching listings appear below the box (spelling mistakes are
 * tolerated). Arrow keys move through them, Enter opens one, Escape closes the list.
 */
export default function SearchBar({ initialValue = '', onSearch, size = 'md', withCategory = false, placeholder }) {
  const [query, setQuery] = useState(initialValue);
  const [category, setCategory] = useState('');
  const [suggest, setSuggest] = useState({ correctedQuery: null, results: [] });
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [typing, setTyping] = useState(false); // only fetch after the user types, not on page load
  const navigate = useNavigate();
  const listId = useId();
  const latest = useRef(0);

  useEffect(() => {
    setQuery(initialValue);
  }, [initialValue]);

  useEffect(() => {
    const q = query.trim();
    if (!typing || q.length < 2) {
      setSuggest({ correctedQuery: null, results: [] });
      return undefined;
    }
    const request = ++latest.current;
    const timer = setTimeout(() => {
      getSearchSuggestions(q)
        .then((res) => {
          if (request !== latest.current) return; // an older, slower answer
          setSuggest(res);
          setActive(-1);
          setOpen(true);
        })
        .catch(() => {}); // suggestions are optional; the search button still works
    }, DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [query, typing]);

  const close = () => {
    setOpen(false);
    setActive(-1);
  };

  const runSearch = (text) => {
    const q = text.trim();
    close();
    setTyping(false);
    latest.current += 1; // ignore suggestions still on their way
    if (onSearch) return onSearch(q);
    const params = new URLSearchParams();
    if (q) params.set('search', q);
    if (category) params.set('category', category);
    navigate(`/marketplace${params.toString() ? `?${params}` : ''}`);
  };

  const openProduct = (item) => {
    close();
    setTyping(false);
    navigate(`/product/${item.id}`);
  };

  const submit = (e) => {
    e.preventDefault();
    if (open && active >= 0 && suggest.results[active]) openProduct(suggest.results[active]);
    else runSearch(query);
  };

  const onKeyDown = (e) => {
    const count = suggest.results.length;
    if (e.key === 'Escape' && open) {
      e.preventDefault();
      close();
    } else if (e.key === 'ArrowDown' && count) {
      e.preventDefault();
      setOpen(true);
      setActive((i) => (i + 1) % count);
    } else if (e.key === 'ArrowUp' && count) {
      e.preventDefault();
      setOpen(true);
      setActive((i) => (i <= 0 ? count - 1 : i - 1));
    }
  };

  const showList = open && (suggest.results.length > 0 || suggest.correctedQuery);
  const optionId = (i) => `${listId}-opt-${i}`;

  return (
    <form className={`cc-search cc-search-${size}`} onSubmit={submit} role="search">
      <i className="bi bi-search cc-search-icon" aria-hidden="true" />
      <input
        name="search"
        type="search"
        className="cc-search-input"
        placeholder={placeholder || 'Search books, calculators, laptops…'}
        value={query}
        autoComplete="off"
        role="combobox"
        aria-autocomplete="list"
        aria-expanded={Boolean(showList)}
        aria-controls={listId}
        aria-activedescendant={showList && active >= 0 ? optionId(active) : undefined}
        onChange={(e) => {
          setQuery(e.target.value);
          setTyping(true);
          if (onSearch && e.target.value === '') onSearch('');
        }}
        onKeyDown={onKeyDown}
        onFocus={() => suggest.results.length && setOpen(true)}
        onBlur={close}
        aria-label="Search products"
      />
      {withCategory && (
        <select name="category" className="cc-search-select" value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.slug} value={c.slug}>{c.name}</option>
          ))}
        </select>
      )}
      <button type="submit" className="btn btn-primary cc-search-btn">
        <span className="d-none d-sm-inline">Search</span>
        <i className="bi bi-arrow-right d-sm-none" />
      </button>

      {showList && (
        // onMouseDown keeps the input focused, so a click lands before the list closes on blur.
        <div className="cc-suggest" onMouseDown={(e) => e.preventDefault()}>
          {suggest.correctedQuery && (
            <button type="button" className="cc-suggest-fix" onClick={() => { setQuery(suggest.correctedQuery); runSearch(suggest.correctedQuery); }}>
              <i className="bi bi-spellcheck" /><span>Did you mean <strong>{suggest.correctedQuery}</strong>?</span>
            </button>
          )}
          <ul id={listId} role="listbox" aria-label="Suggested products">
            {suggest.results.map((item, i) => (
              <li
                key={item.id}
                id={optionId(i)}
                role="option"
                aria-selected={i === active}
                className={i === active ? 'is-active' : ''}
                onClick={() => openProduct(item)}
                onMouseEnter={() => setActive(i)}
              >
                {item.image
                  ? <img src={item.image} alt="" onError={handleImageError(item.categoryName)} />
                  : <span className="cc-suggest-noimg"><i className="bi bi-image" /></span>}
                <span className="cc-suggest-text">
                  <span className="cc-suggest-name">{item.name}</span>
                  <small>{item.categoryName} · {formatPrice(item.price)}</small>
                </span>
              </li>
            ))}
          </ul>
          {query.trim() && (
            <button type="button" className="cc-suggest-all" onClick={() => runSearch(query)}>
              <i className="bi bi-search" />See all results for “{query.trim()}”
            </button>
          )}
        </div>
      )}
    </form>
  );
}
