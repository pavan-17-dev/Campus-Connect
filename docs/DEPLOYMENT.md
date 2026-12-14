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

### Option A: Blueprint (recommended, free)
1. In Render: **New → Blueprint**. Connect GitHub if asked, pick the `Campus-Connect` repository and the `main` branch, and give the Blueprint a name (e.g. `campus-connect`).
2. Render reads [`render.yaml`](../render.yaml) and shows what it will create, both on the **free** plan in Singapore:
   - `campus-connect-db`: a PostgreSQL database
   - `campus-connect-api`: the Django web service
3. Fill in the values it asks for:
   | Variable | Value |
   |---|---|
   | `ADMIN_EMAIL` | the email you will use to log in as administrator |
   | `ADMIN_PASSWORD` | a strong password: at least 8 characters, not only numbers, not a common word |
   | `GEMINI_API_KEY` | your key from Google AI Studio |
   | `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` for now; you change it to your Vercel URL in Step 3 |
   | `FRONTEND_URL` | `http://localhost:5173` for now; changed in Step 3 |
   | `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | leave empty for now (see Step 4) |
4. Click **Deploy Blueprint**. The first deploy takes 5–10 minutes. Every deploy runs `./build.sh`, which:
   - installs the requirements and collects static files;
   - creates and updates the database tables (`migrate`);
   - creates your admin login from `ADMIN_EMAIL` / `ADMIN_PASSWORD` (only if it doesn't exist yet);
   - adds the demo students and listings (`SEED_DEMO_DATA=True`; anything that already exists is skipped);
   - copies the real photos from `backend/demo_photos/` onto the demo listings and recreates the generated photos of the rest, because the free plan deletes uploaded files on every restart and deploy.

   The start command is `gunicorn`, and Render checks `GET /api/health/` before switching to the new version.
5. When the service says **Live**, open `https://<your-api>.onrender.com/api/health/` (the address is at the top of the service page). It should show `{"status": "ok", "database": "ok"}`.

**Free plan limitations:**
- Photos uploaded through the website are deleted whenever the service restarts (also when it falls asleep) or redeploys. Demo listing photos are part of the code, so they come back automatically; see "Real photos for the demo listings" below.
- The service sleeps after about 15 minutes without visitors, so the first request can take 30–60 s.
- Free databases expire after a limited period, and a workspace can only have one free database (check Render's pricing page).

### Option B: Create the services by hand
Use this if the Blueprint doesn't work for you.
1. **New → PostgreSQL**, name `campus-connect-db`, region Singapore, plan Free. Copy its **Internal Database URL**.
2. **New → Web Service**, choose the repository:
   - Region: the same as the database
   - Root Directory: `backend`
   - Language: Python 3
   - Build Command: `./build.sh`
   - Start Command: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
   - Instance Type: Free
   - Health Check Path (under Advanced): `/api/health/`
3. Environment variables:
   ```
   PYTHON_VERSION=3.13.1
   DATABASE_URL=<Internal Database URL>
   SECRET_KEY=<long random string>
   DEBUG=False
   SERVE_MEDIA=True
   SEED_DEMO_DATA=True
   ADMIN_EMAIL=<your admin email>
   ADMIN_PASSWORD=<strong password>
   GEMINI_API_KEY=<your key>
   CORS_ALLOWED_ORIGINS=http://localhost:5173
   FRONTEND_URL=http://localhost:5173
   ```
   Generate a secret key locally with:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

### Real photos for the demo listings (free)
Photos in `backend/demo_photos/` are part of the code, so they survive restarts on the free plan. Name each photo after its listing (for example `casio-calculator.jpg`, and `casio-calculator-2.jpg` for a second one), put it in that folder and push to `main`; Render rebuilds and shows it. The file names for all 18 demo listings are in [backend/demo_photos/README.md](../backend/demo_photos/README.md). On your own computer, `python manage.py demo_photos` applies them straight away.

### Keeping uploaded photos (paid)
Switch the web service to the **Starter** instance type, add a **Disk** (mount path `/var/data`, 1 GB) and the variable `MEDIA_ROOT=/var/data/media`. A disk isn't attached during builds, so with `MEDIA_ROOT` set the build stops writing photos: load the demo data once from the service's **Shell** with `python manage.py seed_demo_data`.

### Admin login and other commands
- The admin account is created on the first deploy. Changing `ADMIN_PASSWORD` later does **not** change it; change the password in the Django admin (`/admin/`) instead.
- Don't use `seed_demo_data --with-admin` on a live site: that admin's password is written in the README.
- To run any other `manage.py` command against the live database from your computer (the free plan has no Shell), in `backend/` with the virtual environment active, in PowerShell:
  ```powershell
  $env:DATABASE_URL="<External Database URL from the database page>"
  python manage.py verify_student student@college.ac.in
  ```
  Close that PowerShell window afterwards, so your local app goes back to your local database.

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
   This one is **required** on Vercel, and the build stops with a clear message if it's missing or doesn't end in `/api`. Without it the app calls `/api` on the Vercel address, which only works locally (where Vite or Django answer it).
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

New students must open the link in their verification email before they can sell, buy or message (`REQUIRE_EMAIL_VERIFICATION=True` is the default). Without email settings, emails are only printed in the Render log, so students never receive them. For a demo that's enough: open the web service → **Logs** and search for `Verification link for user`; that line holds the student's link.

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
- copy the link from the service's **Logs** (search for `Verification link for user`);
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
| "Cannot reach the server" or "Could not load products" | Wrong `VITE_API_BASE_URL`, a CORS mistake, or the server is still starting after more than 90 s | Check the URL ends with `/api` and the browser console (F12) for CORS errors; click **Try again** |
| `400 Bad Request` from Render | Host not allowed | Render's hostname is added automatically; add a custom domain to `ALLOWED_HOSTS` |
| Admin page has no styling | `collectstatic` didn't run | Check the build log for `./build.sh` |
| Blueprint asks for a payment card | An older `render.yaml` that used the paid "starter" plan | Deploy from the latest `main`; its Blueprint uses the free plan |
| Blueprint: "free database limit" or similar | A workspace can only have one free PostgreSQL database | Delete the old free database in Render, or use Option B with it |
| Build fails with `ADMIN_PASSWORD is too weak` | The admin password breaks Django's password rules | Choose a longer, less common password in Render → Environment, then **Manual Deploy** |
| Build fails with `Permission denied: ./build.sh` | The file lost its "executable" flag | Change the build command to `bash build.sh` |
| Build fails while running `migrate` | Database error | Read the last lines of the build log; check `DATABASE_URL` points at the database |
| Deploy stays "in progress", then says the health check failed | Older code answered Render's health check with 400 | Deploy from the latest `main` (the health check now always answers) |
| Uploaded photos disappear | Free instance without a disk | For demo listings, put the photos in `backend/demo_photos/` (Step 1); for everything else see "Keeping uploaded photos (paid)" |
| A photo in `backend/demo_photos/` isn't used | Its file name matches no listing, or it isn't a JPG/PNG/WEBP | Search the build log for `skip  demo_photos/`; it names the file and the reason |
| AI says "not configured" | `GEMINI_API_KEY` missing | Add it in Render → Environment |
| AI says "busy" (429) | Gemini quota or rate limit | Wait a minute; check your quota in Google AI Studio |
| Refreshing `/dashboard` on Vercel gives 404 | Root directory isn't `frontend` | `vercel.json` must be in the deployed root |
| Vercel build stops with `VITE_API_BASE_URL is not set` (or "is not a server address ending in /api") | The frontend doesn't know where the API is | Vercel → Settings → Environment Variables: `VITE_API_BASE_URL=https://<your-api>.onrender.com/api` for Production and Preview, then Redeploy |
| App says "The app is not connected to its server", or the console shows `405` for `api/auth/login/` | Requests go to the Vercel site instead of Render (site built before `VITE_API_BASE_URL` was set) | Set `VITE_API_BASE_URL` as above and **Redeploy**: Vite only reads it while building |
| Vercel build: `vite: command not found` | Vercel built the repository's top folder | Vercel → Settings → Build and Deployment → **Root Directory** = `frontend`, then Redeploy |
| First visit shows "Waking up the server…" for up to a minute | The free Render service was asleep | Nothing to fix: the app waits and retries, then loads. Open the site a minute before a demo |

## Updating the live site
Push to the GitHub branch that Render and Vercel deploy from (usually `main`). Both redeploy automatically; Render runs any new migrations during the build, before switching to the new version.
