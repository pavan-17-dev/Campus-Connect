/**
 * Spelling-tolerant matching for the offline sample-data mode. The real app does
 * this on the server (backend/products/search.py, with PostgreSQL's pg_trgm).
 */
export const words = (text = '') => text.toLowerCase().match(/[a-z]+/g) || [];

/** 1 = identical, 0 = nothing in common (based on edit distance). */
export const similarity = (a, b) => {
  if (a === b) return 1;
  const prev = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    let diag = prev[0];
    prev[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const tmp = prev[j];
      prev[j] = Math.min(prev[j] + 1, prev[j - 1] + 1, diag + (a[i - 1] === b[j - 1] ? 0 : 1));
      diag = tmp;
    }
  }
  return 1 - prev[b.length] / Math.max(a.length, b.length);
};

const known = (w, vocab) => vocab.has(w) || vocab.has(w.replace(/s$/, '')) || vocab.has(`${w}s`) || vocab.has(`${w}es`);

/** "calculater" → "calculator". Returns null when every word is already known. */
export const correctQuery = (query, vocabulary) => {
  const vocab = new Set(vocabulary);
  let changed = false;
  const fixed = query.split(/(\s+)/).map((token) => {
    const w = token.toLowerCase();
    if (w.length < 3 || !/^[a-z]+$/.test(w) || known(w, vocab)) return token;
    let best = null;
    let bestScore = 0.7; // minimum similarity to count as a typo
    vocab.forEach((v) => {
      const s = similarity(w, v);
      if (s > bestScore) [best, bestScore] = [v, s];
    });
    if (best) changed = true;
    return best || token;
  });
  return changed ? fixed.join('').trim() : null;
};

/** Items whose title or category words look like the query words, best first. */
export const relatedTo = (query, items, textOf, limit = 8) => {
  const terms = words(query).filter((w) => w.length >= 3);
  if (!terms.length) return [];
  return items
    .map((item) => {
      const candidates = words(textOf(item));
      const score = Math.max(0, ...terms.flatMap((t) => candidates.map((c) => similarity(t, c))));
      return { item, score };
    })
    .filter((x) => x.score >= 0.6)
    .sort((a, b) => b.score - a.score)
    .slice(0, limit)
    .map((x) => x.item);
};
