"""
python manage.py demo_photos

Gives the demo listings the real photos stored in backend/demo_photos/ (see the README
there). The build runs this automatically; run it by hand after adding photos locally,
or once from the Render Shell on a paid plan with a disk.
"""
from django.core.management.base import BaseCommand

from products.demo_photos import sync_demo_photos


class Command(BaseCommand):
    help = "Use the photos in backend/demo_photos/ for the demo listings."

    def handle(self, *args, **options):
        sync_demo_photos(log=self.stdout.write)
