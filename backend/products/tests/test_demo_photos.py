"""Real photos in backend/demo_photos/ must replace the demo cards and survive restarts."""
import io
import shutil
import tempfile
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from core.testing import make_product, make_user
from products.demo_photos import PHOTO_NAMES, prepare
from products.management.commands.seed_demo_data import PRODUCTS, make_image
from products.models import ProductImage

CALCULATOR = "Casio fx-991ES Plus Scientific Calculator"
LAB_COAT = "White Lab Coat – Full Sleeves (Size M)"


def save_photo(path, size=(2400, 1200), color="red", fmt=None, **options):
    Image.new("RGB", size, color).save(path, fmt, **options)


class DemoPhotoTests(TestCase):
    def setUp(self):
        self.media = Path(tempfile.mkdtemp())
        self.photos = Path(tempfile.mkdtemp())
        for folder in (self.media, self.photos):
            self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=self.media, DEMO_PHOTOS_DIR=self.photos)
        override.enable()
        self.addCleanup(override.disable)

        self.priya = make_user("priya.nair@bmsce.ac.in")      # demo seller of the calculator
        self.karthik = make_user("karthik.iyer@bmsce.ac.in")  # demo seller of the lab coat
        self.calculator = self.demo_listing(CALCULATOR, self.priya, "electronics")

    def demo_listing(self, title, seller, slug):
        product = make_product(seller, title=title, category_slug=slug)
        for variant in range(2):  # the generated title cards
            ProductImage.objects.create(product=product, image=make_image(title, slug, variant))
        return product

    def sync(self):
        out = io.StringIO()
        call_command("demo_photos", stdout=out)
        return out.getvalue()

    def names(self, product):
        return list(product.images.values_list("image", flat=True))

    def test_every_demo_listing_has_a_file_name(self):
        self.assertEqual(set(PHOTO_NAMES), {row[0] for row in PRODUCTS})
        self.assertEqual(len(set(PHOTO_NAMES.values())), len(PHOTO_NAMES))

    def test_folder_photos_replace_the_generated_cards(self):
        cards = self.names(self.calculator)
        save_photo(self.photos / "casio-calculator.jpg")
        save_photo(self.photos / "Casio-Calculator-2.PNG", color="blue")

        output = self.sync()

        names = self.names(self.calculator)
        self.assertEqual(len(names), 2)
        self.assertTrue(names[0].startswith("products/demo/casio-calculator-1-") and names[0].endswith(".jpg"))
        self.assertTrue(names[1].startswith("products/demo/casio-calculator-2-") and names[1].endswith(".png"))
        for name in names:
            with Image.open(self.media / name) as image:
                self.assertLessEqual(max(image.size), 1600)  # shrunk from 2400 px
        for card in cards:
            self.assertFalse((self.media / card).exists())    # old card files removed
        self.assertIn("1 listing(s) updated", output)

    def test_running_again_changes_nothing(self):
        save_photo(self.photos / "casio-calculator.jpg")
        self.sync()
        ids = list(self.calculator.images.values_list("id", flat=True))

        output = self.sync()

        self.assertEqual(list(self.calculator.images.values_list("id", flat=True)), ids)
        self.assertIn("0 listing(s) updated, 0 restored, 1 unchanged", output)

    def test_photos_come_back_after_the_server_loses_its_files(self):
        save_photo(self.photos / "casio-calculator.jpg")
        self.sync()
        ids = list(self.calculator.images.values_list("id", flat=True))
        shutil.rmtree(self.media)  # what a free-plan restart does to uploaded files

        output = self.sync()

        self.assertIn("1 restored", output)
        self.assertEqual(list(self.calculator.images.values_list("id", flat=True)), ids)
        self.assertTrue((self.media / self.names(self.calculator)[0]).is_file())

    def test_a_changed_photo_replaces_the_old_one(self):
        save_photo(self.photos / "casio-calculator.jpg")
        self.sync()
        old = self.names(self.calculator)[0]

        save_photo(self.photos / "casio-calculator.jpg", color="green")
        self.sync()

        new = self.names(self.calculator)
        self.assertEqual(len(new), 1)
        self.assertNotEqual(new[0], old)
        self.assertFalse((self.media / old).exists())

    def test_broken_and_misnamed_files_are_reported_not_fatal(self):
        lab_coat = self.demo_listing(LAB_COAT, self.karthik, "clothing")
        cards = self.names(lab_coat)
        (self.photos / "lab-coat.jpg").write_bytes(b"this is not a picture")
        save_photo(self.photos / "casio-calculater.jpg")  # typo
        (self.photos / "README.md").write_text("ignored")

        output = self.sync()

        self.assertIn("lab-coat.jpg: not a readable image", output)
        self.assertIn("casio-calculater.jpg: name matches no demo listing", output)
        self.assertNotIn("demo_photos/README.md:", output)  # the guide is not a photo
        self.assertEqual(self.names(lab_coat), cards)  # left as it was

    def test_only_the_demo_sellers_listing_is_changed(self):
        copy = make_product(make_user("someone@bmsce.ac.in"), title=CALCULATOR, category_slug="electronics")
        ProductImage.objects.create(product=copy, image=f"products/{copy.pk}/own.jpg")
        lab_coat = self.demo_listing(LAB_COAT, self.karthik, "clothing")
        cards = self.names(lab_coat)
        save_photo(self.photos / "casio-calculator.jpg")

        self.sync()

        self.assertEqual(self.names(copy), [f"products/{copy.pk}/own.jpg"])  # a student's own listing
        self.assertEqual(self.names(lab_coat), cards)                       # no photo in the folder

    def test_at_most_five_photos_per_listing(self):
        for number in range(1, 8):
            save_photo(self.photos / f"casio-calculator-{number}.jpg", size=(50, 50))
        self.sync()
        self.assertEqual(len(self.names(self.calculator)), 5)

    def test_photos_are_turned_upright_and_lose_their_hidden_details(self):
        path = self.photos / "casio-calculator.jpg"
        exif = Image.Exif()
        exif[0x0112] = 6        # "rotate 90°", as phones save portrait photos
        exif[0x010F] = "Phone"  # camera maker; GPS data would be stored the same way
        save_photo(path, size=(200, 100), fmt="JPEG", exif=exif)

        data, ext = prepare(path)

        with Image.open(io.BytesIO(data)) as image:
            self.assertEqual(image.size, (100, 200))
            self.assertEqual(len(image.getexif()), 0)
        self.assertEqual(ext, ".jpg")

    def test_repair_media_restores_folder_photos_instead_of_cards(self):
        save_photo(self.photos / "casio-calculator.jpg")
        self.sync()
        name = self.names(self.calculator)[0]
        (self.media / name).unlink()

        out = io.StringIO()
        call_command("repair_media", stdout=out)

        self.assertEqual(self.names(self.calculator), [name])
        self.assertTrue((self.media / name).is_file())
        self.assertIn("0 regenerated, 0 still missing", out.getvalue())

    def test_seed_demo_data_uses_folder_photos(self):
        save_photo(self.photos / "dell-laptop.jpg")
        call_command("seed_demo_data", stdout=io.StringIO())

        from products.models import Product
        laptop = Product.objects.get(title__startswith="Dell Inspiron", seller__email="rohan.kulkarni@rvce.edu.in")
        names = self.names(laptop)
        self.assertEqual(len(names), 1)
        self.assertTrue(names[0].startswith("products/demo/dell-laptop-1-"))
        other = Product.objects.get(title__startswith="Engineering Mathematics", seller__email="aarav.sharma@bmsce.ac.in")
        self.assertEqual(len(self.names(other)), 2)  # no photo in the folder: generated cards
