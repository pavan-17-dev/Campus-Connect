from django.urls import reverse

from core.testing import APITestBase, make_product, make_user

WISHLIST = reverse("wishlist")


class WishlistTests(APITestBase):
    def setUp(self):
        super().setUp()
        self.seller = make_user("seller@bmsce.ac.in")
        self.student = make_user("student2@bmsce.ac.in")
        self.book = make_product(self.seller, title="Data Structures Book")
        self.calc = make_product(self.seller, title="Casio Calculator", category_slug="electronics")

    def test_requires_login(self):
        self.assertEqual(self.client.get(WISHLIST).status_code, 401)
        self.assertEqual(self.client.post(WISHLIST, {"product": self.book.pk}).status_code, 401)

    def test_add_list_remove(self):
        self.login(self.student)
        self.assertEqual(self.client.post(WISHLIST, {"product": self.book.pk}).status_code, 201)
        self.assertEqual(self.client.post(WISHLIST, {"product": self.calc.pk}).status_code, 201)
        self.assertEqual(self.client.post(WISHLIST, {"product": self.book.pk}).status_code, 200)  # already saved
        titles = [p["title"] for p in self.client.get(WISHLIST).data]
        self.assertEqual(titles, ["Casio Calculator", "Data Structures Book"])  # newest first
        self.assertEqual(self.client.delete(reverse("wishlist-item", args=[self.book.pk])).status_code, 204)
        self.assertEqual(self.client.delete(reverse("wishlist-item", args=[self.book.pk])).status_code, 404)
        self.assertEqual(len(self.client.get(WISHLIST).data), 1)

    def test_wishlists_are_private_and_validated(self):
        self.login(self.student)
        self.client.post(WISHLIST, {"product": self.book.pk})
        self.login(make_user("other@bmsce.ac.in"))
        self.assertEqual(self.client.get(WISHLIST).data, [])
        self.assertEqual(self.client.post(WISHLIST, {"product": 999999}).status_code, 404)
        self.assertEqual(self.client.post(WISHLIST, {}).status_code, 400)
