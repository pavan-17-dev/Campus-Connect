"""
Forgiving product search.

The marketplace search (``?search=``) matches every word against the title and
description. When that finds nothing, two helpers make the result useful:

1. ``correct_query`` fixes spelling. Each word that is not a known word is
   replaced by the closest word used in listing titles or category names
   ("calculater" -> "calculator"). Python's ``difflib`` does the comparison.
2. ``related_products`` finds similar items when even the corrected search
   finds nothing ("earphones" -> headphones). It uses PostgreSQL's ``pg_trgm``
   extension, which compares words by their 3-letter pieces, so "earphones"
   and "headphones" score as close. If the extension is not installed, a
   slower pure-Python comparison gives the same kind of result.
"""
import difflib
import re

from django.db import connection
from django.db.models import Count, FloatField, Max, Q
from django.db.models.functions import Greatest

from .models import Category, Product

WORD = re.compile(r"[a-z]+")
MIN_WORD = 3            # shorter words ("of", "a") are never corrected
CORRECTION_CUTOFF = 0.75  # how close a word must be to count as a typo (0–1)
RELATED_MIN_SCORE = 0.3   # pg_trgm word similarity needed to count as "related"
_vocabulary_cache = {}
_trigram_ready = {}


def words(text):
    return WORD.findall((text or "").lower())


def apply_search(queryset, text):
    """Same rule as DRF's SearchFilter: every word must appear in the title or description."""
    for term in text.replace(",", " ").split():
        queryset = queryset.filter(Q(title__icontains=term) | Q(description__icontains=term))
    return queryset


def vocabulary():
    """Words used in visible listing titles and category names, rebuilt when listings change."""
    stamp = Product.objects.visible().aggregate(n=Count("id"), latest=Max("updated_at"))
    key = (stamp["n"], stamp["latest"], Category.objects.count())
    if key not in _vocabulary_cache:
        found = set()
        for text in list(Product.objects.visible().values_list("title", flat=True)) + list(
            Category.objects.values_list("name", flat=True)
        ):
            found.update(w for w in words(text) if len(w) >= MIN_WORD)
        _vocabulary_cache.clear()
        _vocabulary_cache[key] = sorted(found)
    return _vocabulary_cache[key]


def _known(word, known):
    return word in known or word.rstrip("s") in known or f"{word}s" in known or f"{word}es" in known


def correct_query(query):
    """Return the query with misspelled words fixed, or None if nothing needed fixing."""
    vocab = vocabulary()
    known = set(vocab)
    changed = False
    parts = []
    for token in re.split(r"(\s+)", query):
        word = token.lower()
        if len(word) < MIN_WORD or not word.isalpha() or _known(word, known):
            parts.append(token)
            continue
        match = difflib.get_close_matches(word, vocab, n=1, cutoff=CORRECTION_CUTOFF)
        parts.append(match[0] if match else token)
        changed = changed or bool(match)
    return "".join(parts).strip() if changed else None


def trigram_available():
    """True when PostgreSQL's pg_trgm extension is installed (checked once per database)."""
    alias = connection.alias
    if alias not in _trigram_ready:
        ready = False
        if connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 FROM pg_extension WHERE extname = 'pg_trgm'")
                ready = cursor.fetchone() is not None
        _trigram_ready[alias] = ready
    return _trigram_ready[alias]


def _search_terms(query):
    terms = [w for w in words(query) if len(w) >= MIN_WORD]
    return (terms or words(query))[:5]


def related_products(queryset, query, limit=8):
    """
    Listings similar to the query, best match first.
    Returns (items, reason): reason is "similar", or "popular" when nothing is close
    and the newest featured listings are suggested instead.
    """
    terms = _search_terms(query)
    items = []
    if terms and trigram_available():
        from django.contrib.postgres.search import TrigramWordSimilarity

        scores = []
        for term in terms:
            scores += [TrigramWordSimilarity(term, "title"), TrigramWordSimilarity(term, "category__name")]
        score = Greatest(*scores, output_field=FloatField()) if len(scores) > 1 else scores[0]
        items = list(
            queryset.annotate(match_score=score)
            .filter(match_score__gte=RELATED_MIN_SCORE)
            .order_by("-match_score", "-created_at")[:limit]
        )
    elif terms:
        items = _related_without_trigram(queryset, terms, limit)
    if items:
        return items, "similar"
    return list(queryset.order_by("-is_featured", "-created_at")[:limit]), "popular"


def _related_without_trigram(queryset, terms, limit):
    """Fallback for databases without pg_trgm: compare words in Python (fine for a campus-sized catalogue)."""
    scored = []
    for product in queryset.order_by("-created_at")[:500]:
        candidates = words(product.title) + words(product.category.name)
        best = max(
            (difflib.SequenceMatcher(None, term, word).ratio() for term in terms for word in candidates),
            default=0,
        )
        if best >= 0.6:
            scored.append((best, product))
    scored.sort(key=lambda pair: -pair[0])
    return [product for _, product in scored[:limit]]


def suggestions(queryset, query, limit=6):
    """Type-ahead suggestions for the search box: (items, corrected_query)."""
    items = list(apply_search(queryset, query).order_by("-is_featured", "-created_at")[:limit])
    corrected = None
    if not items:
        corrected = correct_query(query)
        if corrected:
            items = list(apply_search(queryset, corrected).order_by("-is_featured", "-created_at")[:limit])
    if len(items) < limit and trigram_available():
        found, reason = related_products(queryset.exclude(pk__in=[p.pk for p in items]), corrected or query, limit)
        if reason == "similar":
            items += found[: limit - len(items)]
    return items, corrected
