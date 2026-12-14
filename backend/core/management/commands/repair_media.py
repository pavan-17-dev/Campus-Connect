"""
python manage.py repair_media [--regenerate-all] [--dry-run]

Finds uploaded photos (product images, profile pictures, category images) whose
files are missing from MEDIA_ROOT and fixes them:

1. If the file was saved in the wrong place – older versions of .env.example had an
   empty `MEDIA_ROOT=` line, which saved photos into whichever folder a command was
   run from (e.g. backend/products/2/… or <project>/products/2/…) – it is moved
   into MEDIA_ROOT.
2. If it can't be found and belongs to a demo listing, a new demo image is generated.
   With --regenerate-all, a placeholder is generated for every missing product photo.

It first copies the real photos in backend/demo_photos/ into place (see
products/demo_photos.py), so demo listings with a photo there get that photo back
instead of a generated card.
"""
import shutil
from pathlib import Path

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand

from accounts.models import StudentProfile
from products.demo_photos import sync_demo_photos
from products.management.commands.seed_demo_data import PRODUCTS, make_image
from products.models import Category, ProductImage

DEMO_TITLES = {row[0] for row in PRODUCTS}


def candidate_folders():
    """Places where a misplaced MEDIA_ROOT may have put files."""
    folders = [Path(settings.BASE_DIR), Path(settings.BASE_DIR).parent, Path.cwd()]
    unique = []
    for folder in folders:
        folder = folder.resolve()
        if folder not in unique and folder != Path(settings.MEDIA_ROOT).resolve():
            unique.append(folder)
    return unique


class Command(BaseCommand):
    help = "Move misplaced uploaded photos into MEDIA_ROOT and regenerate missing demo images."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only report what would be done")
        parser.add_argument(
            "--regenerate-all", action="store_true",
            help="Also create a placeholder photo for missing images of listings that are not demo data",
        )

    def handle(self, *args, dry_run=False, regenerate_all=False, **options):
        media_root = Path(settings.MEDIA_ROOT)
        self.stdout.write(f"MEDIA_ROOT = {media_root}")
        if not dry_run:
            sync_demo_photos(log=self.stdout.write)
        counts = {"ok": 0, "moved": 0, "regenerated": 0, "missing": 0}

        def find_misplaced(name):
            for folder in candidate_folders():
                path = folder / name
                if path.is_file():
                    return path
            return None

        def fix(name, label, regenerate=None):
            if not name:
                return
            if default_storage.exists(name):
                counts["ok"] += 1
                return
            found = find_misplaced(name)
            if found:
                self.stdout.write(f"  move  {found} → {media_root / name}")
                if not dry_run:
                    (media_root / name).parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(found), str(media_root / name))
                    self._remove_empty_parents(found.parent, stop_at=found.parents[len(Path(name).parts) - 1])
                counts["moved"] += 1
            elif regenerate:
                self.stdout.write(f"  new   {label}")
                if not dry_run:
                    regenerate()
                counts["regenerated"] += 1
            else:
                self.stdout.write(self.style.WARNING(f"  lost  {label}: {name} (re-upload this photo)"))
                counts["missing"] += 1

        for image in ProductImage.objects.select_related("product__category").order_by("id"):
            product = image.product

            def regenerate(image=image, product=product):
                variant = list(product.images.order_by("id").values_list("id", flat=True)).index(image.id)
                new_file = make_image(product.title, product.category.slug, variant % 2)
                image.image.save(new_file.name, new_file, save=True)

            can_regenerate = regenerate_all or product.title in DEMO_TITLES
            fix(image.image.name, f'photo of "{product.title}"', regenerate if can_regenerate else None)

        for profile in StudentProfile.objects.exclude(profile_picture="").exclude(profile_picture__isnull=True):
            fix(profile.profile_picture.name, f"profile photo of {profile.user.email}")
        for category in Category.objects.exclude(image="").exclude(image__isnull=True):
            fix(category.image.name, f"image of category {category.name}")

        summary = (
            f"{counts['ok']} already fine, {counts['moved']} moved, "
            f"{counts['regenerated']} regenerated, {counts['missing']} still missing"
        )
        prefix = "Dry run – nothing changed. Would do: " if dry_run else "Done: "
        style = self.style.WARNING if counts["missing"] else self.style.SUCCESS
        self.stdout.write(style(prefix + summary))

    @staticmethod
    def _remove_empty_parents(folder, stop_at):
        """Tidy up the now-empty folders the misplaced files lived in (never above stop_at)."""
        folder, stop_at = Path(folder), Path(stop_at)
        while folder != stop_at and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
