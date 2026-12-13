# Development Checklist

Status of every requirement, checked against the code and the automated tests, not just the screens.

**Status key:** ✅ Completed · 🔄 In Progress · ⏳ Pending · ⚠️ Requires Improvement

## Frontend pages
| Page / feature | Status | Notes |
|---|---|---|
| Home (hero, categories, featured, how it works, recommendations, footer) | ✅ | Statistics come from `/api/stats/` |
| Login / Registration | ✅ | Validation, show/hide password, remember me; server errors shown under fields |
| Forgot / reset password | ✅ | `/forgot-password` emails a link; `/reset-password` sets the new password |
| Email verification page | ✅ | `/verify-email` + banner with "Resend link" and "I've verified" |
| Product listing (Marketplace) & Search | ✅ | `/marketplace`, `/search`; server-side pagination; suggestions while typing, spelling correction, similar items when nothing matches |
| Product category page | ✅ | `/categories`, `/categories/<slug>` |
| Product details | ✅ | Gallery, units available, quantity picker, seller link, Request to Buy, Contact Seller, wishlist, report, related |
| Sell product | ✅ | Quantity (1–100 units), photo upload with preview, "Write with AI" |
| Edit product | ✅ | `/product/<id>/edit`, add/remove photos |
| User profile | ✅ | `/profile`: details, department, year, photo, change password |
| My products | ✅ | `/my-products`: edit, availability, delete |
| Buyer & seller dashboards | ✅ | Separate buyer and seller summaries on the dashboard |
| Orders | ✅ | `/orders`: purchases (cancel) and requests (accept/reject/complete) |
| Messaging | ✅ | Polls for new messages every 5 s |
| Notifications | ✅ | Bell with unread badge + Notifications tab |
| Wishlist | ✅ | Stored on the server for logged-in users |
| Seller profile | ✅ | `/sellers/<id>` |
| AI interface | ✅ | Floating assistant + description generator |
| Contact & help | ✅ | Contact form saves to the database; FAQ page |
| Admin dashboard | ✅ | Live stats, users, listings, reports (admins only) |
| Responsive design | ✅ | Tested at 390 px on 10 pages, no sideways scrolling |
| Loading, empty, success and error states | ✅ | Skeletons/spinners, empty states, toasts, inline errors |

## Backend & database
| Requirement | Status | Notes |
|---|---|---|
| Django project, separate apps | ✅ | accounts, products, orders, messaging, notifications, ai_features, core |
| PostgreSQL via environment variables | ✅ | `DATABASE_URL`; tests run on PostgreSQL |
| Users + one-to-one student profiles | ✅ | Reversible data migration moved existing details |
| Categories, products, product images | ✅ | 9 default categories via data migration |
| Many-to-many relationship | ✅ | Wishlist (`WishlistItem` join table) |
| Orders with transactions + concurrency safety | ✅ | Row locks, consistent lock order, partial unique constraints; stock can't go below zero |
| Listings with one or many units | ✅ | `Product.quantity`; orders for several units; stock returns on cancel |
| Search spelling correction + related items | ✅ | `products/search.py`; PostgreSQL `pg_trgm` similarity with a fallback |
| Messages | ✅ | Conversations, read status, privacy |
| Notifications table | ✅ | Order events + new messages |
| Constraints, indexes, timestamps, validation | ✅ | See [DATABASE.md](DATABASE.md#5-data-integrity) |
| ER diagram & schema documentation | ✅ | [DATABASE.md](DATABASE.md) |
| Backup / restore instructions | ✅ | `pg_dump`/`pg_restore` and `dumpdata`/`loaddata` |

## Authentication & security
| Requirement | Status | Notes |
|---|---|---|
| Register, login, logout, refresh, profile, change password | ✅ | JWT (simplejwt) with refresh rotation + blacklist |
| Role-based permissions | ✅ | Student / administrator |
| Email verification enforced for restricted features | ✅ | On by default (`REQUIRE_EMAIL_VERIFICATION=True`); real emails need SMTP settings, otherwise the link is printed in the server log |
| Object-level permissions | ✅ | Listings (seller), orders (buyer/seller), chats (participants), notifications (recipient) |
| Input & file-upload validation, image size limit | ✅ | Pillow verification, 5 MB, 5 per listing |
| Rate limiting | ✅ | Auth, messages, AI, contact |
| CORS, secrets in environment variables | ✅ | No secrets in code; `.env` ignored by Git |

## AI (Google Gemini)
| Requirement | Status | Notes |
|---|---|---|
| Description generator with review before publishing | ✅ | Tested with a mocked Gemini client |
| Key only on the server; error, timeout and rate-limit handling | ✅ | |
| Live check with a real Gemini key | ⏳ | Needs your `GEMINI_API_KEY`; see the deployment checklist |

## Testing
| Requirement | Status | Notes |
|---|---|---|
| Backend tests | ✅ | 193 passing |
| Frontend unit tests | ✅ | 36 passing |
| 10-step integration workflow | ✅ | API test + Playwright browser test, both passing |
| Responsive / navigation / forms in a browser | ✅ | 19 Playwright tests passing |

## Deployment & repository
| Requirement | Status | Notes |
|---|---|---|
| Production settings, WhiteNoise, Gunicorn, health check | ✅ | `check --deploy` clean except the optional HSTS preload |
| Render Blueprint (`render.yaml`) + build script | ✅ | |
| Vercel config (`vercel.json`) | ✅ | |
| **Backend deployed on Render** | ⏳ | Must be done from your Render account: [DEPLOYMENT.md](DEPLOYMENT.md) |
| **Frontend deployed on Vercel** | ⏳ | Must be done from your Vercel account |
| **App verified on the deployed URLs** | ⏳ | Use the post-deployment checklist |
| README, requirements.txt, .env.example, .gitignore | ✅ | |
| Project report with diagrams and screenshots | ✅ | [PROJECT_REPORT.md](PROJECT_REPORT.md) |

## Known limitations (by design for this project)
| Item | Status | Notes |
|---|---|---|
| Real-time chat (WebSockets) | ⚠️ | Polling works; Channels is listed as future scope |
| Online payments | ⚠️ | Out of scope; payment happens at campus pickup |
| Uploaded images on Render's free plan | ⚠️ | Needs the paid disk to survive redeploys |
