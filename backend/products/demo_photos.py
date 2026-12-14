"""
Real photos for the demo listings, stored with the code in backend/demo_photos/.

Render's free plan deletes uploaded files whenever the server restarts (also when it
goes to sleep), but files that are part of the build survive. So the build copies these
photos into MEDIA_ROOT and points the demo listings at them:

    backend/demo_photos/casio-calculator.jpg     → first photo of the Casio listing
    backend/demo_photos/casio-calculator-2.jpg   → second photo (up to 5)

A demo listing that has photos here always shows exactly those photos; the others keep
their generated title cards. Photos are turned upright, shrunk to at most 1600 px and
saved without their metadata (phone photos can contain the GPS location).
"""
import hashlib
import io
import re
from pathlib import Path

from django.conf import settings
from django.core.files.storage import default_storage
from django.db import transaction
from PIL import Image, ImageOps

PHOTO_EXTENSIONS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
MAX_SIDE = 1600

# File name (without extension) for each demo listing's photos.
PHOTO_NAMES = {
    "Engineering Mathematics – B.S. Grewal (44th Ed.)": "grewal-maths-book",
    "Casio fx-991ES Plus Scientific Calculator": "casio-calculator",
    "Dell Inspiron 15 Laptop – i5 11th Gen, 8GB RAM": "dell-laptop",
    "Wildcraft College Backpack – 35L": "wildcraft-backpack",
    "White Lab Coat – Full Sleeves (Size M)": "lab-coat",
    "Engineering Drawing Instrument Box + Mini Drafter": "drawing-instruments",
    "Sony WH-CH720N Noise Cancelling Headphones": "sony-headphones",
    "Data Structures Using C – Reema Thareja": "data-structures-book",
    "Hercules Roadeo Hybrid Bicycle": "hercules-bicycle",
    "SG English Willow Cricket Bat": "cricket-bat",
    "Philips LED Study Table Lamp": "study-lamp",
    "Prestige Electric Kettle 1.5L": "electric-kettle",
    "College Fest Hoodie – Navy Blue (Size L)": "fest-hoodie",
    "Classmate Notebooks – Pack of 6 (Unused)": "classmate-notebooks",
    "Redmi Note 12 Pro – 8GB/128GB": "redmi-phone",
    "Fastrack Analog Watch – Unisex": "fastrack-watch",
    "Yonex Badminton Racket + Shuttle Box": "badminton-racket",
    "Operating System Concepts – Galvin (9th Ed.)": "os-concepts-book",
}


def photos_dir():
    return Path(settings.DEMO_PHOTOS_DIR)


def find_photos():
    """{short name: [(number, path), ...]} plus the names of files that match no listing."""
    known = set(PHOTO_NAMES.values())
    found, unknown = {}, []
    folder = photos_dir()
    if not folder.is_dir():
        return found, unknown
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.name.startswith(".") or path.name.lower() == "readme.md":
            continue
        stem, ext = path.stem.lower().strip(), path.suffix.lower()
        match = re.fullmatch(r"(.+?)-([1-9])", stem)
        if stem in known:
            name, number = stem, 1
        elif match and match.group(1) in known:
            name, number = match.group(1), int(match.group(2))
        else:
            unknown.append(path.name)
            continue
        if ext not in PHOTO_EXTENSIONS:
            unknown.append(path.name)
            continue
        found.setdefault(name, []).append((number, path))
    for name in found:
        found[name] = sorted(found[name])[: settings.MAX_IMAGES_PER_PRODUCT]
    return found, unknown


def prepare(path):
    """Upright, at most MAX_SIDE px, no metadata. Returns (bytes, extension)."""
    with Image.open(path) as source:
        source.load()
        image = ImageOps.exif_transpose(source)
    ext = path.suffix.lower().replace(".jpeg", ".jpg")
    fmt = PHOTO_EXTENSIONS[ext]
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    if fmt == "JPEG" and image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    elif fmt == "WEBP" and image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA")
    out = io.BytesIO()
    options = {"quality": 85, "optimize": True} if fmt in ("JPEG", "WEBP") else {"optimize": True}
    image.save(out, fmt, **options)
    return out.getvalue(), ext


def _write(name, data):
    target = Path(default_storage.path(name))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def sync_demo_photos(log=print):
    """Point demo listings at the photos in demo_photos/. Safe to run on every deploy."""
    from products.management.commands.seed_demo_data import PRODUCTS, SELLERS
    from products.models import Product, ProductImage

    found, unknown = find_photos()
    for filename in unknown:
        log(f"  skip  demo_photos/{filename}: name matches no demo listing (see demo_photos/README.md)")
    counts = {"updated": 0, "unchanged": 0, "restored": 0}
    sellers = {row[0]: SELLERS[row[5]][0] for row in PRODUCTS}  # title → demo seller email

    for title, short in PHOTO_NAMES.items():
        photos = found.get(short)
        if not photos:
            continue
        product = Product.objects.filter(title=title, seller__email=sellers.get(title)).first()
        if product is None:
            continue
        prepared = []
        for number, path in photos:
            try:
                data, ext = prepare(path)
            except Exception as exc:  # noqa: BLE001 – a broken file must not stop the deploy
                log(f"  skip  demo_photos/{path.name}: not a readable image ({exc.__class__.__name__})")
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
            prepared.append((f"products/demo/{short}-{number}-{digest}{ext}", data))
        if not prepared:
            continue

        wanted = [name for name, _ in prepared]
        current = list(product.images.values_list("image", flat=True))
        if current == wanted:
            missing = [(name, data) for name, data in prepared if not default_storage.exists(name)]
            for name, data in missing:  # e.g. a new server after a deploy or restart
                _write(name, data)
            counts["restored" if missing else "unchanged"] += 1
            continue

        with transaction.atomic():
            for image in product.images.all():
                image.delete()  # also removes the old file (e.g. the generated card)
            for name, data in prepared:
                _write(name, data)
                ProductImage.objects.create(product=product, image=name)
        log(f"  photo {title}: {len(prepared)} photo(s) from demo_photos/")
        counts["updated"] += 1

    log(
        f"Demo photos: {counts['updated']} listing(s) updated, {counts['restored']} restored, "
        f"{counts['unchanged']} unchanged ({sum(len(v) for v in found.values())} photo file(s) in demo_photos/)."
    )
    return counts
