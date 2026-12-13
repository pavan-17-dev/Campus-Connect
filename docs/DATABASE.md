# Campus Connect – Database Design

The database is **PostgreSQL**, accessed only through the **Django ORM**. All tables are created by Django migrations; there is no hand-written SQL schema.

- [1. Configuration](#1-configuration)
- [2. Tables at a glance](#2-tables-at-a-glance)
- [3. ER diagram](#3-er-diagram)
- [4. Relationships](#4-relationships)
- [5. Data integrity](#5-data-integrity)
- [6. Transactions and concurrency](#6-transactions-and-concurrency)
- [7. Database operations with the ORM](#7-database-operations-with-the-orm)
- [8. Migrations](#8-migrations)
- [9. Sample records](#9-sample-records)
- [10. Sample data, backup and restore](#10-sample-data-backup-and-restore)
- [11. Database tests](#11-database-tests)
- [12. Full schema (every column)](#12-full-schema-every-column)

---

## 1. Configuration

Django reads one environment variable, `DATABASE_URL`, in `backend/config/settings.py`:

```python
DATABASES = {
    "default": dj_database_url.parse(
        DATABASE_URL,                # postgres://USER:PASSWORD@HOST:PORT/DBNAME
        conn_max_age=60,             # reuse connections for 60 s
        conn_health_checks=True,     # drop dead connections automatically
        ssl_require=DB_SSL_REQUIRE,  # True for managed cloud databases
    )
}
```

**Why this is secure:**
- No password is written in the code. It only exists in `.env` locally, or in Render's environment settings in production. `.env` is listed in `.gitignore`.
- With `DEBUG=False` the app refuses to start without `DATABASE_URL`, so production can never quietly fall back to another database.
- `DB_SSL_REQUIRE=True` encrypts the connection when connecting to a cloud database over the internet.
- The app uses its own database user (`campus`) instead of the `postgres` superuser.

### Local setup

1. Install PostgreSQL 14 or newer and open the shell (`psql -U postgres`, or "SQL Shell (psql)" on Windows).
2. Create a user and a database:
   ```sql
   CREATE USER campus WITH PASSWORD 'choose-a-password' CREATEDB;  -- CREATEDB lets tests create a test database
   CREATE DATABASE campus_connect OWNER campus;
   ```
3. Put the connection URL in `backend/.env`:
   ```env
   DATABASE_URL=postgres://campus:choose-a-password@localhost:5432/campus_connect
   ```
4. Create the tables: `python manage.py migrate`

On Render, `render.yaml` creates a managed PostgreSQL database and passes its URL to the web service automatically.

---

## 2. Tables at a glance

| Table | Model | App | Purpose |
|---|---|---|---|
| `accounts_user` | `User` | accounts | Login account: email, password hash, name, role (student/admin), verified flag |
| `accounts_studentprofile` | `StudentProfile` | accounts | Student details: college, student ID, department, year, phone, photo, bio |
| `products_category` | `Category` | products | Electronics, Books, Furniture, Clothing, Stationery, Sports Equipment, College Accessories, Hostel Essentials, Other |
| `products_product` | `Product` | products | A listing: title, description, price per unit, quantity (units still available), condition, availability status, pickup location |
| `products_productimage` | `ProductImage` | products | Photos of a listing (up to 5 per product) |
| `products_wishlistitem` | `WishlistItem` | products | Join table for the many-to-many "wishlist" between users and products |
| `products_productreport` | `ProductReport` | products | A student reports a suspicious listing for admin review |
| `orders_order` | `Order` | orders | A buyer's request to buy a listing and its status history |
| `messaging_conversation` | `Conversation` | messaging | A private chat between two users, optionally about one product |
| `messaging_message` | `Message` | messaging | One chat message: sender, receiver, product, content, timestamp, read status |
| `notifications_notification` | `Notification` | notifications | In-app notifications about orders and new messages |
| `core_contactmessage` | `ContactMessage` | core | Messages sent from the Contact Us page |

These Django and library tables are also present: `auth_group`, `auth_permission`, `django_admin_log`, `django_content_type`, `django_session`, `django_migrations`, and `token_blacklist_*` (used to log users out by blacklisting their JWT refresh tokens).

---

## 3. ER diagram

```mermaid
erDiagram
    USER ||--|| STUDENT_PROFILE : "has"
    USER ||--o{ PRODUCT : "lists (seller)"
    CATEGORY ||--o{ PRODUCT : "contains"
    PRODUCT ||--o{ PRODUCT_IMAGE : "has photos"
    USER ||--o{ WISHLIST_ITEM : "saves"
    PRODUCT ||--o{ WISHLIST_ITEM : "is saved in"
    USER ||--o{ ORDER : "places (buyer)"
    USER ||--o{ ORDER : "receives (seller)"
    PRODUCT |o--o{ ORDER : "is ordered in"
    USER ||--o{ CONVERSATION : "takes part in"
    PRODUCT |o--o{ CONVERSATION : "is discussed in"
    CONVERSATION ||--o{ MESSAGE : "contains"
    USER ||--o{ MESSAGE : "sends / receives"
    USER ||--o{ NOTIFICATION : "receives"
    ORDER |o--o{ NOTIFICATION : "triggers"
    CONVERSATION |o--o{ NOTIFICATION : "triggers"
    USER ||--o{ PRODUCT_REPORT : "files"
    PRODUCT ||--o{ PRODUCT_REPORT : "is reported in"
    USER |o--o{ CONTACT_MESSAGE : "sends"

    USER {
        bigint id PK
        varchar email UK
        varchar username UK
        varchar password "PBKDF2 hash"
        varchar full_name
        varchar role "student | admin"
        boolean is_email_verified
        boolean is_active
        timestamptz date_joined
    }
    STUDENT_PROFILE {
        bigint id PK
        bigint user_id FK,UK
        varchar college
        varchar student_id "unique when not blank"
        varchar department
        smallint year_of_study
        varchar phone
        varchar profile_picture
        varchar bio
        timestamptz created_at
        timestamptz updated_at
    }
    CATEGORY {
        bigint id PK
        varchar name UK
        varchar slug UK
        varchar description
        varchar icon
        varchar image
        timestamptz created_at
    }
    PRODUCT {
        bigint id PK
        varchar title
        text description
        numeric price "1 to 5,00,000"
        numeric original_price
        bigint category_id FK
        bigint seller_id FK
        varchar condition "new | like_new | good | used"
        varchar status "available | reserved | sold"
        smallint quantity "units still available, 0-100"
        varchar location
        varchar campus
        boolean is_featured
        timestamptz created_at
        timestamptz updated_at
    }
    PRODUCT_IMAGE {
        bigint id PK
        bigint product_id FK
        varchar image
        timestamptz uploaded_at
    }
    WISHLIST_ITEM {
        bigint id PK
        bigint user_id FK
        bigint product_id FK
        timestamptz created_at
    }
    ORDER {
        bigint id PK
        bigint buyer_id FK
        bigint seller_id FK
        bigint product_id FK "nullable: history kept"
        varchar product_title "snapshot"
        numeric unit_price
        smallint quantity
        numeric total_price
        varchar status "pending | accepted | rejected | completed | cancelled"
        varchar note
        varchar meeting_point
        timestamptz created_at
        timestamptz updated_at
    }
    CONVERSATION {
        bigint id PK
        bigint participant_one_id FK "lower user id"
        bigint participant_two_id FK "higher user id"
        bigint product_id FK "nullable"
        timestamptz created_at
        timestamptz last_message_at
    }
    MESSAGE {
        bigint id PK
        bigint conversation_id FK
        bigint sender_id FK
        bigint receiver_id FK
        bigint product_id FK "nullable"
        text content "max 2000 chars"
        timestamptz created_at "timestamp"
        boolean is_read
        timestamptz read_at
    }
    NOTIFICATION {
        bigint id PK
        bigint recipient_id FK
        bigint actor_id FK "nullable"
        varchar type
        varchar title
        varchar message
        varchar link
        bigint order_id FK "nullable"
        bigint conversation_id FK "nullable"
        boolean is_read
        timestamptz created_at
        timestamptz updated_at
    }
    PRODUCT_REPORT {
        bigint id PK
        bigint product_id FK
        bigint reporter_id FK
        varchar reason
        varchar details
        boolean is_resolved
        timestamptz created_at
    }
    CONTACT_MESSAGE {
        bigint id PK
        varchar name
        varchar email
        varchar subject
        text message
        bigint user_id FK "nullable"
        boolean is_resolved
        timestamptz created_at
    }
```

`||--||` one-to-one · `||--o{` one-to-many · `|o--o{` optional (nullable foreign key) one-to-many.

---

## 4. Relationships

| Relationship | Django field | Type | On delete | Explanation |
|---|---|---|---|---|
| One user has one student profile | `StudentProfile.user` | `OneToOneField` | CASCADE | Created automatically for every user by a `post_save` signal. Deleting the user deletes the profile. |
| One user lists many products | `Product.seller` | `ForeignKey` | CASCADE | `user.products.all()` |
| One category contains many products | `Product.category` | `ForeignKey` | **PROTECT** | A category that still has products cannot be deleted. |
| One product has many images | `ProductImage.product` | `ForeignKey` | CASCADE | Deleting a listing deletes its photos (files too). |
| Users ↔ products (wishlist) | `Product.wishlisted_by` through `WishlistItem` | `ManyToManyField` | CASCADE | `user.wishlist.all()` gives saved products; `product.wishlisted_by.all()` gives users. |
| One user places many orders | `Order.buyer` | `ForeignKey` | CASCADE | `user.orders_placed` |
| One seller receives many orders | `Order.seller` | `ForeignKey` | CASCADE | `user.orders_received` |
| One product has many orders over time | `Order.product` | `ForeignKey` (nullable) | **SET_NULL** | If a listing is deleted, past orders stay, with `product_title` and `unit_price` saved as a snapshot. |
| A conversation is between two users | `Conversation.participant_one/two` | `ForeignKey` ×2 | CASCADE | Stored in id order so each pair + product maps to exactly one conversation. |
| A conversation may be about a product | `Conversation.product` | `ForeignKey` (nullable) | SET_NULL | |
| One conversation has many messages | `Message.conversation` | `ForeignKey` | CASCADE | |
| One user sends/receives many messages | `Message.sender`, `Message.receiver` | `ForeignKey` | CASCADE | `user.messages_sent`, `user.messages_received` |
| One user receives many notifications | `Notification.recipient` | `ForeignKey` | CASCADE | `user.notifications` |
| A notification may point to an order or conversation | `Notification.order`, `.conversation` | `ForeignKey` (nullable) | CASCADE | |
| Users report products | `ProductReport.reporter`, `.product` | `ForeignKey` | CASCADE | |

---

## 5. Data integrity

**Primary keys:** every table has an auto-incrementing `bigint id`.

**Required fields and defaults:** for example `Product.status` defaults to `available`, `Product.quantity` and `Order.quantity` to `1`, `User.role` to `student`, and `is_read` to `False`. Timestamps are set automatically (`auto_now_add` on create, `auto_now` on every save).

**Constraints enforced by PostgreSQL itself.** These hold even if someone bypasses the API:

| Constraint | Table | Rule |
|---|---|---|
| `email` UNIQUE | accounts_user | One account per email (also checked case-insensitively by the API) |
| `username` UNIQUE | accounts_user | |
| `user_id` UNIQUE | accounts_studentprofile | Exactly one profile per user |
| `unique_student_id` | accounts_studentprofile | No two students share a student ID (blank allowed; stored upper-case) |
| `name`, `slug` UNIQUE | products_category | |
| `product_price_positive` | products_product | `price > 0` |
| `product_quantity_not_negative` | products_product | `quantity >= 0`: stock can never go below zero, even if two accepts race |
| `unique_wishlist_item` | products_wishlistitem | A product can be saved only once per user |
| `one_report_per_user_per_product` | products_productreport | A student can report a listing only once |
| `unique_active_order_per_buyer_and_product` | orders_order | A buyer can't have two *pending/accepted* orders for the same product |
| `order_buyer_is_not_seller` | orders_order | `buyer_id <> seller_id`: nobody buys their own item |
| `order_quantity_positive`, `order_total_not_negative` | orders_order | `quantity >= 1`, `total_price >= 0` |
| `conversation_participants_ordered` | messaging_conversation | `participant_one_id < participant_two_id` |
| `unique_product_conversation` / `unique_direct_conversation` | messaging_conversation | One conversation per pair of users (per product) |
| `message_not_to_self` | messaging_message | `sender_id <> receiver_id` |

**Validation in Django** (model validators plus serializers) runs before data reaches the database:
- Price: ₹1 to ₹5,00,000. The original price can't be lower than the selling price.
- Quantity: 1 to 100 units when listing; an order can't ask for more units than are available.
- Phone: a 10-digit Indian mobile number. Student ID: 4–20 letters, digits or hyphens.
- Images: real JPEG/PNG/WEBP files only, checked with Pillow; 5 MB maximum each; 5 per listing.
- Lengths: title 5–120 characters, description 20–2000, message up to 2000.
- College email: academic domain endings (configurable).

**Indexes** speed up the common queries: product `status + created_at`, `category + status`, `price` and `seller`; order `buyer`, `seller` and `product + status`; message `conversation + created_at` and `receiver + is_read`; notification `recipient + is_read + updated_at`; profile `college`.

---

## 6. Transactions and concurrency

Order changes live in `backend/orders/services.py`. Each function runs inside `transaction.atomic()`: either **every** change in the function is saved, or **none** is.

| Operation | What changes together |
|---|---|
| `place_order` | create the order + notify the seller |
| `accept_order` | order → accepted, product stock − order quantity (at 0 the product → **reserved**), pending orders that no longer fit → rejected, notifications to everyone affected |
| `cancel_order` | order → cancelled; if it was accepted its units go back into stock and a reserved product → **available** again; notify the seller |
| `complete_order` | order → completed; product → **sold** once no units are left and no other accepted order is waiting; notify the buyer |
| `reject_order` | order → rejected, notify the buyer |

**Concurrent requests.** Each operation locks the rows it changes with `SELECT … FOR UPDATE`, always in the same order: **product first, then order**. If two requests arrive at the same moment (two buyers, or a seller double-clicking "Accept"), the second one waits for the first to finish and then sees the updated state. Using one fixed lock order prevents deadlocks; an earlier version without it really did deadlock, and a test caught it. The constraints in section 5 are a final safety net: the database refuses a negative stock (`quantity >= 0`) or a second active order from the same buyer even if the code had a bug.

**Stock (quantity).** A listing can have several identical units (e.g. 4 sealed notebook packs). The stock is only changed while the product row is locked, so two sellers' clicks can never take more units than exist: with 3 units and two accepts for 2 units each, one succeeds and the other gets a clear `409 "Only 1 unit is available"`. Editing a listing also locks the row and keeps the current stock, so an edit made from an old page can't undo an accepted order.

Example (simplified):

```python
def accept_order(*, order_id, user):
    with transaction.atomic():
        order, product = _lock_order_and_product(order_id)   # product row locked first
        _require(order, user, "seller")
        _require_status(order, Order.Status.PENDING)
        if product.status != Product.Status.AVAILABLE or product.quantity == 0:
            raise OrderConflict("This product is no longer available.")   # HTTP 409
        if order.quantity > product.quantity:
            raise OrderConflict("Only 1 unit is available. ...")            # HTTP 409
        order.status = Order.Status.ACCEPTED
        order.save()
        product.quantity -= order.quantity
        if product.quantity == 0:
            product.status = Product.Status.RESERVED
        product.save()
        ...  # reject requests that no longer fit, send notifications
        return order
```

Messages (`messaging/services.py`) and notifications are also written inside transactions. If sending fails halfway, no stray notification is left behind.

---

## 7. Database operations with the ORM

Everything below is Django ORM; there is no raw SQL in the project.

```python
from products.models import Product, Category, WishlistItem

# Create
product = Product.objects.create(
    title="Casio fx-991ES Plus", description="Exam approved, with cover.",
    price=750, category=Category.objects.get(slug="electronics"),
    seller=user, location="CSE Block",
)

# Read
product = Product.objects.get(pk=2)
mine = user.products.all()                                  # reverse foreign key
saved = user.wishlist.all()                                 # many-to-many

# Update
Product.objects.filter(pk=2).update(price=700)

# Delete
product.delete()

# Search (title or description)
from django.db.models import Q
Product.objects.filter(Q(title__icontains="casio") | Q(description__icontains="casio"))

# Related items when nothing matches: PostgreSQL pg_trgm word similarity (products/search.py)
from django.contrib.postgres.search import TrigramWordSimilarity
Product.objects.annotate(score=TrigramWordSimilarity("earphone", "title")).filter(score__gte=0.3).order_by("-score")

# Filter
Product.objects.filter(category__slug="electronics", price__gte=500, price__lte=2000,
                       condition="like_new", status="available")

# Sort
Product.objects.order_by("price")          # cheapest first
Product.objects.order_by("-created_at")    # newest first
```

The API exposes the same operations as query parameters, for example `GET /api/products/?search=casio&category=electronics&min_price=500&max_price=2000&condition=like_new&available=true&ordering=price`. See `backend/products/filters.py`.

---

## 8. Migrations

Migrations are Python files in each app's `migrations/` folder. They describe every change to the tables, and they are committed to Git so every computer and the server build the same schema.

| Command | What it does |
|---|---|
| `python manage.py makemigrations` | Compares `models.py` with the existing migrations and writes new migration files for any changes. Run it after you edit a model. |
| `python manage.py migrate` | Applies all migrations that haven't run yet: creates or alters tables and runs data migrations. |
| `python manage.py showmigrations` | Lists every migration; `[X]` = applied, `[ ]` = not applied yet. |
| `python manage.py sqlmigrate products 0001` | Shows the SQL a migration would run (useful for the report). |
| `python manage.py migrate accounts 0003` | Rolls the `accounts` app back to migration 0003. |
| `python manage.py makemigrations --check --dry-run` | Fails if models changed without a migration (good before committing). |

Project migrations:

| App | Migration | Purpose |
|---|---|---|
| accounts | 0001_initial | User table |
| accounts | 0002_student_profile | Creates `StudentProfile` |
| accounts | 0003_copy_user_details_to_profile | **Data migration:** copies college/student ID/phone/photo/bio from users into profiles |
| accounts | 0004_move_student_fields_to_profile | Removes those columns from `User` (reversible) |
| products | 0001_initial | Category, Product, ProductImage, ProductReport |
| products | 0002_default_categories | **Data migration:** inserts the 9 default categories |
| products | 0003_wishlist | `WishlistItem` many-to-many table |
| products | 0004_quantity | `Product.quantity` + its check constraint. **Data migration:** listings with an accepted or completed-and-sold order start with 0 units |
| products | 0005_enable_trigram_search | Enables PostgreSQL's `pg_trgm` extension for "related items" in search (skipped with a note if not allowed) |
| orders | 0001_initial | Order with partial unique constraints |
| orders | 0002_quantity | Orders can be for several units (1–100); the one-accepted-order rule is replaced by stock checks |
| messaging | 0001_initial | Conversation, Message |
| notifications | 0001_initial | Notification |
| core | 0001_initial | ContactMessage |

All migrations apply cleanly to an empty database. The accounts data migration was also tested in both directions on a populated database with no data lost.

---

## 9. Sample records

Real rows from the demo data (`python manage.py seed_demo_data`):

**accounts_user**

| id | email | username | full_name | role | is_email_verified | is_active |
|---|---|---|---|---|---|---|
| 2 | priya.nair@bmsce.ac.in | priyanair | Priya Nair | student | true | true |
| 7 | demo.student@bmsce.ac.in | demostudent | Demo Student | student | true | true |
| 8 | admin@campusconnect.ac.in | admin | Campus Admin | admin | true | true |

**accounts_studentprofile**

| id | user_id | college | student_id | department | year_of_study |
|---|---|---|---|---|---|
| 2 | 2 | BMS College of Engineering | 1BM23EC014 | | |
| 7 | 7 | BMS College of Engineering | 1BM25CS999 | Computer Science | 1 |

**products_product**

| id | title | price | original_price | category | condition | status | quantity | location | seller_id |
|---|---|---|---|---|---|---|---|---|---|
| 2 | Casio fx-991ES Plus Scientific Calculator | 750.00 | 1295.00 | electronics | like_new | available | 1 | CSE Block, 2nd Floor | 2 |
| 7 | Sony WH-CH720N Noise Cancelling Headphones | 5200.00 | 9990.00 | electronics | like_new | available | 1 | Girls Hostel Reception | 2 |
| 14 | Classmate Notebooks – Pack of 6 (Unused) | 220.00 | 360.00 | stationery | new | available | 4 | Stationery Shop Corner | 4 |

**products_productimage**

| id | product_id | image |
|---|---|---|
| 3 | 2 | products/2/electronics-0.jpg |
| 4 | 2 | products/2/electronics-1.jpg |

**orders_order**

| id | buyer_id | seller_id | product_id | product_title | quantity | total_price | status | meeting_point |
|---|---|---|---|---|---|---|---|---|
| 1 | 7 | 2 | 2 | Casio fx-991ES Plus Scientific Calculator | 1 | 750.00 | pending | CSE Block, 2nd Floor |

**messaging_message**

| id | conversation_id | sender_id | receiver_id | product_id | content | is_read |
|---|---|---|---|---|---|---|
| 1 | 1 | 7 | 3 | 3 | Hi! Is the Dell Inspiron still available? | false |

**notifications_notification**

| id | recipient_id | type | title | message | link | is_read |
|---|---|---|---|---|---|---|
| 1 | 2 | order_new | New order request | Demo Student wants to buy “Casio fx-991ES Plus Scientific Calculator”. | /dashboard?tab=orders | false |

---

## 10. Sample data, backup and restore

### Sample data
```bash
python manage.py seed_demo_data --with-admin
```
This creates 7 demo students plus an admin, all with the password `CampusDemo@2026`, along with 18 listings with photos, an order, a conversation and the notifications those generate. Running it again is safe, because existing rows are reused rather than duplicated.

### Backup and restore with PostgreSQL tools (recommended)
```bash
# Backup (custom format, compressed)
pg_dump --format=custom --no-owner --file=campus_connect_2026-11-29.dump "$DATABASE_URL"

# Restore into an empty database
pg_restore --no-owner --clean --if-exists --dbname="$DATABASE_URL" campus_connect_2026-11-29.dump
```
On Render, paid databases have automatic daily backups. You can also run `pg_dump` from your computer using the database's **External Database URL**.

Uploaded images are files, not database rows. Back up the `media/` folder (locally) or the Render disk too:
```bash
tar -czf media-backup.tar.gz -C backend media
```

### Backup and restore with Django (portable JSON)
```bash
python manage.py dumpdata --natural-foreign --natural-primary \
  --exclude contenttypes --exclude auth.permission --exclude token_blacklist \
  --exclude admin.logentry --exclude sessions --indent 2 > backup.json

python manage.py migrate          # on the new database
python manage.py loaddata backup.json
```

---

## 11. Database tests

`backend/core/tests/test_database.py` tests the database directly:

| Test | What it proves |
|---|---|
| `test_postgresql_connection` | Tests really run on PostgreSQL (`SELECT version()`) |
| `test_default_categories_seeded_by_migration` | The data migration created the categories |
| `test_create_read_update_delete_product` | CRUD works and defaults/timestamps are set |
| `test_search_filter_sort_with_orm` | Search, filter and sort return the right rows |
| `test_one_user_one_profile` | One-to-one profile; a second profile is rejected |
| `test_one_to_many_relationships` | user→products, category→products, product→images, buyer/seller→orders |
| `test_many_to_many_wishlist` | Wishlist M2M works and duplicates are rejected |
| `test_messages_between_users` | Sender and receiver relations |
| `test_delete_rules` | PROTECT (category), CASCADE (images, wishlist, profile), SET_NULL (order history) |
| `test_unique_constraints` | Duplicate email and student ID are rejected; blank student IDs allowed |
| `test_order_constraints` | No duplicate active order, no self-purchase, no zero-unit order, no negative stock |
| `test_check_constraints` | Price > 0, no message to self, ordered participants |
| `test_model_validation_rejects_invalid_data` | Long title, huge price, empty location, bad phone/student ID, bad email |
| `test_failed_accept_rolls_back_everything` | A crash mid-transaction changes nothing (order, product, notifications) |
| `test_order_lifecycle_keeps_product_status_consistent` | available → reserved → available → reserved → sold |

`orders/tests/test_orders.py::ConcurrentOrderTests` also runs two real threads against PostgreSQL. It proves that only one order can be accepted for a single item, that two accepts can never take more units than exist, and that two accepts that fit in the stock both succeed. `MultiUnitOrderTests` covers the stock rules one by one.

Run them:
```bash
cd backend
python manage.py test core.tests.test_database orders.tests.test_orders -v 2
```

---

## 12. Full schema (every column)

Generated from the Django models (`db_type` as created in PostgreSQL). Built-in `groups` and `user_permissions` (many-to-many tables) and `is_superuser`/`last_login` on users are omitted.

#### `accounts_user` (User)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `password` | varchar(128) | no |  |  |
| `username` | varchar(150) | no | UNIQUE | Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only. |
| `is_staff` | boolean | no |  | default `False`; Designates whether the user can log into this admin site. |
| `is_active` | boolean | no |  | default `True`; Designates whether this user should be treated as active. Unselect this instead of deleting accounts. |
| `date_joined` | timestamp with time zone | no |  |  |
| `full_name` | varchar(150) | no |  |  |
| `email` | varchar(254) | no | UNIQUE |  |
| `role` | varchar(10) | no | INDEX | one of: `student`, `admin`; default `student` |
| `is_email_verified` | boolean | no |  | default `False` |

#### `accounts_studentprofile` (StudentProfile)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `user_id` | bigint | no | FK → `accounts_user`, unique |  |
| `college` | varchar(200) | no | INDEX |  |
| `student_id` | varchar(20) | no |  |  |
| `department` | varchar(100) | no |  | e.g. Computer Science |
| `year_of_study` | smallint | yes |  | one of: `1`, `2`, `3`, `4`, `5`, `6` |
| `phone` | varchar(10) | no |  |  |
| `profile_picture` | varchar(100) | yes |  |  |
| `bio` | varchar(300) | no |  |  |
| `created_at` | timestamp with time zone | no |  | set on create |
| `updated_at` | timestamp with time zone | no |  | updated on save |

#### `products_category` (Category)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `name` | varchar(80) | no | UNIQUE |  |
| `slug` | varchar(80) | no | UNIQUE | Used in URLs, e.g. ?category=books |
| `description` | varchar(255) | no |  |  |
| `icon` | varchar(40) | no |  | Bootstrap icon class used by the frontend, e.g. bi-book |
| `image` | varchar(100) | yes |  |  |
| `created_at` | timestamp with time zone | no |  | set on create |

#### `products_product` (Product)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `title` | varchar(120) | no |  |  |
| `description` | text | no |  |  |
| `price` | numeric(9, 2) | no |  | Price in Indian Rupees (₹). |
| `original_price` | numeric(9, 2) | yes |  | Optional original / MRP price, used to show the discount. |
| `category_id` | bigint | no | FK → `products_category` (PROTECT) |  |
| `seller_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `condition` | varchar(10) | no |  | one of: `new`, `like_new`, `good`, `used`; default `good` |
| `status` | varchar(10) | no | INDEX | one of: `available`, `reserved`, `sold`; default `available` |
| `quantity` | smallint | no | CHECK `>= 0` | default `1`; units still available (0 = all reserved or sold) |
| `location` | varchar(150) | no |  | Pickup spot on campus, e.g. Main Library entrance |
| `campus` | varchar(200) | no |  | College / campus name (defaults to the seller's college) |
| `is_featured` | boolean | no |  | default `False`; Shown in 'Featured Products' on the home page |
| `created_at` | timestamp with time zone | no | INDEX | set on create |
| `updated_at` | timestamp with time zone | no |  | updated on save |

#### `products_productimage` (ProductImage)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `product_id` | bigint | no | FK → `products_product` (CASCADE) |  |
| `image` | varchar(100) | no |  |  |
| `uploaded_at` | timestamp with time zone | no |  | set on create |

#### `products_wishlistitem` (WishlistItem)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `user_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `product_id` | bigint | no | FK → `products_product` (CASCADE) |  |
| `created_at` | timestamp with time zone | no |  | set on create |

#### `products_productreport` (ProductReport)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `product_id` | bigint | no | FK → `products_product` (CASCADE) |  |
| `reporter_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `reason` | varchar(20) | no |  | one of: `sold`, `misleading`, `price`, `prohibited`, `spam`, `other` |
| `details` | varchar(500) | no |  |  |
| `is_resolved` | boolean | no | INDEX | default `False` |
| `created_at` | timestamp with time zone | no |  | set on create |

#### `orders_order` (Order)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `buyer_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `seller_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `product_id` | bigint | yes | FK → `products_product` (SET_NULL) |  |
| `product_title` | varchar(120) | no |  |  |
| `unit_price` | numeric(9, 2) | no |  |  |
| `quantity` | smallint | no | CHECK `>= 1` | default `1`; units requested (at most 100) |
| `total_price` | numeric(10, 2) | no |  | `unit_price × quantity` |
| `status` | varchar(10) | no | INDEX | one of: `pending`, `accepted`, `rejected`, `completed`, `cancelled`; default `pending` |
| `note` | varchar(500) | no |  | Optional message from the buyer |
| `meeting_point` | varchar(150) | no |  | Agreed campus pickup spot |
| `created_at` | timestamp with time zone | no |  | set on create |
| `updated_at` | timestamp with time zone | no |  | updated on save |

#### `messaging_conversation` (Conversation)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `participant_one_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `participant_two_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `product_id` | bigint | yes | FK → `products_product` (SET_NULL) |  |
| `created_at` | timestamp with time zone | no |  | set on create |
| `last_message_at` | timestamp with time zone | yes | INDEX |  |

#### `messaging_message` (Message)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `conversation_id` | bigint | no | FK → `messaging_conversation` (CASCADE) |  |
| `sender_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `receiver_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `product_id` | bigint | yes | FK → `products_product` (SET_NULL) |  |
| `content` | text | no |  |  |
| `created_at` | timestamp with time zone | no | INDEX | set on create |
| `is_read` | boolean | no |  | default `False` |
| `read_at` | timestamp with time zone | yes |  |  |

#### `notifications_notification` (Notification)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `recipient_id` | bigint | no | FK → `accounts_user` (CASCADE) |  |
| `actor_id` | bigint | yes | FK → `accounts_user` (SET_NULL) | The user whose action caused this notification |
| `type` | varchar(20) | no |  | one of: `order_new`, `order_accepted`, `order_rejected`, `order_cancelled`, `order_completed`, `message_new` |
| `title` | varchar(120) | no |  |  |
| `message` | varchar(255) | no |  |  |
| `link` | varchar(200) | no |  | Frontend path to open, e.g. /dashboard?tab=orders |
| `order_id` | bigint | yes | FK → `orders_order` (CASCADE) |  |
| `conversation_id` | bigint | yes | FK → `messaging_conversation` (CASCADE) |  |
| `is_read` | boolean | no |  | default `False` |
| `read_at` | timestamp with time zone | yes |  |  |
| `created_at` | timestamp with time zone | no |  | set on create |
| `updated_at` | timestamp with time zone | no |  | updated on save |

#### `core_contactmessage` (ContactMessage)

| Column | Type | Null | Key / constraint | Notes |
|---|---|---|---|---|
| `id` | bigint | no | PK |  |
| `name` | varchar(100) | no |  |  |
| `email` | varchar(254) | no |  |  |
| `subject` | varchar(150) | no |  |  |
| `message` | text | no |  |  |
| `user_id` | bigint | yes | FK → `accounts_user` (SET_NULL) |  |
| `is_resolved` | boolean | no | INDEX | default `False` |
| `created_at` | timestamp with time zone | no |  | set on create |
