from unittest import mock

from django.urls import reverse

from core.testing import APITestBase, make_product, make_user
from products import search

PRODUCTS = reverse("product-list")
SUGGEST = reverse("product-suggestions")


class SearchTestBase(APITestBase):
    def setUp(self):
        super().setUp()
        seller = make_user("seller@bmsce.ac.in")
        self.calculator = make_product(
            seller, title="Casio fx-991ES Scientific Calculator", category_slug="electronics",
            description="Exam approved calculator with 417 functions.",
        )
        self.headphones = make_product(
            seller, title="Sony Wireless Headphones", category_slug="electronics",
            description="Noise cancelling, 35 hour battery.",
        )
        self.book = make_product(seller, title="Engineering Mathematics – B.S. Grewal")
        self.sold_lamp = make_product(seller, title="Philips Study Lamp", category_slug="hostel", status="sold")

    def find(self, query, **params):
        res = self.client.get(PRODUCTS, {"search": query, **params})
        self.assertEqual(res.status_code, 200)
        return res.data


class SpellingCorrectionTests(SearchTestBase):
    def test_exact_search_needs_no_correction(self):
        data = self.find("calculator")
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["search"], {"query": "calculator", "corrected_query": None, "related_reason": None})
        self.assertEqual(data["related_results"], [])

    def test_misspelled_word_is_corrected(self):
        data = self.find("calculater")
        self.assertEqual(data["search"]["corrected_query"], "calculator")
        self.assertEqual([p["id"] for p in data["results"]], [self.calculator.pk])

    def test_only_the_misspelled_word_changes(self):
        data = self.find("casio calculater")
        self.assertEqual(data["search"]["corrected_query"], "casio calculator")
        self.assertEqual(data["count"], 1)

    def test_correction_respects_other_filters(self):
        data = self.find("calculater", category="books")
        self.assertEqual(data["count"], 0)  # the calculator is not a book
        self.assertIsNone(data["search"]["corrected_query"])

    def test_plurals_and_short_words_are_left_alone(self):
        self.assertIsNone(search.correct_query("headphone"))
        self.assertIsNone(search.correct_query("an fx"))

    def test_new_listings_are_learned_immediately(self):
        self.assertIsNone(search.correct_query("drafter"))
        make_product(make_user("s2@bmsce.ac.in"), title="Mini Drafter Set", category_slug="stationery")
        self.assertEqual(search.correct_query("drafteer"), "drafter")


class RelatedItemsTests(SearchTestBase):
    def test_similar_items_when_nothing_matches(self):
        data = self.find("electronic gadget")
        self.assertEqual(data["count"], 0)
        self.assertEqual(data["search"]["related_reason"], "similar")
        related = {p["id"] for p in data["related_results"]}
        self.assertEqual(related, {self.calculator.pk, self.headphones.pk})

    def test_similar_word_finds_the_item(self):
        data = self.find("earphone")
        related = [p["id"] for p in data["related_results"]] or [p["id"] for p in data["results"]]
        self.assertEqual(related[0], self.headphones.pk)

    def test_only_available_items_are_suggested(self):
        data = self.find("table lamp")
        self.assertNotIn(self.sold_lamp.pk, [p["id"] for p in data["related_results"]])

    def test_popular_items_when_nothing_is_similar(self):
        data = self.find("xyzqw")
        self.assertEqual(data["count"], 0)
        self.assertEqual(data["search"]["related_reason"], "popular")
        self.assertTrue(data["related_results"])

    def test_fallback_without_pg_trgm(self):
        with mock.patch.object(search, "trigram_available", return_value=False):
            data = self.find("headfones wireles")
        ids = [p["id"] for p in data["results"]] + [p["id"] for p in data["related_results"]]
        self.assertIn(self.headphones.pk, ids)

    def test_plain_list_has_no_search_keys(self):
        data = self.client.get(PRODUCTS).data
        self.assertNotIn("search", data)


class SuggestionTests(SearchTestBase):
    def test_suggests_while_typing(self):
        res = self.client.get(SUGGEST, {"q": "calc"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["results"][0]["title"], self.calculator.title)
        self.assertEqual(set(res.data["results"][0]), {"id", "title", "price", "category", "category_name", "image"})

    def test_suggestions_tolerate_typos(self):
        res = self.client.get(SUGGEST, {"q": "calculater"})
        self.assertEqual(res.data["corrected_query"], "calculator")
        self.assertEqual(res.data["results"][0]["id"], self.calculator.pk)

    def test_too_short_query_returns_nothing(self):
        self.assertEqual(self.client.get(SUGGEST, {"q": "c"}).data["results"], [])

    def test_sold_items_and_inactive_sellers_are_hidden(self):
        self.assertEqual(self.client.get(SUGGEST, {"q": "philips"}).data["results"], [])
        self.calculator.seller.is_active = False
        self.calculator.seller.save()
        self.assertEqual(self.client.get(SUGGEST, {"q": "casio"}).data["results"], [])
