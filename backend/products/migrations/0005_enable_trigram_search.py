"""
Enable PostgreSQL's pg_trgm extension, used to find "related items" when a
search has no exact matches (see products/search.py).

pg_trgm ships with PostgreSQL and the database owner may enable it (it is a
"trusted" extension since PostgreSQL 13). If the database user is not allowed
to, the migration still succeeds: search then uses a slower Python fallback.
To enable it later, run as an admin user:  CREATE EXTENSION pg_trgm;
"""
from django.db import DatabaseError, migrations, transaction


def enable_pg_trgm(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return
    try:
        with transaction.atomic(using=connection.alias):
            schema_editor.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    except DatabaseError as exc:
        print(
            f"\n  Note: could not enable the pg_trgm extension ({str(exc).strip()}).\n"
            "  Search still works; related items use a slower fallback.\n"
            "  To enable it, connect as a PostgreSQL admin and run: CREATE EXTENSION pg_trgm;"
        )


class Migration(migrations.Migration):
    dependencies = [("products", "0004_quantity")]

    operations = [migrations.RunPython(enable_pg_trgm, migrations.RunPython.noop, elidable=False)]
