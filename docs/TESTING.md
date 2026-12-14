# Testing Campus Connect

| Suite | Tool | Tests | Needs |
|---|---|---|---|
| Backend | Django test runner (on PostgreSQL) | 204 | PostgreSQL + `backend/.env` |
| Frontend unit | Vitest + React Testing Library | 44 | Nothing (uses sample data) |
| End-to-end | Playwright (Chromium) | 19 | Backend and frontend running, demo data loaded |

**Shortcut:** from the project folder, `npm test` runs the backend and frontend unit tests one after the other and prints a summary.

## 1. Backend tests
```bash
cd backend
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python manage.py test              # all 204 tests
```
Useful variations:
```bash
python manage.py test orders                          # one app
python manage.py test core.tests.test_workflow -v 2   # the 10-step workflow
python manage.py test core.tests.test_database -v 2   # database tests
```
Tests create a temporary database `test_campus_connect`, so the database user needs the `CREATEDB` permission:
```sql
ALTER USER campus CREATEDB;
```
Gemini is mocked in tests, so no API key is needed and nothing is billed.

| File | Covers |
|---|---|
| `accounts/tests/test_auth.py` | Registration, college-email rule, login, rate limit, logout/blacklist, refresh, profile, change/reset password, admin user management |
| `accounts/tests/test_verification.py` | Verification email (text + HTML, link to the frontend), valid/forged links, resend, delivery failures, verified-only selling/buying/messaging, `ensure_admin` (admin account from the environment), `verify_student` and `check_email` commands, Django admin actions |
| `products/tests/test_products.py` | Create with images, image validation, permissions, delete rules, availability, quantity and restocking, stale edits keep the stock, reports, search/filter/sort, categories, sellers, featured/related/recommendations |
| `products/tests/test_search.py` | Spelling correction ("calculater" → "calculator"), filters still applied, related items when nothing matches (pg_trgm and the fallback without it), popular items, type-ahead suggestions |
| `products/tests/test_wishlist.py` | Add/list/remove, privacy, validation |
| `products/tests/test_demo_photos.py` | Photos in `backend/demo_photos/` replace the demo cards, come back after the server loses its files, are shrunk, turned upright and stripped of hidden details; broken or misnamed files are reported, students' own listings untouched |
| `orders/tests/test_orders.py` | Place/accept/reject/cancel/complete, permissions, history, multi-unit stock (total price, partial accepts, units returned on cancel, sold after the last hand-over), **concurrent orders on PostgreSQL** (never more units than exist) |
| `messaging/tests/test_messaging.py` | Conversations, sending, privacy (404 for others), sender spoofing, validation, polling |
| `notifications/tests/test_notifications.py` | Who gets notified for each event, message collapsing, API privacy |
| `ai_features/tests/test_ai.py` | Validation, error translation (429/503/504/502), key never leaked, rate limit, assistant grounding |
| `core/tests/test_database.py` | Connection, CRUD, relationships, delete rules, constraints, validation, transaction rollback |
| `core/tests/test_workflow.py` | Register (+ open the verification link from the email) → sell → search → view → message → order → accept → complete → histories |
| `core/tests/test_core.py`, `test_public.py` | Health check (also from an internal host over plain HTTP, as Render calls it), docs, error format, admin stats, reports, public stats, contact form |

## 2. Frontend unit tests
```bash
cd frontend
npm install
npm test            # runs once
npm run test:watch  # re-runs when files change
```

| File | Covers |
|---|---|
| `src/utils/validation.test.js` | Login/register/product validation (including quantity), password strength |
| `src/utils/fuzzy.test.js` | Word similarity, spelling correction and related items for the offline sample-data mode |
| `src/components/SearchBar.test.jsx` | Suggestions while typing, "Did you mean", arrow keys + Enter, Escape |
| `src/utils/format.test.js` | ₹ formatting with Indian digit grouping, discounts, "x minutes ago" |
| `src/api/normalize.test.js` | API → component data conversion (including quantity and unit price), placeholder images |
| `src/api/axios.test.js` | Reading `{detail, errors}` error responses; waiting and retrying while a sleeping server wakes up (GET only), the "Waking up" signal; a clear message when requests reach the page host instead of Django |
| `src/components/LoginForm.test.jsx` | Validation messages, show/hide password, links |
| `src/components/ProductCard.test.jsx` | Price, category, seller, sold/reserved badges, "N left" badge, wishlist toggle |
| `src/components/FilterSidebar.test.jsx` | Category, condition, price and availability filters, reset |

## 3. End-to-end browser tests
These click through the real app in Chromium against the real API and database.

**One-time setup:**
```bash
cd frontend
npx playwright install chromium
```

**Each run:** start the app in one terminal (from the project folder):
```bash
npm run dev
```
Then run the tests in a second terminal:
```bash
npm run test:e2e
```
To test the single-server mode (`npm start`) instead, point the tests at port 8000:
```bash
E2E_BASE_URL=http://localhost:8000 npm run test:e2e
```
(Windows PowerShell: `$env:E2E_BASE_URL="http://localhost:8000"; npm run test:e2e`)

The demo accounts must exist, so run `python manage.py seed_demo_data --with-admin` once beforehand.

> **Rate limit:** the suite logs in many times in a row. With the default limit (10 logins per minute) some tests get "Too many attempts". For local test runs, add this to `backend/.env` and restart `runserver`:
> ```env
> THROTTLE_AUTH=300/min
> ```
> Never use this value in production.

| File | Covers |
|---|---|
| `e2e/workflow.spec.js` | The 10-step workflow from the project brief, all through the UI |
| `e2e/new-features.spec.js` | A new student must verify their email before buying (opens the real verification link); a listing with 5 units, quantity picker and total, accepting reduces the stock; spelling correction, suggestions and related items in search |
| `e2e/features.spec.js` | Home stats, wishlist saved on the server, editing a listing and its availability, seller profile, contact form, profile edit and wrong current password, invalid email links, route aliases, Admin link only for admins, no sideways scrolling at phone width on 10 pages |

New students are verified the way a real student would be: the test asks the backend for that student's verification link (`python manage.py verify_student <email> --link`, run with `backend/.venv`) and opens it.

Each run creates new users and listings with unique names, so tests can be repeated. Run `seed_demo_data` again, or reset the database, if you want a clean demo afterwards.

## 4. Manual checks before a demo
- `python manage.py check --deploy` with production settings (only the HSTS-preload note should remain)
- `python manage.py makemigrations --check --dry-run` reports "No changes detected"
- `npm run build` succeeds
- The checklist in [DEPLOYMENT.md](DEPLOYMENT.md#step-5-post-deployment-checklist) on the deployed URLs
