"""Uploaded photos must always live in MEDIA_ROOT, whatever folder commands run from."""
import os
import shutil
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

from config import settings as project_settings
from core.testing import make_product, make_user
from products.models import ProductImage


class MediaRootSettingTests(TestCase):
    def test_empty_value_means_default(self):
        default = project_settings.BASE_DIR / "media"
        with mock.patch.dict(os.environ, {"MEDIA_ROOT": ""}):
            self.assertEqual(project_settings.env_path("MEDIA_ROOT", default), default)
        with mock.patch.dict(os.environ, {"MEDIA_ROOT": "   "}):
            self.assertEqual(project_settings.env_path("MEDIA_ROOT", default), default)

    def test_relative_paths_are_inside_backend_not_the_current_folder(self):
        with mock.patch.dict(os.environ, {"MEDIA_ROOT": "uploads"}):
            path = project_settings.env_path("MEDIA_ROOT", "unused")
        self.assertTrue(path.is_absolute())
        self.assertEqual(path, (project_settings.BASE_DIR / "uploads").resolve())

    def test_absolute_paths_are_kept(self):
        with mock.patch.dict(os.environ, {"MEDIA_ROOT": "/var/data/media"}):
            self.assertEqual(project_settings.env_path("MEDIA_ROOT", "unused"), Path("/var/data/media"))


class RepairMediaCommandTests(TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())      # pretend backend/ folder
        self.media = self.base / "media"
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.override = override_settings(BASE_DIR=self.base, MEDIA_ROOT=self.media)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.seller = make_user("seller@bmsce.ac.in")

    def run_command(self, *args):
        out = StringIO()
        with mock.patch("os.getcwd", return_value=str(self.base)):
            call_command("repair_media", *args, stdout=out)
        return out.getvalue()

    def test_moves_photos_saved_in_the_wrong_folder(self):
        product = make_product(self.seller, title="My own laptop listing")
        image = ProductImage.objects.create(product=product, image=f"products/{product.pk}/laptop.jpg")
        misplaced = self.base / image.image.name     # where an empty MEDIA_ROOT= put it
        misplaced.parent.mkdir(parents=True)
        misplaced.write_bytes(b"jpeg-bytes")

        output = self.run_command("--dry-run")
        self.assertIn("1 moved", output)
        self.assertTrue(misplaced.exists())          # dry run changes nothing

        output = self.run_command()
        self.assertIn("1 moved", output)
        self.assertEqual((self.media / image.image.name).read_bytes(), b"jpeg-bytes")
        self.assertFalse(misplaced.exists())
        self.assertFalse((self.base / "products").exists())  # empty folders tidied up
        self.assertIn("1 already fine", self.run_command())   # safe to run again

    def test_regenerates_missing_demo_photos_and_reports_others(self):
        demo = make_product(self.seller, title="Casio fx-991ES Plus Scientific Calculator", category_slug="electronics")
        ProductImage.objects.create(product=demo, image=f"products/{demo.pk}/gone.jpg")
        own = make_product(self.seller, title="A student's own listing")
        ProductImage.objects.create(product=own, image=f"products/{own.pk}/gone.jpg")

        output = self.run_command()
        self.assertIn("1 regenerated", output)
        self.assertIn("1 still missing", output)
        new_name = demo.images.get().image.name
        self.assertTrue((self.media / new_name).exists())

        output = self.run_command("--regenerate-all")
        self.assertIn("1 regenerated", output)
        self.assertIn("0 still missing", output)
