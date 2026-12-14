#!/usr/bin/env bash
# Render build command (free and paid plans): install, collect static files,
# update the database, create the admin login and, on the free plan, restore
# the demo photos. Every step is safe to run on every deploy.
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Creates the admin account from ADMIN_EMAIL / ADMIN_PASSWORD if it's missing.
python manage.py ensure_admin

# Photos are only written here when there is no persistent disk (MEDIA_ROOT
# unset = free plan). A disk is not attached during the build, so on a paid
# plan with a disk, run seed_demo_data from the Render Shell instead.
if [ -z "${MEDIA_ROOT:-}" ]; then
  if [ "${SEED_DEMO_DATA:-False}" = "True" ]; then
    python manage.py seed_demo_data      # skips anything that already exists
  fi
  python manage.py repair_media          # the free plan deletes files on every deploy;
                                         # also copies the photos in demo_photos/
fi
