import { describe, expect, it } from 'vitest';
import { discountPercent, formatPrice, timeAgo } from './format';

describe('formatPrice', () => {
  it('formats Indian Rupees with Indian digit grouping', () => {
    expect(formatPrice(32000)).toBe('₹32,000');
    expect(formatPrice(150000)).toBe('₹1,50,000');
    expect(formatPrice('750.00')).toBe('₹750');
  });
});

describe('discountPercent', () => {
  it('returns the rounded saving, or 0 without an original price', () => {
    expect(discountPercent(450, 1150)).toBe(61);
    expect(discountPercent(450)).toBe(0);
    expect(discountPercent(500, 400)).toBe(0);
  });
});

describe('timeAgo', () => {
  it('describes how long ago something happened', () => {
    const minutesAgo = (m) => new Date(Date.now() - m * 60000).toISOString();
    expect(timeAgo(minutesAgo(0))).toBe('just now');
    expect(timeAgo(minutesAgo(5))).toBe('5 minutes ago');
    expect(timeAgo(minutesAgo(60 * 24 * 3))).toBe('3 days ago');
  });
});
