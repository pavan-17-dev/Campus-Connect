import { describe, expect, it } from 'vitest';
import { correctQuery, relatedTo, similarity } from './fuzzy';

const vocab = ['casio', 'calculator', 'notebooks', 'headphones', 'books'];

describe('fuzzy search helpers', () => {
  it('scores similar words', () => {
    expect(similarity('book', 'book')).toBe(1);
    expect(similarity('calculater', 'calculator')).toBeGreaterThan(0.85);
    expect(similarity('laptop', 'kettle')).toBeLessThan(0.5);
  });

  it('corrects only misspelled words', () => {
    expect(correctQuery('casio calculater', vocab)).toBe('casio calculator');
    expect(correctQuery('notebook', vocab)).toBeNull(); // plural of a known word
    expect(correctQuery('xyzqw', vocab)).toBeNull();
  });

  it('finds related items, best first', () => {
    const items = [{ t: 'Study Lamp' }, { t: 'Sony Headphones' }];
    expect(relatedTo('headphone', items, (i) => i.t)).toEqual([{ t: 'Sony Headphones' }]);
    expect(relatedTo('xyzqw', items, (i) => i.t)).toEqual([]);
  });
});
