# Campus Connect – Marketplace for Students

A campus-only marketplace where students buy, sell and exchange books, electronics, stationery, clothing, college accessories, sports equipment and hostel essentials.

| Part | Folder | Stack | Deploys to |
|---|---|---|---|
| Frontend | [`frontend/`](frontend) | React 18 + Vite, Bootstrap 5, CSS, React Router, Axios | Vercel |
| Backend | [`backend/`](backend) | Django 5.2, Django REST Framework, PostgreSQL, JWT, Google Gemini | Render |

Full backend documentation (setup, every API endpoint, tests, deployment) is in **[backend/README.md](backend/README.md)**.

## Quick start

### One-time setup
You need **Python 3.12+**, **Node.js 18+** and **PostgreSQL 14+**. Database creation is explained in [backend/README.md](backend/README.md#2-create-the-database).

Backend (in a terminal):
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env  → then set DEBUG=True, SECRET_KEY, DATABASE_URL
python manage.py migrate
python manage.py seed_demo_data --with-admin   # optional demo data
```
Frontend:
```bash
cd frontend
npm install
```

### Run everything with one command
From the **project folder** (the one containing `backend/` and `frontend/`), pick one:

| Command | What it does | Open |
|---|---|---|
| `npm run dev` | Starts Django **and** the React dev server together, with live reload when you edit code | http://localhost:5173 |
| `npm start` | Builds the React app, then **one server** (Django) serves the website, the API and the admin, which is simplest for a demo | http://localhost:8000 |
| `npm test` | Runs the backend tests **and** the frontend unit tests | |
| `npm run test:e2e` | Browser tests (keep `npm run dev` running in another terminal) | |

Both run commands first apply any new database migrations automatically, explain clearly if PostgreSQL isn't running, and stop everything with **Ctrl+C**.

| Address (`npm start`) | What |
|---|---|
| http://localhost:8000/ | The Campus Connect website |
| http://localhost:8000/api/docs/ | API documentation (Swagger) |
| http://localhost:8000/admin/ | Django admin |
| http://localhost:8000/admin-panel | The app's own admin dashboard (admins only) |

> **Demo login:** after `seed_demo_data`, log in as `demo.student@bmsce.ac.in` / `CampusDemo@2026` (admin: `admin@campusconnect.ac.in`).
> **New accounts must verify their college email** before selling, buying or messaging. Without email settings, the verification email is printed in the terminal running the server: open the `Verification link for user …` line. To send real emails or verify a student by hand, see [backend/README.md](backend/README.md#8-email-verification).
> No `.env` file is needed in `frontend/` for local use: the app calls `/api` on the same address, and Vite forwards it to Django. For an offline demo with built-in sample data and no backend, create `frontend/.env.local` with `VITE_USE_API=false`.

**Product photos show a grey bag icon instead of the photo?** Older copies of `backend/.env.example` had an empty `MEDIA_ROOT=` line, which saved photos in the wrong folder. Pull the latest code, then in `backend/` run `python manage.py repair_media` once. It moves the photos into `backend/media/` and regenerates any missing demo images. Make sure `backend/.env` has `DEBUG=True` locally.

You can still run the two servers separately: `python manage.py runserver` in `backend/` and `npm run dev` in `frontend/`.

## Pages

| Route | Page |
|---|---|
| `/` | Home: hero with live statistics, search, categories, featured products, how it works, "Recommended for You", CTA |
| `/marketplace`, `/search` | Search with suggestions while you type, spelling correction ("Showing results for calculator") and similar items when nothing matches; category, price, availability and condition filters, sorting, server-side "load more" (filters are kept in the URL) |
| `/categories`, `/categories/:slug` | All categories with item counts / one category |
| `/product/:id` | Image gallery, details, units available, seller link, quantity picker + Request to Buy, Contact Seller, wishlist, report, related products |
| `/product/:id/edit` 🔒 | Edit your listing, add or remove photos |
| `/sellers/:id` | Public seller profile and their listings |
| `/login`, `/register` | Auth with validation, show/hide password, remember me, password strength |
| `/forgot-password`, `/reset-password` | Request and use a password-reset link |
| `/verify-email` | Opens the verification link from the welcome email |
| `/sell` 🔒 | Listing form with quantity (one or many units), photo upload and preview, plus "Write with AI" |
| `/dashboard`, `/profile` 🔒 | Buyer and seller summaries, profile, My Listings, My Orders, Wishlist, Messages, Notifications, Edit Profile (photo, change password) |
| `/my-products`, `/orders`, `/notifications` 🔒 | Shortcuts to those dashboard tabs |
| `/wishlist` | Saved products (stored on the server when logged in) |
| `/messages` 🔒 | Conversation list and chat window |
| `/admin-panel` 🔒 admin | Live stats, listings chart, category breakdown, activity feed, user/listing/report management |
| `/about`, `/contact`, `/help`, `/privacy`, `/terms` | Info pages; the contact form saves to the backend |

🔒 = redirects to login and returns afterwards. The navbar has a **notification bell** for order updates and new messages, and a floating **AI Assistant** in the bottom-right corner.

## Documentation

| Document | Contents |
|---|---|
| [backend/README.md](backend/README.md) | Backend setup, configuration, every API endpoint |
| [docs/DATABASE.md](docs/DATABASE.md) | ER diagram, tables and columns, constraints, transactions, migrations, sample rows, backup/restore |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Deploying to Render and Vercel, post-deployment checklist, troubleshooting |
| [docs/TESTING.md](docs/TESTING.md) | Running the backend, frontend unit and browser tests |
| [docs/PROJECT_REPORT.md](docs/PROJECT_REPORT.md) | Academic report: requirements, architecture, DFD/UML diagrams, test cases, screenshots |
| [docs/CHECKLIST.md](docs/CHECKLIST.md) | Status of every requirement |

## Tests

```bash
npm test             # 204 backend tests (PostgreSQL) + 44 frontend unit tests
```
```bash
npm run test:e2e     # 19 browser tests (keep `npm run dev` running in another terminal; see docs/TESTING.md)
```

## Project structure

```
package.json, scripts/    # one-command scripts: npm run dev / npm start / npm test
render.yaml               # Render Blueprint (database + API service)
docs/                     # database docs, deployment, testing, project report, screenshots
backend/                  # Django project – see backend/README.md
├── config/               # settings, urls, wsgi/asgi
├── accounts/ products/ orders/ messaging/ notifications/ ai_features/ core/
└── requirements.txt, .env.example, build.sh

frontend/src
├── api/                  # axios.js (JWT, token refresh, errors) · normalize.js (API → component shapes)
├── services/             # product, auth, order, chat, notification, ai, admin, site services
├── context/              # AuthContext, WishlistContext, ToastContext
├── components/           # Navbar, Footer, HeroSection, CategoryCard, ProductCard, SearchBar, FilterSidebar,
│                         # ProductGrid, WishlistButton, LoginForm, RegisterForm, ProductForm, ChatWindow,
│                         # AIAssistant, EmptyState, Loader, ErrorState, PageHeader, ProtectedRoute … (+ .css each)
├── pages/                # One file (+ .css) per route
├── data/                 # Sample products, categories, conversations, admin stats
├── utils/                # Formatting (INR, dates), validation, image fallback, browsing interests
└── styles/global.css     # Design tokens (colours, radii, shadows) and Bootstrap overrides
```

## How the frontend talks to the backend

- `frontend/src/api/axios.js`: Axios instance that adds the JWT, refreshes expired tokens and reads the backend's `{detail, errors}` error format.
- `frontend/src/api/normalize.js`: converts the API's snake_case JSON into the camelCase objects the components use.
- `frontend/src/services/*`: one service per feature (products, auth, orders, chat, notifications, AI, admin, site). They call the API; only when `VITE_USE_API=false` do they fall back to built-in sample data.

The Gemini API key lives only in the backend (`GEMINI_API_KEY`). Never put it in a `VITE_*` variable, because those are bundled into public JavaScript.

## Deployment

- **Backend → Render:** use the included [`render.yaml`](render.yaml) Blueprint (PostgreSQL + web service on the free plan; it also creates your admin login and the demo data). Step-by-step instructions: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).
- **Frontend → Vercel:** set the root directory to `frontend` and the framework to Vite. Add `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api`. `vercel.json` adds the SPA rewrite so deep links work.
- Add the Vercel URL to the backend's `CORS_ALLOWED_ORIGINS`.
