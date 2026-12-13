# Deploying Campus Connect

The **backend + database run on Render** and the **frontend runs on Vercel**. You need:

- The GitHub repository (`pavan-17-dev/Campus-Connect`)
- A [Render](https://render.com) account (sign in with GitHub)
- A [Vercel](https://vercel.com) account (sign in with GitHub)
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)
- *(Optional)* SMTP details for real emails, e.g. a Gmail address with an [App Password](https://support.google.com/accounts/answer/185833)

> Deploy the backend first. The frontend needs the backend's URL, and the backend needs the frontend's URL for CORS.

---

## Step 1: Backend and database on Render

### Option A: Blueprint (recommended, paid "starter" web service)
1. In Render: **New → Blueprint**, then pick the repository. Render reads [`render.yaml`](../render.yaml) and creates:
   - `campus-connect-db`: a PostgreSQL database
   - `campus-connect-api`: the Django web service, with a 1 GB disk for uploaded images
2. Render asks for the values marked `sync: false`:
   | Variable | Value |
   |---|---|
   | `GEMINI_API_KEY` | your key from Google AI Studio |
   | `CORS_ALLOWED_ORIGINS` | your Vercel URL, e.g. `https://campus-connect.vercel.app` (if you don't have it yet, enter `http://localhost:5173` and update it in step 3) |
   | `FRONTEND_URL` | the same Vercel URL (used in email links) |
   | `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | your SMTP server and login, so verification emails are sent (see Step 4). Leave empty to add later |
3. Click **Apply**. On every deploy Render runs:
   - Build: `./build.sh` (installs requirements, `collectstatic`)
   - Pre-deploy: `python manage.py migrate --no-input` (creates and updates tables)
   - Start: `gunicorn config.wsgi:application`
   - Health check: `GET /api/health/` → `{"status": "ok", "database": "ok"}`

### Option B: Free instance (for a demo)
Free web services can't have a persistent disk or a pre-deploy command. Create the services by hand:
1. **New → PostgreSQL**, name `campus-connect-db`, plan Free. Copy its **Internal Database URL**.
2. **New → Web Service**, choose the repository:
   - Root directory: `backend`
   - Runtime: Python
   - Build command: `./build.sh && python manage.py migrate --no-input && python manage.py seed_demo_data && python manage.py repair_media`
     - `seed_demo_data` adds the demo students and listings. It skips anything that already exists, so it is safe on every deploy. Leave it out if you don't want demo data.
     - `repair_media` recreates the demo photos, because the free plan deletes files on every deploy. Photos that students upload are still lost (see the limitations below).
   - Start command: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
   - Health check path: `/api/health/`
3. Environment variables:
   ```
   PYTHON_VERSION=3.13.1
   DATABASE_URL=<Internal Database URL>
   SECRET_KEY=<long random string>
   DEBUG=False
   SERVE_MEDIA=True
   GEMINI_API_KEY=<your key>
   CORS_ALLOWED_ORIGINS=https://<your-app>.vercel.app
   FRONTEND_URL=https://<your-app>.vercel.app
   # Email verification is on by default; see Step 4 for the email settings
   EMAIL_HOST=smtp.gmail.com
   EMAIL_HOST_USER=<your Gmail address>
   EMAIL_HOST_PASSWORD=<16-letter Gmail app password>
   ```
   Generate a secret key locally with:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

**Free plan limitations:**
- Uploaded photos are deleted whenever the service restarts or redeploys.
- The service sleeps after inactivity, so the first request can take ~30 s.
- Free databases expire after a limited period (check Render's pricing page).

### After the first deploy
**Paid plan:** open the web service → **Shell** and run:
```bash
python manage.py createsuperuser             # your admin login
python manage.py seed_demo_data              # optional demo data (password CampusDemo@2026)
```
**Free plan:** there is no Shell, and the build command above already adds the demo data. Create your admin login from your own computer instead, in `backend/` with the virtual environment active, after pointing it at the Render database (Render → database → **External Database URL**). In PowerShell:
```powershell
$env:DATABASE_URL="<External Database URL>"
python manage.py createsuperuser
```
Don't use `--with-admin` on a live site: that admin's password is written in the README.

The first `migrate` also enables PostgreSQL's `pg_trgm` extension, which search uses to find related items. Render's PostgreSQL allows it. If the database user may not enable extensions, the migration prints a note and search falls back to a slower method.
Check it works: open `https://<your-api>.onrender.com/api/health/` and `https://<your-api>.onrender.com/api/docs/`.

---

## Step 2: Frontend on Vercel

1. In Vercel: **Add New → Project**, then import the repository.
2. Settings:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite (build `npm run build`, output `dist`, detected automatically)
3. **Environment Variables:**
   ```
   VITE_API_BASE_URL=https://<your-api>.onrender.com/api
   ```
   This one is **required** on Vercel. Without it the app calls `/api` on the Vercel address, which only works locally (where Vite or Django answer it).
   (`VITE_USE_API` defaults to the real API; only set it to `false` for an offline demo.)
4. **Deploy.** `frontend/vercel.json` already rewrites every route to `index.html`, so links like `/product/3` work after a page refresh.

> Never put `GEMINI_API_KEY` or any secret in Vercel. Everything starting with `VITE_` is bundled into public JavaScript.

---

## Step 3: Connect the two

1. Copy your Vercel URL (e.g. `https://campus-connect.vercel.app`).
2. In Render → web service → **Environment**, set:
   ```
   CORS_ALLOWED_ORIGINS=https://campus-connect.vercel.app
   FRONTEND_URL=https://campus-connect.vercel.app
   ```
   Use no trailing slash. Separate several URLs with commas.
3. *(Optional)* To allow Vercel preview deployments too, add
   ```
   CORS_ALLOWED_ORIGIN_REGEXES=^https://campus-connect-.*\.vercel\.app$
   ```
4. Save. Render redeploys automatically.

---

## Step 4: Email verification

New students must open the link in their verification email before they can sell, buy or message (`REQUIRE_EMAIL_VERIFICATION=True` is the default). Without email settings, emails are only printed in the Render log, so students never receive them.

**Send real emails (Gmail example):**
1. Use a Gmail account for the project. Turn on **2-Step Verification**, then create an **App password** at https://myaccount.google.com/apppasswords.
2. In Render → web service → **Environment**, add:
   ```
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_HOST_USER=yourproject@gmail.com
   EMAIL_HOST_PASSWORD=<16-letter app password>
   ```
   The sender becomes `Campus Connect <yourproject@gmail.com>` automatically. `FRONTEND_URL` must be your Vercel URL, because the links in the emails open it.
3. Test from the Render **Shell**. On the free plan, put the same values in your local `backend/.env` and run it on your computer: that checks the settings, but not Render's own network.
   ```bash
   python manage.py check_email you@example.com
   ```
   It shows the settings in use and explains failures (wrong app password, blocked port…).

If `check_email` cannot connect to the mail server from Render, the hosting plan may block outgoing email ports (see Render's "Free instance limitations" page). Then do one of these:
- verify students yourself: Django admin → Users → select them → **Mark email as verified**;
- or turn the requirement off: `REQUIRE_EMAIL_VERIFICATION=False`.

---

## Step 5: Post-deployment checklist

Tick each item using the deployed URLs:

- [ ] `https://<api>/api/health/` returns `"database": "ok"`
- [ ] `https://<api>/api/docs/` shows the Swagger page
- [ ] `https://<api>/admin/` lets you log in as the superuser
- [ ] The Vercel home page loads; the statistics under the hero show numbers
- [ ] Marketplace lists products; search and a category filter work
- [ ] A misspelled search (e.g. `calculater`) shows "Showing results for calculator"; typing in the search box shows suggestions
- [ ] Registering a new student sends the verification email; its link opens the Vercel site and says "You're verified!"
- [ ] Register a new student with a college email → you land on the dashboard
- [ ] Sell an item with a photo → the photo appears on the product page
- [ ] "Write with AI" fills in a description (proves the Gemini key works)
- [ ] The "Ask AI" assistant answers "calculator under 1000"
- [ ] In a second browser (or private window), register another student → message the seller → Request to Buy
- [ ] The seller's bell shows notifications → Accept → Mark completed
- [ ] Both students see the order under **My Orders**
- [ ] Refresh `/product/<id>` directly → the page loads (SPA rewrite works)
- [ ] Open the site on a phone → no sideways scrolling
- [ ] Browser console (F12) shows no CORS errors

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Browser console: "blocked by CORS policy" | Vercel URL not in `CORS_ALLOWED_ORIGINS` | Add it exactly (https, no trailing slash) and redeploy |
| "Cannot reach the server" in the app | Wrong `VITE_API_BASE_URL`, or the free service is asleep | Check the URL ends with `/api`; wait 30 s and retry |
| `400 Bad Request` from Render | Host not allowed | Render's hostname is added automatically; add a custom domain to `ALLOWED_HOSTS` |
| Admin page has no styling | `collectstatic` didn't run | Check the build log for `./build.sh` |
| Deploy fails at "pre-deploy" | Migration error | Read the log; run `python manage.py migrate` in the Shell |
| Uploaded photos disappear | Free instance without a disk | Use the starter plan with the disk from `render.yaml` |
| AI says "not configured" | `GEMINI_API_KEY` missing | Add it in Render → Environment |
| AI says "busy" (429) | Gemini quota or rate limit | Wait a minute; check your quota in Google AI Studio |
| Refreshing `/dashboard` on Vercel gives 404 | Root directory isn't `frontend` | `vercel.json` must be in the deployed root |

## Updating the live site
Push to the GitHub branch that Render and Vercel deploy from (usually `main`). Both redeploy automatically; Render runs any new migrations before switching to the new version.
