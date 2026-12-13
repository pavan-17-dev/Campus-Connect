"""Listings can now hold several units (quantity).

Existing listings start with 1 unit. A listing whose unit is already taken by an
accepted order, or was handed over in a completed order, has 0 units left.
"""
import django.core.validators
from django.conf import settings
from django.db import migrations, models


def set_existing_stock(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    Order = apps.get_model("orders", "Order")
    taken = Order.objects.filter(status="accepted").values("product_id")
    handed_over = Order.objects.filter(status="completed", product__status="sold").values("product_id")
    Product.objects.filter(pk__in=taken).update(quantity=0)
    Product.objects.filter(pk__in=handed_over).update(quantity=0)


class Migration(migrations.Migration):

    dependencies = [
        ("products", "0003_wishlist"),
        ("orders", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="quantity",
            field=models.PositiveSmallIntegerField(
                default=1,
                help_text="How many units are still available (0 = all reserved or sold).",
                validators=[django.core.validators.MaxValueValidator(100)],
            ),
        ),
        migrations.RunPython(set_existing_stock, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="product",
            constraint=models.CheckConstraint(
                condition=models.Q(("quantity__gte", 0)),
                name="product_quantity_not_negative",
            ),
        ),
    ]
