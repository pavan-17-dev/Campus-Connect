# Campus Connect – Backend (Django REST API)

REST API for **Campus Connect: Marketplace for Students**: a campus-only marketplace where college students buy, sell and exchange books, electronics, stationery, clothing, hostel essentials and more.

It powers the React frontend in [`../frontend`](../frontend).

---

## Features

| Area | What it does |
|---|---|
| **Accounts** | Custom `User` (email login, student / administrator roles) + one-to-one `StudentProfile`; registration with configurable college-email check; email verification (HTML email with a link, required by default before selling, buying or messaging; `check_email` and `verify_student` commands); JWT login / logout (token blacklist) / refresh; profile with photo; change password; password reset by email |
| **Products** | Categories (managed in Django admin), listings with multiple images, conditions (New, Like New, Good, Used), statuses (Available, Reserved, Sold), **quantity** (one or many identical units), spelling-tolerant search with "did you mean" corrections, related items and type-ahead suggestions (PostgreSQL `pg_trgm`), filters, sorting, pagination, "my products", featured, related, per-seller and per-category lists, recommendations, report a listing |
| **Orders** | Request-to-buy flow for campus pickup (no payment gateway): pending → accepted → completed, or rejected / cancelled. Buyers choose how many units; accepting takes them out of stock. Transactions + row locks prevent overselling |
| **Wishlist** | Many-to-many `User` ↔ `Product` through `WishlistItem`, synced across devices |
| **Notifications** | Stored notifications for new/accepted/rejected/cancelled/completed orders and new messages, with unread counts |
| **Messaging** | Private buyer–seller conversations (optionally about a product), unread counts, mark as read, polling with `?after=` (ready for WebSockets) |
| **AI (Google Gemini)** | Product description generator for the Sell form (the student reviews before publishing) and the floating AI shopping assistant. Key stays on the server, with timeouts, rate limits and friendly errors |
| **Admin** | Django admin for every model (search, filters, inline images/messages) plus admin-only API endpoints for the React admin dashboard |
| **Docs** | OpenAPI schema with Swagger UI at `/api/docs/` and ReDoc at `/api/redoc/` |

## Technology stack

| Component | Technology |
|---|---|
| Language | Python 3.12+ |
| Framework | Django 5.2 (LTS) |
| API | Django REST Framework 3.16 |
| Database | PostgreSQL (via `psycopg` 3) |
| Authentication | Django authentication + JWT (`djangorestframework-simplejwt`) |
| AI | Google Gemini API (`google-genai`, official SDK) |
| Images | Pillow + Django media files |
| API docs | drf-spectacular (Swagger / OpenAPI 3) |
| Deployment | Render (Gunicorn + WhiteNoise), frontend on Vercel |

## Folder structure

```
backend/
├── manage.py
├── requirements.txt
├── .env.example
├── build.sh                    # Render build script
├── config/                     # project settings & routing
│   ├── settings.py             # environment-based settings
│   ├── urls.py                 # /admin/ and /api/… routes, docs, media
│   ├── wsgi.py
│   └── asgi.py
├── core/                       # shared: pagination, error format, image validation,
│   ├── views.py                #   health check, admin stats
│   └── testing.py              # test helpers
├── accounts/                   # User + StudentProfile, auth, verification & profile APIs, admin user management
├── products/                   # Category, Product, ProductImage, ProductReport
│   ├── filters.py              # ?category= ?min_price= ?condition= …
│   ├── permissions.py          # only the seller edits; seller or admin deletes
│   ├── migrations/0002_default_categories.py
│   ├── demo_photos.py          # copies demo_photos/ onto the demo listings
│   └── management/commands/    # seed_demo_data, demo_photos
├── demo_photos/                # real photos for the demo listings (kept in Git, see its README)
├── orders/                     # Order model + services.py (transactional state changes)
├── messaging/                  # Conversation, Message + services.py
├── notifications/              # Notification model, services.py (created on order/message events), API
└── ai_features/                # gemini.py (SDK wrapper), prompts, throttles, endpoints
```

Each app has its own `models.py`, `serializers.py`, `views.py`, `urls.py`, `admin.py` and `tests/`.

---

## Local setup

### 1. Prerequisites
- Python 3.12 or newer
- PostgreSQL 14 or newer

### 2. Create the database
```bash
psql -U postgres
```
```sql
CREATE USER campus WITH PASSWORD 'change-me' CREATEDB;
CREATE DATABASE campus_connect OWNER campus;
\q
```
`CREATEDB` lets the test runner create its temporary test database.

### 3. Virtual environment and dependencies
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Environment variables
```bash
cp .env.example .env
```
Edit `.env` and set at least:
```env
DEBUG=True
SECRET_KEY=any-long-random-string
DATABASE_URL=postgres://campus:change-me@localhost:5432/campus_connect
CORS_ALLOWED_ORIGINS=http://localhost:5173
GEMINI_API_KEY=your-key-from-https://aistudio.google.com/apikey   # optional
```
Generate a secret key with:
```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

### 5. Migrate, seed and create an admin
```bash
python manage.py migrate                 # also creates the default categories
python manage.py seed_demo_data          # optional: demo students, 18 listings, an order, a chat
python manage.py demo_photos             # optional: use your photos in demo_photos/ for the demo listings
python manage.py createsuperuser         # your own admin account
```
The demo accounts all use the password `CampusDemo@2026` (change it with `--password`), e.g. `demo.student@bmsce.ac.in`. Add `--with-admin` to also create `admin@campusconnect.ac.in`.

The demo listings get simple generated pictures. To show real photos instead, put them in [`demo_photos/`](demo_photos/README.md), named after the listing (e.g. `casio-calculator.jpg`), and run `python manage.py demo_photos`. `seed_demo_data`, `repair_media` and every Render build apply them too, and because they are part of the code they survive restarts on Render's free plan.

### 6. Run
```bash
python manage.py runserver
```
- API: http://localhost:8000/api/
- Swagger docs: http://localhost:8000/api/docs/
- Django admin: http://localhost:8000/admin/

### 7. Run with the React frontend
From the project folder, `npm run dev` starts Django and the React dev server together (open http://localhost:5173). `npm start` builds React and serves the whole site from Django (open http://localhost:8000). No frontend `.env` is needed locally; see the root [README](../README.md#run-everything-with-one-command).

### 8. Email verification
New students must open the link in their verification email before they can sell, buy or message (browsing always works). Demo accounts are already verified.

- **Without email settings** (the default), the email is printed in the server terminal. Look for the line `Verification link for user …: http://localhost:…/verify-email?uid=…&token=…` and open that link.
- **To send real emails with Gmail:** turn on 2-Step Verification for the Google account, create an *App password* at https://myaccount.google.com/apppasswords, and fill in `backend/.env`:
  ```env
  EMAIL_HOST=smtp.gmail.com
  EMAIL_PORT=587
  EMAIL_HOST_USER=yourname@gmail.com
  EMAIL_HOST_PASSWORD=abcdefghijklmnop
  ```
  Restart the server, then send yourself a test email. It prints the settings in use and explains any error:
  ```bash
  python manage.py check_email you@example.com
  ```
- **Verify a student by hand** (for example in a demo without email):
  ```bash
  python manage.py verify_student student@college.ac.in          # marks the email verified
  python manage.py verify_student student@college.ac.in --link   # prints their verification link instead
  ```
  In the Django admin, select users and choose **Mark email as verified** or **Resend the verification email**.
- To switch the requirement off, set `REQUIRE_EMAIL_VERIFICATION=False`.

When Django serves the built frontend (`frontend/dist`), every address that isn't `/api/`, `/admin/`, `/media/` or `/static/` returns React's `index.html`, so links like `/product/3` work on refresh. The folder location can be changed with `FRONTEND_DIST`.

---

## Configuration reference

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | – (required in production) | Django secret key |
| `DEBUG` | `False` | Never `True` in production |
| `DATABASE_URL` | – (required in production) | PostgreSQL connection URL |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Render adds its hostname automatically |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` | React dev server + your Vercel URL |
| `CORS_ALLOWED_ORIGIN_REGEXES` | – | e.g. Vercel preview URLs |
| `GEMINI_API_KEY` | – | Without it AI endpoints answer `503` with a friendly message |
| `GEMINI_MODEL` | `gemini-3.8-flash` | Any Gemini text model your key can use (`python manage.py check_gemini --list-models`). Google retires old models; `gemini-2.5-flash` is closed to new users |
| `GEMINI_FALLBACK_MODELS` | `gemini-3.5-flash,gemini-3.1-flash-lite` | Backup models tried automatically when the main one is overloaded (503), over quota (429) or unavailable (404). Leave empty (`GEMINI_FALLBACK_MODELS=`) to only use `GEMINI_MODEL` |
| `GEMINI_RETRIES` | `2` | When a model is busy (503) or has a server error, wait 2 s, 4 s, … and ask the same model again this many times |
| `GEMINI_MAX_WAIT_SECONDS` | `45` | Overall time limit for one AI request including retries (keep under the 60 s server timeout) |
| `GEMINI_THINKING_LEVEL` | `low` | Gemini 3+: `minimal`, `low`, `medium` or `high` (empty = model default). Lower is faster |
| `GEMINI_THINKING_BUDGET` | `0` | Gemini 2.x only: thinking tokens (0 = off) |
| `GEMINI_TIMEOUT_SECONDS` | `20` | Request timeout |
| `REQUIRE_COLLEGE_EMAIL` | `True` | Only academic emails can register |
| `COLLEGE_EMAIL_SUFFIXES` | `.ac.in,.edu,.edu.in` | Accepted email domain endings |
| `ALLOWED_EMAIL_DOMAINS` | – | Exact allow-list (e.g. `bmsce.ac.in`); overrides suffixes |
| `REQUIRE_EMAIL_VERIFICATION` | `True` | Only verified students can sell, buy and message (browsing always works). `False` turns the check off |
| `JWT_ACCESS_MINUTES` / `JWT_REFRESH_DAYS` | `30` / `7` | Token lifetimes |
| `THROTTLE_AUTH` / `THROTTLE_AI` / `THROTTLE_AI_DAILY` / `THROTTLE_MESSAGES` / `THROTTLE_CONTACT` | `10/min` / `10/min` / `100/day` / `30/min` / `5/hour` | Rate limits |
| `MEDIA_ROOT` | `backend/media` | Where uploaded images are stored |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME` | (empty) | Deployment only: `build.sh` runs `ensure_admin`, which creates this admin account if it doesn't exist (never changes an existing one) |
| `SEED_DEMO_DATA` | `False` | Deployment only: `True` makes `build.sh` load the demo data on every deploy (existing rows are skipped) |
| `SERVE_MEDIA` | same as `DEBUG` | Let Django serve uploaded images |
| `MAX_IMAGE_SIZE_MB` / `MAX_IMAGES_PER_PRODUCT` | `5` / `5` | Upload limits |
| `FRONTEND_URL` | `http://localhost:5173` | Address of the React app used in email links (`npm start` sets `http://localhost:8000` itself; deployed: your Vercel URL) |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` / `EMAIL_USE_TLS` | – / `587` / – / – / `True` | SMTP server for real emails. With `EMAIL_HOST` empty, emails (and their links) are printed in the server terminal |
| `DEFAULT_FROM_EMAIL` | `Campus Connect <EMAIL_HOST_USER>` | Sender shown in emails |
| `EMAIL_TIMEOUT` | `15` | Seconds before giving up on the mail server (registration never hangs) |

---

## API reference

Base URL: `/api`. JSON uses snake_case. Send the access token as `Authorization: Bearer <access>`.

**Auth needed:** 🔓 public · 🔐 logged in · 🛡️ administrator.

### Conventions
- **Errors** always look like `{"detail": "Readable message", "errors": {"field": ["…"]}}` (`errors` only for validation problems).
- **Status codes:** `200` OK, `201` created, `204` deleted, `400` validation error, `401` not logged in / bad token, `403` not allowed, `404` not found (also returned for private data you can't see), `409` state conflict (e.g. item no longer available), `429` rate limited, `503`/`504` AI service unavailable / timed out.
- **Lists** are paginated: `{"count", "next", "previous", "results"}`, with `?page=` and `?page_size=` (max 100).

### Authentication `/api/auth/`
| Method | Endpoint | | Description |
|---|---|---|---|
| POST | `/auth/register/` | 🔓 | `{full_name, email, college, student_id?, phone?, password, confirm_password?}` → `{user, access, refresh, detail, verification_email_sent}` and emails a verification link |
| POST | `/auth/login/` | 🔓 | `{email, password}` → `{user, access, refresh}` |
| POST | `/auth/logout/` | 🔐 | `{refresh}`: blacklists the refresh token |
| POST | `/auth/token/refresh/` | 🔓 | `{refresh}` → `{access, refresh}` (refresh tokens rotate) |
| GET / PATCH | `/auth/profile/` | 🔐 | Own profile (account + student profile). Editable (JSON or multipart): `full_name, username, college, student_id, department, year_of_study, phone, bio, profile_picture` (send empty to remove) |
| POST | `/auth/verify-email/` | 🔓 | `{uid, token}` from the emailed link → marks the email verified |
| POST | `/auth/verify-email/resend/` | 🔐 | Email a new verification link (`503` if the email could not be sent) |
| POST | `/auth/change-password/` | 🔐 | `{current_password, new_password}` |
| POST | `/auth/password-reset/` | 🔓 | `{email}`: emails a reset link (same answer whether or not the email exists) |
| POST | `/auth/password-reset/confirm/` | 🔓 | `{uid, token, new_password}` |
| GET | `/auth/users/` | 🛡️ | All users with listing counts (`?search=`) |
| PATCH | `/auth/users/<id>/` | 🛡️ | `{is_active}` or `{role}` (suspend / activate) |

### Categories & products
| Method | Endpoint | | Description |
|---|---|---|---|
| GET | `/categories/` | 🔓 | All categories with `product_count` |
| GET | `/categories/<slug>/` | 🔓 | One category |
| GET | `/categories/<slug>/products/` | 🔓 | Listings in a category (supports product filters) |
| GET | `/products/` | 🔓 | List listings (see filters below). With `?search=` the response adds `search` and `related_results` (see below) |
| GET | `/products/suggestions/?q=` | 🔓 | Search-box suggestions while typing (2+ characters): `{query, corrected_query, results: [{id, title, price, category, category_name, image}]}` |
| POST | `/products/` | 🔐 | Create a listing (JSON, or multipart with `uploaded_images` files) |
| GET | `/products/<id>/` | 🔓 | Details (seller info, images, `is_owner`) |
| PUT / PATCH | `/products/<id>/` | 🔐 seller | Update (can also append `uploaded_images`) |
| DELETE | `/products/<id>/` | 🔐 seller / 🛡️ | Delete (blocked while an order is pending/accepted) |
| GET | `/products/my-products/` | 🔐 | Current user's listings, all statuses |
| GET | `/products/featured/` | 🔓 | Featured listings (`?limit=`) |
| GET | `/products/<id>/related/` | 🔓 | Similar listings |
| POST | `/products/<id>/images/` | 🔐 seller | Upload images (multipart field `images`, repeatable) |
| DELETE | `/products/<id>/images/<image_id>/` | 🔐 seller | Remove an image |
| PATCH | `/products/<id>/status/` | 🔐 seller | `{status: available | reserved | sold}` (`409` when putting a listing with 0 units back on sale) |
| POST | `/products/<id>/report/` | 🔐 | `{reason: sold | misleading | price | prohibited | spam | other, details?}` |
| GET | `/sellers/<user_id>/` | 🔓 | Public seller card (name, college, member since, listing count) |
| GET | `/sellers/<user_id>/products/` | 🔓 | A seller's listings |
| GET | `/recommendations/` | 🔓 | `?categories=books,electronics&limit=4` (+ the user's order/chat history when logged in) |
| GET / PATCH | `/admin/reports/`, `/admin/reports/<id>/` | 🛡️ | Review reports, `{is_resolved: true}` |
| GET | `/admin/stats/` | 🛡️ | Dashboard numbers, monthly listings, category breakdown, recent activity |

**Quantity:** `quantity` is how many identical units are still available (1–100 when listing, e.g. 4 sealed notebook packs; `price` is per unit). Accepting an order takes its units out of stock, and the listing becomes **reserved** at 0. Cancelling an accepted order puts the units back. A seller can edit the quantity to restock (at least 1).

**Search help:** when `?search=` finds nothing as typed, the API fixes spelling mistakes using words from real listing titles and category names, and returns the results for the corrected words:
```json
{"count": 1, "results": [ ... ], "search": {"query": "calculater", "corrected_query": "calculator", "related_reason": null}, "related_results": []}
```
If even the corrected words find nothing, `results` is empty and `related_results` holds up to 8 available listings that look similar (`related_reason: "similar"`, ranked with PostgreSQL's `pg_trgm` word similarity), or the newest featured listings (`"popular"`). The logic is in `products/search.py`.

**Product filters:** `search` (title + description) · `category=books,electronics` · `condition=new,like_new` (codes or labels) · `min_price` · `max_price` · `available=true|false` · `status=available|reserved|sold` · `seller=<id>` · `campus=<text>` · `ordering=price|-price|created_at|-created_at`.

**Create a listing (multipart):**
```bash
curl -X POST http://localhost:8000/api/products/ \
  -H "Authorization: Bearer $ACCESS" \
  -F title="Casio fx-991ES Plus" -F description="Exam approved, used one semester, with cover." \
  -F price=750 -F quantity=1 -F category=electronics -F condition="Like New" -F location="CSE Block" \
  -F uploaded_images=@photo1.jpg -F uploaded_images=@photo2.jpg
```

**Product response (shortened):**
```json
{
  "id": 2, "title": "Casio fx-991ES Plus", "price": "750.00", "original_price": "1295.00",
  "category": "electronics", "category_detail": {"id": 2, "name": "Electronics", "slug": "electronics", "icon": "bi-laptop"},
  "condition": "like_new", "condition_display": "Like New", "status": "available", "is_available": true, "quantity": 1,
  "location": "CSE Block", "campus": "BMS College of Engineering",
  "seller": {"id": 2, "name": "Priya Nair", "avatar": "PN", "college": "BMS College of Engineering", "listings": 3},
  "images": [{"id": 3, "image": "http://localhost:8000/media/products/2/photo1.jpg"}],
  "is_owner": false, "created_at": "2026-11-27T10:30:00+05:30"
}
```

### Wishlist `/api/wishlist/`
| Method | Endpoint | | Description |
|---|---|---|---|
| GET | `/wishlist/` | 🔐 | My saved listings, newest first |
| POST | `/wishlist/` | 🔐 | `{product}`: save (201, or 200 if already saved) |
| DELETE | `/wishlist/<product_id>/` | 🔐 | Remove |

### Orders `/api/orders/`
| Method | Endpoint | | Description |
|---|---|---|---|
| POST | `/orders/` | 🔐 | `{product, quantity?, note?, meeting_point?}` → pending order (`quantity` defaults to 1). `400` more units than available, `403` own product, `409` unavailable / duplicate |
| GET | `/orders/` | 🔐 | All my orders (`?role=buyer|seller`, `?status=`) |
| GET | `/orders/my-orders/` | 🔐 | Orders I placed |
| GET | `/orders/seller-orders/` | 🔐 | Orders for my listings |
| GET | `/orders/<id>/` | 🔐 buyer/seller | Details, including `can_accept`, `can_reject`, `can_cancel`, `can_complete` |
| POST | `/orders/<id>/accept/` | 🔐 seller | pending → accepted; the units leave the stock. At 0 units the item becomes **reserved**. Pending requests for more units than remain are rejected. `409` if not enough units are left |
| POST | `/orders/<id>/reject/` | 🔐 seller | pending → rejected |
| POST | `/orders/<id>/cancel/` | 🔐 buyer | pending/accepted → cancelled; accepted units go back into stock (a reserved item becomes available again) |
| POST | `/orders/<id>/complete/` | 🔐 seller | accepted → completed; the item becomes **sold** once no units are left and no other accepted order is waiting |

`total_price` = `unit_price` × `quantity`. Payment happens in person at campus pickup.

### Messaging `/api/messages/`
| Method | Endpoint | | Description |
|---|---|---|---|
| POST | `/messages/` | 🔐 | `{receiver?, product?, content}`: send; creates the conversation if needed |
| GET | `/messages/conversations/` | 🔐 | My conversations: other participant, product, last message, `unread_count` |
| POST | `/messages/conversations/` | 🔐 | `{product}` and/or `{receiver}`: start or reopen a conversation |
| GET | `/messages/<conversation_id>/` | 🔐 participant | `{conversation, messages}` oldest → newest; `?after=<message id>` for new ones, `?limit=` |
| POST | `/messages/<conversation_id>/` | 🔐 participant | `{content}`: reply |
| POST | `/messages/<conversation_id>/read/` | 🔐 participant | Mark received messages as read |
| GET | `/messages/unread-count/` | 🔐 | `{unread}` |

The sender is always the logged-in user (never read from the request body). Non-participants get `404`.

### Notifications `/api/notifications/`
| Method | Endpoint | | Description |
|---|---|---|---|
| GET | `/notifications/` | 🔐 | My notifications (`?unread=true`), newest first |
| GET | `/notifications/unread-count/` | 🔐 | `{unread}` for the bell badge |
| POST | `/notifications/<id>/read/` | 🔐 | Mark one as read |
| POST | `/notifications/read-all/` | 🔐 | Mark all as read |
| DELETE | `/notifications/<id>/` | 🔐 | Delete one |

Created automatically: new order request (→ seller), accepted / declined / completed (→ buyer), cancelled (→ seller), and new message (→ receiver; unread messages in one chat collapse into one notification).

### AI `/api/ai/`
| Method | Endpoint | | Description |
|---|---|---|---|
| POST | `/ai/generate-description/` | 🔐 | `{title, category, condition, details?}` → `{description, model, requires_review: true}`. Nothing is saved |
| POST | `/ai/assistant/` | 🔓 | `{message, history?: [{role: user|assistant, text}]}` → `{reply, products}` |

**Checking your Gemini setup:** `python manage.py check_gemini` sends one test request and explains any problem (wrong key, model not available, rate limit, network blocked). `python manage.py check_gemini --list-models` lists the models your key can use; set one with `GEMINI_MODEL=` in `.env`. With `DEBUG=True`, the app's own AI error messages also include Google's reason.

Inputs are validated before reaching Gemini (length limits, no links or prompt-injection phrases). The assistant only recommends real, available listings. Limits: 10 requests/minute and 100/day per user (or per IP).

### Utility
| Method | Endpoint | | Description |
|---|---|---|---|
| GET | `/health/` | 🔓 | `{"status": "ok", "database": "ok"}`: Render health check |
| GET | `/stats/` | 🔓 | `{students, listings, available_listings, campuses, categories}` for the home page |
| POST | `/contact/` | 🔓 | `{name, email, subject?, message}`: Contact Us form (stored, visible in Django admin) |
| GET | `/docs/`, `/redoc/`, `/schema/` | 🔓 | Interactive docs and OpenAPI schema |

---

## Security
- Passwords are hashed by Django (PBKDF2) and checked by Django's password validators.
- JWT access tokens (30 min) and rotating refresh tokens (7 days) with blacklisting on logout.
- Role-based (`IsAdminRole`) and object-level permissions (only the seller edits a listing; only the buyer/seller see an order; only participants see a conversation).
- Email verification (on by default): unverified students can browse but not sell, buy or message. Links are signed, single-purpose tokens.
- Public seller data never includes email, phone or student ID.
- Image uploads are size-limited and verified with Pillow (only real JPEG/PNG/WEBP files).
- Rate limits on login/registration/password reset, messaging and AI endpoints.
- Secrets come only from environment variables. Production refuses to start without `SECRET_KEY` and `DATABASE_URL`.
- Production settings: HTTPS redirect, secure cookies, HSTS, `X-Frame-Options: DENY`, restricted CORS.
- Unexpected errors are logged and returned as a generic message (no stack traces).

## Tests
```bash
cd backend
source .venv/bin/activate
python manage.py test                     # all 204 tests
python manage.py test orders              # one app
python manage.py test core.tests.test_workflow -v 2   # the 10-step marketplace workflow
```
The 204 tests cover authentication and email verification (including the HTML email and the admin commands), profiles, products and images, search, spelling correction, related items and filters, real demo photos that survive restarts, multi-unit stock, the order lifecycle and **concurrent orders** (PostgreSQL row locking), messaging privacy, notifications, the wishlist, the AI endpoints (Gemini is mocked, so no key is needed), database constraints and transactions, and the full register-to-completed-order workflow. They run against PostgreSQL using `DATABASE_URL` (the user needs `CREATEDB`).

Frontend unit tests and Playwright browser tests: see [docs/TESTING.md](../docs/TESTING.md).

---

## Deploying to Render

This repository includes a [`render.yaml`](../render.yaml) Blueprint that creates the PostgreSQL database and the web service, both on Render's **free** plan. Full step-by-step guide: [docs/DEPLOYMENT.md](../docs/DEPLOYMENT.md).

1. Push the repository to GitHub.
2. In Render: **New → Blueprint**, then select the repository.
3. Enter the values Render asks for:
   - `ADMIN_EMAIL`, `ADMIN_PASSWORD`: your admin login, created on the first deploy
   - `GEMINI_API_KEY`: from Google AI Studio
   - `CORS_ALLOWED_ORIGINS`: your Vercel URL, e.g. `https://campus-connect.vercel.app`
   - `FRONTEND_URL`: the same Vercel URL
   - `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`: optional, for real verification emails
4. Deploy. On each deploy Render runs:
   - **Build:** `./build.sh`: installs requirements, `collectstatic`, `migrate`, `ensure_admin` (creates the admin if missing), `seed_demo_data` (when `SEED_DEMO_DATA=True`) and `repair_media` (copies the photos from `demo_photos/` and recreates the other demo photos)
   - **Start:** `gunicorn config.wsgi:application`
   - **Health check:** `/api/health/`, answered by `core.middleware.HealthCheckMiddleware` before the host and HTTPS checks, because Render calls it directly

**Uploaded images:** on the free plan the filesystem is wiped on every deploy, so photos students upload disappear (demo photos are recreated by the build). To keep them, switch to the paid `starter` instance type, attach a persistent disk at `/var/data` and set `MEDIA_ROOT=/var/data/media`; the build then leaves photos alone, and you load the demo data once from the Shell.

**Manual setup (without the Blueprint):** create a PostgreSQL database and a Python web service with root directory `backend`, build command `./build.sh` and the start command above. Set `DATABASE_URL` (the internal connection string), `SECRET_KEY`, `DEBUG=False`, `SERVE_MEDIA=True`, `SEED_DEMO_DATA=True`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_URL` and `GEMINI_API_KEY`.

### Frontend on Vercel
Set the project root to `frontend`, then add these environment variables:
```env
VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api
VITE_USE_API=true
```
Redeploy. Make sure the Vercel URL is listed in the backend's `CORS_ALLOWED_ORIGINS`.

## More documentation
- [docs/DATABASE.md](../docs/DATABASE.md): ER diagram, every table and column, constraints, transactions, migrations, backup/restore
- [docs/DEPLOYMENT.md](../docs/DEPLOYMENT.md): step-by-step Render + Vercel deployment and checklist
- [docs/TESTING.md](../docs/TESTING.md): running all test suites
- [docs/PROJECT_REPORT.md](../docs/PROJECT_REPORT.md): the academic project report

## Roadmap ideas
- Real-time chat and notifications with Django Channels (the messaging and notification services are already separate from the views)
- Online payments (UPI) with confirmation at pickup
- Seller ratings and reviews
