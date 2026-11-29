"""
Database tests: PostgreSQL connection, CRUD through the Django ORM, relationships,
cascade rules, unique/check constraints, validation and transaction integrity.
"""
from decimal import Decimal
from unittest import mock

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from accounts.models import StudentProfile, User
from core.models import ContactMessage
from core.testing import category, make_product, make_user
from messaging import services as chat
from messaging.models import Conversation, Message
from notifications.models import Notification
from orders import services as order_services
from orders.models import Order
from products.models import Category, Product, ProductImage, WishlistItem


def integrity_error(test, func):
    """Assert that `func` violates a database constraint (without breaking the test transaction)."""
    with test.assertRaises(IntegrityError):
        with transaction.atomic():
            func()


class ConnectionTests(TestCase):
    def test_postgresql_connection(self):
        self.assertEqual(connection.vendor, "postgresql", "Tests should run against PostgreSQL (set DATABASE_URL)")
        with connection.cursor() as cursor:
            cursor.execute("SELECT version()")
            self.assertIn("PostgreSQL", cursor.fetchone()[0])

    def test_default_categories_seeded_by_migration(self):
        slugs = set(Category.objects.values_list("slug", flat=True))
        for slug in ("electronics", "books", "furniture", "clothing", "stationery", "sports", "other"):
            self.assertIn(slug, slugs)


class CrudTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@bmsce.ac.in")

    def test_create_read_update_delete_product(self):
        product = Product.objects.create(
            title="Scientific Calculator", description="Casio fx-991ES, exam approved, with cover.",
            price=Decimal("750"), category=category("electronics"), seller=self.seller, location="CSE Block",
        )
        # Read
        fetched = Product.objects.get(pk=product.pk)
        self.assertEqual(fetched.title, "Scientific Calculator")
        self.assertEqual(fetched.status, Product.Status.AVAILABLE)  # default value
        self.assertEqual(fetched.campus, self.seller.profile.college)  # filled from the seller's profile
        # Update
        Product.objects.filter(pk=product.pk).update(price=Decimal("700"))
        fetched.refresh_from_db()
        self.assertEqual(fetched.price, Decimal("700.00"))
        self.assertIsNotNone(fetched.updated_at)
        # Delete
        fetched.delete()
        self.assertFalse(Product.objects.filter(pk=product.pk).exists())

    def test_search_filter_sort_with_orm(self):
        make_product(self.seller, title="Data Structures Book", price=Decimal("300"))
        make_product(self.seller, title="Dell Laptop", price=Decimal("32000"), category_slug="electronics")
        make_product(self.seller, title="Casio Calculator", price=Decimal("750"), category_slug="electronics")
        self.assertEqual(Product.objects.filter(title__icontains="laptop").count(), 1)
        electronics = Product.objects.filter(category__slug="electronics", price__lte=1000)
        self.assertEqual([p.title for p in electronics], ["Casio Calculator"])
        cheapest_first = list(Product.objects.order_by("price").values_list("title", flat=True))
        self.assertEqual(cheapest_first[0], "Data Structures Book")


class RelationshipTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@bmsce.ac.in", college="RV College of Engineering", student_id="1rv22cs001")
        self.buyer = make_user("buyer@bmsce.ac.in")
        self.product = make_product(self.seller)

    def test_one_user_one_profile(self):
        self.assertIsInstance(self.seller.profile, StudentProfile)
        self.assertEqual(self.seller.profile.college, "RV College of Engineering")
        self.assertEqual(self.seller.profile.student_id, "1RV22CS001")  # stored upper-case
        integrity_error(self, lambda: StudentProfile.objects.create(user=self.seller))  # a second profile

    def test_one_to_many_relationships(self):
        make_product(self.seller, title="Second listing")
        self.assertEqual(self.seller.products.count(), 2)  # user → products
        self.assertEqual(category("books").products.count(), 2)  # category → products
        ProductImage.objects.create(product=self.product, image="products/x/a.jpg")
        ProductImage.objects.create(product=self.product, image="products/x/b.jpg")
        self.assertEqual(self.product.images.count(), 2)  # product → images
        order = order_services.place_order(buyer=self.buyer, product_id=self.product.pk)
        self.assertEqual(list(self.buyer.orders_placed.all()), [order])  # buyer → orders
        self.assertEqual(list(self.seller.orders_received.all()), [order])  # seller → orders
        self.assertEqual(list(self.product.orders.all()), [order])  # product → order history

    def test_many_to_many_wishlist(self):
        other = make_product(self.seller, title="Another item")
        self.product.wishlisted_by.add(self.buyer)
        other.wishlisted_by.add(self.buyer)
        self.assertEqual(self.buyer.wishlist.count(), 2)
        self.assertEqual(self.product.wishlisted_by.count(), 1)
        integrity_error(self, lambda: WishlistItem.objects.create(user=self.buyer, product=self.product))

    def test_messages_between_users(self):
        conversation, _ = chat.get_or_create_conversation(self.buyer, self.seller, self.product)
        chat.send_message(conversation, self.buyer, "Is it available?")
        self.assertEqual(self.buyer.messages_sent.count(), 1)
        self.assertEqual(self.seller.messages_received.count(), 1)
        self.assertEqual(conversation.messages.get().receiver, self.seller)

    def test_delete_rules(self):
        ProductImage.objects.create(product=self.product, image="products/x/a.jpg")
        WishlistItem.objects.create(user=self.buyer, product=self.product)
        order = order_services.place_order(buyer=self.buyer, product_id=self.product.pk)
        order_services.cancel_order(order_id=order.pk, user=self.buyer)

        # PROTECT: a category that still has products cannot be deleted.
        with self.assertRaises(ProtectedError):
            category("books").delete()
        # CASCADE: deleting a product removes its images and wishlist entries...
        self.product.delete()
        self.assertEqual(ProductImage.objects.count(), 0)
        self.assertEqual(WishlistItem.objects.count(), 0)
        # ...but SET_NULL keeps the order history.
        order.refresh_from_db()
        self.assertIsNone(order.product)
        self.assertEqual(order.product_title, "Engineering Mathematics Textbook")
        # CASCADE: deleting a user removes their profile.
        seller_id = self.seller.pk
        self.seller.delete()
        self.assertFalse(StudentProfile.objects.filter(user_id=seller_id).exists())


class ConstraintTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@bmsce.ac.in", student_id="1BM23CS001")
        self.buyer = make_user("buyer@bmsce.ac.in")
        self.product = make_product(self.seller)

    def test_unique_constraints(self):
        integrity_error(self, lambda: User.objects.create(email="seller@bmsce.ac.in", username="dup", full_name="Dup"))
        clash = make_user("third@bmsce.ac.in")
        clash.profile.student_id = "1bm23cs001"
        integrity_error(self, clash.profile.save)  # same student ID (case-insensitive after upper-casing)
        # Blank student IDs are allowed for many users.
        make_user("a@bmsce.ac.in")
        make_user("b@bmsce.ac.in")

    def test_order_constraints(self):
        Order.objects.create(buyer=self.buyer, seller=self.seller, product=self.product, product_title="x", unit_price=1, total_price=1)
        # Duplicate active order for the same buyer + product
        integrity_error(self, lambda: Order.objects.create(
            buyer=self.buyer, seller=self.seller, product=self.product, product_title="x", unit_price=1, total_price=1))
        # Buyer cannot be the seller
        integrity_error(self, lambda: Order.objects.create(
            buyer=self.seller, seller=self.seller, product=self.product, product_title="x", unit_price=1, total_price=1))
        # Only one accepted order per product
        other = make_user("c@bmsce.ac.in")
        Order.objects.create(buyer=other, seller=self.seller, product=self.product, product_title="x", unit_price=1, total_price=1, status="accepted")
        third = make_user("d@bmsce.ac.in")
        integrity_error(self, lambda: Order.objects.create(
            buyer=third, seller=self.seller, product=self.product, product_title="x", unit_price=1, total_price=1, status="accepted"))

    def test_check_constraints(self):
        integrity_error(self, lambda: Product.objects.create(
            title="Free thing", description="x" * 30, price=0, category=category("other"), seller=self.seller, location="Gate"))
        integrity_error(self, lambda: Message.objects.create(
            conversation=Conversation.objects.create(participant_one=self.seller, participant_two=self.buyer)
            if self.seller.pk < self.buyer.pk else Conversation.objects.create(participant_one=self.buyer, participant_two=self.seller),
            sender=self.buyer, receiver=self.buyer, content="hi"))
        high, low = sorted([self.seller, self.buyer], key=lambda u: u.pk, reverse=True)
        integrity_error(self, lambda: Conversation.objects.create(participant_one=high, participant_two=low))

    def test_model_validation_rejects_invalid_data(self):
        product = Product(
            title="T" * 121, description="Too expensive", price=Decimal("999999"),
            category=category("books"), seller=self.seller, location="",
        )
        with self.assertRaises(ValidationError) as ctx:
            product.full_clean()
        self.assertTrue({"title", "price", "location"} <= set(ctx.exception.message_dict))

        profile = self.buyer.profile
        profile.phone, profile.student_id = "12345", "bad id!"
        with self.assertRaises(ValidationError) as ctx:
            profile.full_clean()
        self.assertTrue({"phone", "student_id"} <= set(ctx.exception.message_dict))

        with self.assertRaises(ValidationError):
            ContactMessage(name="", email="not-an-email", message="").full_clean()


class TransactionIntegrityTests(TestCase):
    def setUp(self):
        self.seller = make_user("seller@bmsce.ac.in")
        self.buyer = make_user("buyer@bmsce.ac.in")
        self.product = make_product(self.seller)
        self.order = order_services.place_order(buyer=self.buyer, product_id=self.product.pk)

    def test_failed_accept_rolls_back_everything(self):
        """If any step of accepting fails, neither the order nor the product changes."""
        with mock.patch.object(Product, "save", side_effect=RuntimeError("disk full")):
            with self.assertRaises(RuntimeError):
                order_services.accept_order(order_id=self.order.pk, user=self.seller)
        self.order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(self.order.status, "pending")
        self.assertEqual(self.product.status, "available")
        self.assertFalse(Notification.objects.filter(type="order_accepted").exists())

    def test_order_lifecycle_keeps_product_status_consistent(self):
        order_services.accept_order(order_id=self.order.pk, user=self.seller)
        self.product.refresh_from_db()
        self.assertEqual(self.product.status, "reserved")
        order_services.cancel_order(order_id=self.order.pk, user=self.buyer)
        self.product.refresh_from_db()
        self.assertEqual(self.product.status, "available")

        second = order_services.place_order(buyer=self.buyer, product_id=self.product.pk)
        order_services.accept_order(order_id=second.pk, user=self.seller)
        order_services.complete_order(order_id=second.pk, user=self.seller)
        self.product.refresh_from_db()
        self.assertEqual(self.product.status, "sold")
        self.assertEqual(list(Order.objects.filter(product=self.product).values_list("status", flat=True).order_by("id")),
                         ["cancelled", "completed"])
