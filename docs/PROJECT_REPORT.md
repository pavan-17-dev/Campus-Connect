# Campus Connect: Marketplace for Students
### Academic Project Report

| | |
|---|---|
| **Project title** | Campus Connect: Marketplace for Students |
| **Type** | Full-stack web application |
| **Frontend** | React.js (Vite), CSS, Bootstrap 5 |
| **Backend** | Python Django, Django REST Framework |
| **Database** | PostgreSQL |
| **Authentication** | Django authentication + JWT |
| **AI** | Google Gemini API |
| **Deployment** | Vercel (frontend), Render (backend + database) |
| **Repository** | GitHub, `pavan-17-dev/Campus-Connect` |

> Diagrams in this report are written in Mermaid and render automatically on GitHub. They describe the code as implemented in this repository. Screenshots are in [`docs/screenshots/`](screenshots).

## Contents
1. [Abstract](#1-abstract) · 2. [Introduction](#2-introduction) · 3. [Problem statement](#3-problem-statement) · 4. [Objectives](#4-objectives) · 5. [Existing system](#5-existing-system) · 6. [Proposed system](#6-proposed-system) · 7. [System requirements](#7-system-requirements) · 8. [Functional requirements](#8-functional-requirements) · 9. [Non-functional requirements](#9-non-functional-requirements) · 10. [Software architecture](#10-software-architecture) · 11. [Module descriptions](#11-module-descriptions) · 12. [ER diagram](#12-er-diagram) · 13. [DFD Level 0](#13-dfd-level-0-context-diagram) · 14. [DFD Level 1](#14-dfd-level-1) · 15. [Use-case diagram](#15-uml-use-case-diagram) · 16. [Class diagram](#16-uml-class-diagram) · 17. [Sequence diagrams](#17-sequence-diagrams) · 18. [Database design](#18-database-design) · 19. [API documentation](#19-api-documentation) · 20. [AI feature](#20-ai-feature-explanation) · 21. [Testing and test cases](#21-testing-and-test-cases) · 22. [Screenshots](#22-screenshots) · 23. [Deployment](#23-deployment-details) · 24. [Limitations](#24-limitations) · 25. [Future scope](#25-future-scope) · 26. [Conclusion](#26-conclusion) · 27. [References](#27-references)

---

## 1. Abstract

Every semester, college students spend large sums on textbooks, calculators, lab coats, drawing kits and hostel items. Meanwhile seniors own the same things, which they no longer need. Generic resale platforms are not built for this: buyers can't tell whether a seller is a fellow student, and meeting strangers off campus is inconvenient and unsafe.

**Campus Connect** is a web marketplace limited to verified college students. Students register with their college email, list items with photos, search and filter listings, chat privately with sellers, and send a "request to buy". The seller accepts the request, both meet at a public spot on campus, and the seller marks the sale complete. Every step generates an in-app notification.

A Google Gemini integration helps sellers write clear product descriptions and answers shoppers' questions in a chat assistant. The API key never leaves the server.

The system uses a React single-page application and a Django REST Framework API backed by PostgreSQL. It is secured with JWT authentication, role- and object-level permissions, rate limiting and server-side validation. It is covered by 256 automated tests, including the complete buyer–seller workflow in a real browser.

---

## 2. Introduction

Online marketplaces have changed how people buy and sell used goods, but campus communities have specific needs:

- **Trust:** students want to deal with other students from their own college.
- **Locality:** a pickup at the library or canteen is faster than shipping.
- **Student-specific items:** textbooks for a particular syllabus, exam-approved calculators, lab coats, drawing instruments, hostel essentials.
- **Affordability:** second-hand items at 40–60% of the original price make a real difference to a student budget.

Campus Connect brings these together in one platform. This report covers its requirements, design, implementation, testing and deployment.

---

## 3. Problem statement

Students currently trade used items through WhatsApp groups, notice boards and general resale apps. These channels have clear problems:

1. **No identity verification:** anyone can post, so scams and fake listings are common.
2. **No structure:** posts get lost in chat history; there is no search, category, price filter or "sold" status.
3. **No transaction tracking:** buyer and seller have no shared record of who agreed to buy what.
4. **Privacy risk:** phone numbers are shared publicly to arrange deals.
5. **Poor listings:** sellers struggle to write clear descriptions, so buyers have to ask the same questions repeatedly.

**Problem:** design and build a secure, campus-focused marketplace that verifies students, organises listings, supports private communication and order tracking, and helps students write better listings.

---

## 4. Objectives

1. Allow only students with a college email to register, and require them to confirm it through an emailed link before trading.
2. Let students list items with photos, price, condition, category and pickup location, and edit, mark as sold or delete them.
3. Provide forgiving search (spelling correction, suggestions and similar items), category, price, condition and availability filters, and sorting by price and date.
4. Provide private buyer–seller messaging without exposing phone numbers or emails.
5. Implement an order workflow (request → accept/reject → complete/cancel) that can never sell one item twice.
6. Notify users about order updates and new messages.
7. Use Google Gemini to generate product descriptions and answer marketplace questions, without exposing the API key.
8. Provide administrators with a dashboard and the Django admin for moderation.
9. Make the UI responsive across phones, tablets and desktops.
10. Deploy the system on Vercel and Render with PostgreSQL, with automated tests.

---

## 5. Existing system

| Channel | How it works | Drawbacks |
|---|---|---|
| WhatsApp / Telegram groups | Photo + text posted to a class or hostel group | No search or filters, posts scroll away, phone numbers exposed, no "sold" status |
| Notice boards | Printed notes on campus boards | Limited reach, outdated notes, no photos |
| OLX / Facebook Marketplace / Quikr | Public listings for everyone in the city | Not student-verified, items unrelated to campus life, meeting strangers off campus |
| Word of mouth | Asking seniors directly | Only works if you already know the right person |

None of these verify that the other person is a student, track an agreed sale, or help write a good listing.

---

## 6. Proposed system

Campus Connect is a dedicated, student-only marketplace:

- **Verified community:** college-email registration, email-link verification that is required before selling, buying or messaging (`REQUIRE_EMAIL_VERIFICATION`, on by default), and student/administrator roles.
- **Structured listings:** 9 categories, 4 conditions, up to 5 photos, a quantity of 1–100 units per listing, availability status (available / reserved / sold), and pickup location.
- **Discovery:** keyword search with suggestions while typing, automatic spelling correction ("calculater" → "calculator") and similar items when nothing matches; filters for category, price, condition and availability; sorting; pagination; featured, related and personalised listings; seller profile pages.
- **Private messaging:** conversations linked to a product; contact details are never shown.
- **Order workflow:** request to buy a number of units → seller accepts (units taken from stock; the listing is reserved when none are left) → campus pickup → seller marks completed (sold when every unit is gone). Database transactions and row locks prevent selling more units than exist.
- **Notifications:** a bell icon with unread count for every order event and new message.
- **Wishlist** saved on the server, so it is available on any device.
- **AI assistance:** "Write with AI" drafts a description that the student reviews before publishing; a floating assistant recommends real listings and answers questions.
- **Administration:** a React admin dashboard (statistics, users, listings, reports) and the Django admin for full data management.

**Advantages over the existing system:** trust (verified students only), safety (no phone numbers, campus meeting points), efficiency (search and filters), accountability (order history and notifications), and better listings (AI writing help).

---

## 7. System requirements

### Hardware (development / demonstration)
| Component | Minimum |
|---|---|
| Processor | Dual-core 2 GHz |
| RAM | 4 GB (8 GB recommended) |
| Storage | 2 GB free |
| Network | Internet connection (Gemini API, package installation, deployment) |

### Software
| Software | Version |
|---|---|
| Operating system | Windows 10/11, macOS or Linux |
| Python | 3.12 or newer |
| Node.js / npm | Node 18+ |
| PostgreSQL | 14 or newer |
| Git | any recent version |
| Browser | Chrome, Edge, Firefox or Safari (current) |
| Editor | VS Code (recommended) |

### Main libraries
**Backend:** Django 5.2 LTS, Django REST Framework 3.16, djangorestframework-simplejwt 5.5, django-filter, django-cors-headers, drf-spectacular, psycopg 3, Pillow, google-genai, Gunicorn, WhiteNoise.
**Frontend:** React 18, React Router 6, Axios, Bootstrap 5, Bootstrap Icons, Vite 5. **Testing:** Django test runner, Vitest, React Testing Library, Playwright.

### Users of the system
Students (who act as buyers and sellers), administrators, and visitors (browse only).

---

## 8. Functional requirements

| ID | Requirement | Implemented in |
|---|---|---|
| FR1 | Students register with name, college email, college, student ID and password | `accounts` · Register page |
| FR2 | Only academic email domains are accepted (configurable) | `accounts/validators.py` |
| FR3 | A verification link is emailed; only verified students can sell, buy and message (on by default, configurable) | `accounts` · `IsVerifiedStudent` · VerifyEmailBanner |
| FR4 | Login with email and password; JWT access + refresh tokens; logout blacklists the token | `accounts` · `api/axios.js` |
| FR5 | Students view and edit their profile (college, student ID, department, year, phone, photo, bio) and change their password | `/api/auth/profile/` · Dashboard |
| FR6 | Forgot password emails a reset link; the reset page sets a new password | `/api/auth/password-reset/` · ResetPassword page |
| FR7 | Students create listings with up to 5 photos and a quantity of 1–100 units | `products` · Sell page |
| FR8 | Sellers edit, change availability of, and delete only their own listings | `IsSellerOrReadOnly` · Edit page, My Listings |
| FR9 | Anyone can browse, search, filter and sort listings; search suggests titles while typing, corrects misspelt words and shows similar items when nothing matches | `ProductFilter` · `products/search.py` · SearchBar, Marketplace |
| FR10 | Product page shows photos, price in ₹, condition, category, seller, campus, date, related items | ProductDetails page |
| FR11 | Buyers save items to a wishlist that syncs across devices | `/api/wishlist/` |
| FR12 | Buyers contact sellers; only participants can read a conversation | `messaging` · Messages page |
| FR13 | Buyers request one or more units; they can't buy their own item, an unavailable item or more units than are in stock | `orders/services.py` |
| FR14 | Sellers accept or reject; buyers cancel; sellers mark completed | `orders` · Dashboard → My Orders |
| FR15 | Both parties see order history | `/orders/my-orders/`, `/orders/seller-orders/` |
| FR16 | Users get notifications for order events and new messages | `notifications` · bell icon |
| FR17 | AI generates a product description from title, category, condition and notes; the student edits it before publishing | `/api/ai/generate-description/` |
| FR18 | AI assistant recommends real listings and answers marketplace questions | `/api/ai/assistant/` |
| FR19 | Students report suspicious listings; admins review them | `/products/<id>/report/` · Admin |
| FR20 | Admins see statistics and can suspend users and remove listings | `/api/admin/*` · Admin dashboard, Django admin |
| FR21 | Visitors can send a message through the Contact page | `/api/contact/` |

---

## 9. Non-functional requirements

| Category | Requirement | How it is met |
|---|---|---|
| Security | Passwords never stored in plain text | Django PBKDF2 hashing + password validators |
| Security | Only authorised users change data | JWT, role permission (`IsAdminRole`), object permissions (seller/buyer/participant) |
| Security | Private data protected | Public seller data excludes email, phone and student ID; other users' orders/chats return 404 |
| Security | Abuse prevented | Rate limits on login/registration (10/min), messages (30/min), AI (10/min, 100/day), contact (5/hour) |
| Security | Secrets protected | All keys in environment variables; Gemini key only on the server |
| Security | Uploads safe | Pillow verifies real images, 5 MB limit, JPEG/PNG/WEBP only |
| Reliability | No double-selling | Transactions + `SELECT … FOR UPDATE` + partial unique constraints |
| Usability | Responsive | Bootstrap grid + custom breakpoints; tested at 390 px with no sideways scrolling |
| Usability | Clear feedback | Loading spinners/skeletons, empty states, toasts, inline field errors from the server |
| Performance | Fast lists | Pagination (12/page), database indexes, `select_related`/`prefetch_related` |
| Maintainability | Organised code | Separate Django apps; React components, pages and services; service layer for business rules |
| Portability | Runs anywhere | Environment-based settings; same code locally and on Render |
| Testability | Automated tests | 204 backend + 44 frontend unit + 19 browser tests |

---

## 10. Software architecture

Campus Connect uses a **three-tier client–server architecture**:

```mermaid
flowchart LR
    subgraph Browser["Student's browser"]
        SPA["React single-page app<br/>(components · pages · services)"]
    end
    subgraph Vercel["Vercel"]
        Static["Built HTML / JS / CSS"]
    end
    subgraph Render["Render"]
        API["Gunicorn → Django + DRF<br/>accounts · products · orders<br/>messaging · notifications · ai_features"]
        DB[("PostgreSQL")]
        Disk[/"Persistent disk<br/>uploaded images"/]
    end
    Gemini["Google Gemini API"]
    Mail["SMTP email server"]

    SPA -- "loads app" --> Static
    SPA -- "HTTPS + JSON<br/>Authorization: Bearer JWT" --> API
    API -- "Django ORM" --> DB
    API -- "media files" --> Disk
    API -- "server-side API key" --> Gemini
    API -- "verification / reset emails" --> Mail
```

**Request flow:**
1. The React app calls a service function (for example `productService.getProducts`).
2. Axios adds the JWT access token and sends the request to Django.
3. Django REST Framework authenticates the token, checks permissions and throttles, and validates the input with a serializer.
4. The view, or a service module for business rules, uses the ORM to read and write PostgreSQL inside a transaction.
5. The response is JSON in snake_case; `api/normalize.js` converts it into the shape the components use.
6. If an access token has expired, Axios refreshes it once using the refresh token and retries the request.

**Backend layers:** URLs → views/viewsets → permissions and throttles → serializers (validation) → services (`orders/services.py`, `messaging/services.py`, `notifications/services.py`, `ai_features/gemini.py`) → models → PostgreSQL.

---

## 11. Module descriptions

| Module | Backend app | Frontend | Responsibilities |
|---|---|---|---|
| **Accounts** | `accounts` | Login, Register, ForgotPassword, ResetPassword, VerifyEmail, Dashboard (profile) | Custom `User` with email login and roles; one-to-one `StudentProfile`; registration with college-email check; JWT login/logout/refresh; email verification; profile and password management; admin user management |
| **Products** | `products` | Home, Marketplace, Categories, ProductDetails, Sell, EditProduct, SellerProfile, Wishlist | Categories (seeded by migration), listings with stock quantity, multiple images, filters/search/sort with spelling correction and similar-item fallback, availability, featured/related/recommended, seller pages, wishlist (M2M), reports |
| **Orders** | `orders` | ProductDetails (Request to Buy), Dashboard → My Orders | Order lifecycle for one or many units with transactional, concurrency-safe stock and state changes; buyer and seller histories |
| **Messaging** | `messaging` | Messages, ChatWindow | Private conversations per user pair (and product); messages with read status; polling for new messages; unread counts |
| **Notifications** | `notifications` | NotificationBell, Dashboard → Notifications | Stored notifications for order events and messages; unread count; mark read; delete |
| **AI features** | `ai_features` | ProductForm ("Write with AI"), AIAssistant | Gemini wrapper with timeouts and error mapping; description generator; shopping assistant grounded in real listings; rate limits |
| **Core** | `core` | Contact page, Hero stats, Admin dashboard | Error format, pagination, image validation, health check, public stats, contact messages, admin statistics |
| **Administration** | Django admin + `/api/admin/*` | Admin page | Statistics, user activation/suspension, listing removal, report moderation |

---

## 12. ER diagram

```mermaid
erDiagram
    USER ||--|| STUDENT_PROFILE : "has"
    USER ||--o{ PRODUCT : "lists"
    CATEGORY ||--o{ PRODUCT : "contains"
    PRODUCT ||--o{ PRODUCT_IMAGE : "has"
    USER ||--o{ WISHLIST_ITEM : "saves"
    PRODUCT ||--o{ WISHLIST_ITEM : "saved in"
    USER ||--o{ ORDER : "buys"
    USER ||--o{ ORDER : "sells"
    PRODUCT |o--o{ ORDER : "ordered in"
    USER ||--o{ CONVERSATION : "participates"
    PRODUCT |o--o{ CONVERSATION : "about"
    CONVERSATION ||--o{ MESSAGE : "contains"
    USER ||--o{ MESSAGE : "sends/receives"
    USER ||--o{ NOTIFICATION : "receives"
    ORDER |o--o{ NOTIFICATION : "triggers"
    CONVERSATION |o--o{ NOTIFICATION : "triggers"
    USER ||--o{ PRODUCT_REPORT : "files"
    PRODUCT ||--o{ PRODUCT_REPORT : "reported in"
    USER |o--o{ CONTACT_MESSAGE : "sends"
```

**Relationships**
- **User–StudentProfile (1:1):** login data and student details are kept separately; a profile is created automatically for every user.
- **User–Product (1:N):** a student can list many products; each product has exactly one seller.
- **Category–Product (1:N):** every product belongs to one category. Categories with products can't be deleted (PROTECT).
- **Product–ProductImage (1:N):** up to 5 photos per listing.
- **User–Product wishlist (M:N):** implemented with the `WishlistItem` join table.
- **Order:** links a buyer and a seller (both users) to a product. The product link is optional so order history survives if a listing is deleted.
- **Conversation–Message (1:N):** a conversation is between two users, optionally about one product.
- **Notification:** belongs to one recipient and may refer to an order or a conversation.

Attributes and keys for every table: [DATABASE.md § ER diagram](DATABASE.md#3-er-diagram).

---

## 13. DFD Level 0 (context diagram)

```mermaid
flowchart LR
    Student["Student<br/>(buyer / seller)"]
    Admin["Administrator"]
    Visitor["Visitor"]
    Gemini["Google Gemini API"]
    Email["Email service"]
    System(("0<br/>Campus Connect<br/>System"))

    Student -- "registration, login, listings, photos,<br/>searches, messages, orders, AI prompts" --> System
    System -- "listings, search results, chats,<br/>order status, notifications, AI drafts" --> Student
    Visitor -- "searches, contact form" --> System
    System -- "public listings, stats" --> Visitor
    Admin -- "moderation actions" --> System
    System -- "statistics, users, reports" --> Admin
    System -- "prompt + listing context" --> Gemini
    Gemini -- "generated text" --> System
    System -- "verification / reset emails" --> Email
    Email -- "email links" --> Student
```

---

## 14. DFD Level 1

```mermaid
flowchart TB
    Student["Student"]
    Admin["Administrator"]
    Gemini["Google Gemini API"]
    EmailSvc["Email service"]

    P1(("1.0<br/>Manage accounts"))
    P2(("2.0<br/>Manage listings"))
    P3(("3.0<br/>Search & browse"))
    P4(("4.0<br/>Process orders"))
    P5(("5.0<br/>Messaging"))
    P6(("6.0<br/>Notifications"))
    P7(("7.0<br/>AI assistance"))
    P8(("8.0<br/>Administration"))

    D1[("D1 Users & profiles")]
    D2[("D2 Products, images, categories")]
    D3[("D3 Orders")]
    D4[("D4 Conversations & messages")]
    D5[("D5 Notifications")]
    D6[("D6 Wishlist")]
    D7[("D7 Reports & contact messages")]

    Student -- "register / login / profile" --> P1
    P1 <--> D1
    P1 -- "verification / reset link" --> EmailSvc
    P1 -- "JWT tokens" --> Student

    Student -- "listing details + photos" --> P2
    P2 <--> D2
    Student -- "search, filters" --> P3
    D2 --> P3
    P3 -- "results" --> Student
    Student -- "save item" --> D6

    Student -- "request / accept / cancel / complete" --> P4
    P4 <--> D3
    P4 -- "reserve / sell item" --> D2
    P4 -- "order event" --> P6

    Student -- "message" --> P5
    P5 <--> D4
    P5 -- "new message event" --> P6
    P6 <--> D5
    P6 -- "bell + list" --> Student

    Student -- "title, category, condition, notes / question" --> P7
    D2 -- "candidate listings" --> P7
    P7 <--> Gemini
    P7 -- "description draft / reply" --> Student

    Student -- "report listing" --> D7
    Admin -- "suspend user, remove listing, resolve report" --> P8
    P8 <--> D1
    P8 <--> D2
    P8 <--> D7
    P8 -- "statistics" --> Admin
```

---

## 15. UML use-case diagram

```mermaid
flowchart LR
    Visitor(["👤 Visitor"])
    Student(["👤 Student"])
    Buyer(["👤 Buyer"])
    Seller(["👤 Seller"])
    Admin(["👤 Administrator"])
    Gemini(["⚙️ Google Gemini"])

    subgraph Public["Public"]
        U1([Browse & search listings])
        U2([View product & seller profile])
        U3([Register & verify email])
        U4([Ask AI assistant])
        U5([Send contact message])
    end
    subgraph Account["Account"]
        U6([Log in / log out])
        U7([Manage profile & password])
        U8([Manage wishlist])
        U9([View notifications])
        U10([Report a listing])
    end
    subgraph Buying["Buying"]
        U11([Contact seller / chat])
        U12([Request to buy])
        U13([Cancel order])
        U14([View purchase history])
    end
    subgraph Selling["Selling"]
        U15([List a product])
        U16([Generate description with AI])
        U17([Edit / mark sold / delete listing])
        U18([Accept or reject order])
        U19([Mark order completed])
        U20([View sales history])
    end
    subgraph Administration["Administration"]
        U21([Moderate users, listings & reports])
        U22([View statistics])
    end

    Visitor --- U1 & U2 & U3 & U4 & U5
    Student --- U6 & U7 & U8 & U9 & U10
    Buyer --- U11 & U12 & U13 & U14
    Seller --- U15 & U17 & U18 & U19 & U20
    Admin --- U21 & U22
    Buyer -. "is a" .-> Student
    Seller -. "is a" .-> Student
    U15 -. "«extend»" .-> U16
    U16 --- Gemini
    U4 --- Gemini
```

"Buyer" and "Seller" are roles of the same student account ("is a" = generalisation): any logged-in student can buy and sell, and also does everything a visitor can.

---

## 16. UML class diagram

```mermaid
classDiagram
    direction LR
    class User {
        +int id
        +str email
        +str username
        +str full_name
        +str role
        +bool is_email_verified
        +bool is_active
        +datetime date_joined
        +is_admin() bool
        +initials() str
        +college() str
    }
    class StudentProfile {
        +str college
        +str student_id
        +str department
        +int year_of_study
        +str phone
        +ImageField profile_picture
        +str bio
    }
    class Category {
        +str name
        +str slug
        +str description
        +str icon
    }
    class Product {
        +str title
        +str description
        +Decimal price
        +Decimal original_price
        +str condition
        +str status
        +int quantity
        +str location
        +str campus
        +bool is_featured
        +is_available() bool
    }
    class ProductImage {
        +ImageField image
        +datetime uploaded_at
    }
    class WishlistItem {
        +datetime created_at
    }
    class ProductReport {
        +str reason
        +str details
        +bool is_resolved
    }
    class Order {
        +str product_title
        +Decimal unit_price
        +int quantity
        +Decimal total_price
        +str status
        +str note
        +str meeting_point
        +is_active() bool
    }
    class Conversation {
        +datetime last_message_at
        +has_participant(user) bool
        +other_participant(user) User
    }
    class Message {
        +str content
        +bool is_read
        +datetime created_at
    }
    class Notification {
        +str type
        +str title
        +str message
        +str link
        +bool is_read
    }
    class OrderServices {
        <<module orders.services>>
        +place_order(buyer, product_id)
        +accept_order(order_id, user)
        +reject_order(order_id, user)
        +cancel_order(order_id, user)
        +complete_order(order_id, user)
    }
    class MessagingServices {
        <<module messaging.services>>
        +get_or_create_conversation(user, other, product)
        +send_message(conversation, sender, content)
        +mark_read(conversation, user)
    }
    class GeminiClient {
        <<module ai_features.gemini>>
        +generate(contents, system_instruction, ...) str
    }

    User "1" -- "1" StudentProfile
    User "1" -- "*" Product : seller
    Category "1" -- "*" Product
    Product "1" *-- "*" ProductImage
    User "*" -- "*" Product : wishlist
    WishlistItem .. User
    WishlistItem .. Product
    User "1" -- "*" Order : buyer
    User "1" -- "*" Order : seller
    Product "0..1" -- "*" Order
    Conversation "1" *-- "*" Message
    User "2" -- "*" Conversation : participants
    User "1" -- "*" Notification : recipient
    Product "1" -- "*" ProductReport
    OrderServices ..> Order : changes
    OrderServices ..> Product : reserves / sells
    OrderServices ..> Notification : creates
    MessagingServices ..> Message : creates
    MessagingServices ..> Notification : creates
```

---

## 17. Sequence diagrams

### 17.1 Request to buy → seller accepts

```mermaid
sequenceDiagram
    actor Buyer
    actor Seller
    participant UI as React app
    participant API as Django REST API
    participant SVC as orders.services
    participant DB as PostgreSQL

    Buyer->>UI: Click "Request to Buy"
    UI->>API: POST /api/orders/ {product, quantity} + JWT
    API->>API: Authenticate token, check permission
    API->>SVC: place_order(buyer, product_id, quantity)
    SVC->>DB: BEGIN, then SELECT product FOR UPDATE
    alt own product / not available / too many units / duplicate
        SVC-->>API: 403 / 409 error
        API-->>UI: {"detail": "..."}
        UI-->>Buyer: Error message
    else ok
        SVC->>DB: INSERT order (pending)
        SVC->>DB: INSERT notification for seller
        SVC->>DB: COMMIT
        API-->>UI: 201 order
        UI-->>Buyer: "Request sent"
    end

    Seller->>UI: Bell shows 1 new → open My Orders
    UI->>API: POST /api/orders/{id}/accept/
    API->>SVC: accept_order(order_id, seller)
    SVC->>DB: BEGIN, lock product row, then order row
    SVC->>DB: order → accepted, stock -= quantity
    SVC->>DB: stock 0 → product reserved
    SVC->>DB: pending orders asking for more than is left → rejected
    SVC->>DB: notifications to buyer(s), then COMMIT
    API-->>UI: 200 order (accepted)
    Note over Buyer,Seller: Meet at the campus pickup point, pay in person
    Seller->>UI: "Mark completed"
    UI->>API: POST /api/orders/{id}/complete/
    API->>SVC: complete_order → buyer notified; product sold once no units are left
```

### 17.2 AI product description

```mermaid
sequenceDiagram
    actor Seller
    participant Form as Sell form (React)
    participant API as /api/ai/generate-description/
    participant G as ai_features.gemini
    participant Gemini as Google Gemini API

    Seller->>Form: Type title, pick category & condition, jot notes
    Seller->>Form: Click "Write with AI"
    Form->>API: POST {title, category, condition, details} + JWT
    API->>API: Auth + verified student + rate limit (10/min, 100/day)
    API->>API: Validate input (lengths, no links / injection phrases)
    API->>G: generate(prompt, system instructions)
    G->>Gemini: generate_content (API key from server env, 20 s timeout)
    alt success
        Gemini-->>G: text
        G-->>API: description
        API-->>Form: {description, requires_review: true}
        Form-->>Seller: Draft placed in textarea + "Review and edit" notice
        Seller->>Form: Edit, then "Submit Listing"
    else 429 / timeout / outage / no key
        G-->>API: AIRateLimited / AITimeout / AIServiceUnavailable
        API-->>Form: 429 / 504 / 503 {"detail": friendly message}
        Form-->>Seller: "AI unavailable, please write it yourself"
    end
```

### 17.3 Login and automatic token refresh

```mermaid
sequenceDiagram
    actor Student
    participant UI as React (axios)
    participant API as Django API
    Student->>UI: Email + password
    UI->>API: POST /api/auth/login/
    API-->>UI: {access (30 min), refresh (7 days), user}
    UI->>UI: Store tokens (localStorage if "Remember me")
    UI->>API: GET /api/orders/ (Bearer access)
    API-->>UI: 401 token expired
    UI->>API: POST /api/auth/token/refresh/ {refresh}
    API-->>UI: new access + new refresh (old one blacklisted)
    UI->>API: retry GET /api/orders/
    API-->>UI: 200
```

---

## 18. Database design

The database has 12 application tables in PostgreSQL. Full details are in [**DATABASE.md**](DATABASE.md): configuration, every column with its type, keys, constraints, indexes, transactions, migrations, sample rows, and backup/restore.

| Table | Key columns |
|---|---|
| accounts_user | id PK, email UK, username UK, password (hash), full_name, role, is_email_verified, is_active, date_joined |
| accounts_studentprofile | id PK, user_id FK UK, college, student_id (unique if set), department, year_of_study, phone, profile_picture, bio |
| products_category | id PK, name UK, slug UK, description, icon, image |
| products_product | id PK, title, description, price (>0), original_price, quantity (0–100), category_id FK, seller_id FK, condition, status, location, campus, is_featured, created_at, updated_at |
| products_productimage | id PK, product_id FK, image, uploaded_at |
| products_wishlistitem | id PK, user_id FK, product_id FK, UNIQUE(user, product) |
| products_productreport | id PK, product_id FK, reporter_id FK, reason, details, is_resolved |
| orders_order | id PK, buyer_id FK, seller_id FK, product_id FK (nullable), product_title, unit_price, quantity, total_price, status, note, meeting_point |
| messaging_conversation | id PK, participant_one_id FK, participant_two_id FK, product_id FK (nullable), last_message_at |
| messaging_message | id PK, conversation_id FK, sender_id FK, receiver_id FK, product_id FK, content, is_read, created_at |
| notifications_notification | id PK, recipient_id FK, actor_id FK, type, title, message, link, order_id FK, conversation_id FK, is_read |
| core_contactmessage | id PK, name, email, subject, message, user_id FK (nullable), is_resolved |

**Normalisation:** student details are separated from login data (1:1); categories are a separate table referenced by key; the wishlist uses a join table; images are a child table. Each fact is stored once. The one deliberate duplication is the `product_title`/`unit_price` snapshot on orders, which keeps receipts correct even if a listing is later edited or deleted.

---

## 19. API documentation

The REST API has **56 endpoints (67 operations)** under `/api/`. Interactive documentation is generated from the code:
- **Swagger UI:** `/api/docs/` · **ReDoc:** `/api/redoc/` · **OpenAPI schema:** `/api/schema/`
- Full reference with request/response examples: [backend/README.md → API reference](../backend/README.md#api-reference)

| Group | Main endpoints |
|---|---|
| Auth | `POST /auth/register/`, `/auth/login/`, `/auth/logout/`, `/auth/token/refresh/`, `GET/PATCH /auth/profile/`, `POST /auth/change-password/`, `/auth/password-reset/` (+ `/confirm/`), `/auth/verify-email/` (+ `/resend/`) |
| Categories | `GET /categories/`, `/categories/<slug>/`, `/categories/<slug>/products/` |
| Products | `GET/POST /products/` (search results include `search.corrected_query` and `related_results`), `GET /products/suggestions/?q=`, `GET/PUT/PATCH/DELETE /products/<id>/`, `/products/my-products/`, `/products/featured/`, `/products/<id>/related/`, `POST /products/<id>/images/`, `DELETE /products/<id>/images/<image_id>/`, `PATCH /products/<id>/status/`, `POST /products/<id>/report/` |
| Sellers | `GET /sellers/<id>/`, `/sellers/<id>/products/` |
| Wishlist | `GET/POST /wishlist/`, `DELETE /wishlist/<product_id>/` |
| Recommendations | `GET /recommendations/?categories=…` |
| Orders | `GET/POST /orders/` (`{product, quantity}`), `/orders/my-orders/`, `/orders/seller-orders/`, `/orders/<id>/`, `POST /orders/<id>/accept|reject|cancel|complete/` |
| Messages | `POST /messages/`, `GET/POST /messages/conversations/`, `GET/POST /messages/<id>/`, `POST /messages/<id>/read/`, `GET /messages/unread-count/` |
| Notifications | `GET /notifications/`, `/notifications/unread-count/`, `POST /notifications/<id>/read/`, `/notifications/read-all/`, `DELETE /notifications/<id>/` |
| AI | `POST /ai/generate-description/`, `POST /ai/assistant/` |
| Public | `GET /stats/`, `POST /contact/`, `GET /health/` |
| Admin | `GET /admin/stats/`, `GET /auth/users/`, `PATCH /auth/users/<id>/`, `GET/PATCH /admin/reports/` |

**Conventions:** JSON in snake_case. Errors are always `{"detail": "…", "errors": {field: [...]}}`. Status codes: 200/201/204 success, 400 validation, 401 not logged in, 403 forbidden, 404 not found or not yours, 409 conflict, 429 rate limited, 503/504 AI unavailable.

---

## 20. AI feature explanation

### 20.1 Product description generator
**Problem:** students write one-line listings ("calculator for sale"), so buyers have to ask basic questions.

**How it works:**
1. On the Sell (or Edit) page, the student enters the title, category and condition, and can jot rough notes in the description box.
2. "Write with AI" sends these to `POST /api/ai/generate-description/`.
3. The backend checks the student is logged in (and verified, if required) and within the rate limit. It validates the input: lengths, a known category and condition, no links or "ignore previous instructions" style text.
4. `ai_features/gemini.py` calls Gemini (`gemini-3.8-flash` by default, configurable with `GEMINI_MODEL`; thinking level `low` for quick replies) with:
   - **System instructions:** write 70–140 words, honest, using only the facts given; no prices, contacts, links or emojis; mention campus pickup.
   - **User prompt:** the title, category, condition and the student's notes.
5. The draft is placed in the description box with a notice saying **"Review and edit it so it is accurate before you publish."** Nothing is saved until the student presses Submit, so AI text is never published automatically.

### 20.2 Shopping assistant
The floating "Ask AI" chat sends the question (and up to the last 10 turns) to `POST /api/ai/assistant/`. The backend first finds **real, available listings** that match the question by keyword, category and budget (e.g. "calculator under 1000"). It gives Gemini only those as context, and asks for structured JSON: `{reply, product_ids}`. Product IDs that weren't in the candidate list are thrown away, so the assistant can't invent listings. The matching products are shown as clickable cards.

### 20.3 Security and reliability
- `GEMINI_API_KEY` exists only in the backend environment. React never sees it, and `VITE_*` variables are documented as public.
- If the main model is overloaded, over quota or unavailable, backup models (`GEMINI_FALLBACK_MODELS`) are tried automatically, so a busy Gemini model doesn't break a demo.
- 20-second timeout; errors map to friendly messages: 429 "busy", 504 "took too long", 503 "unavailable/not configured", 502 "couldn't generate". The API key never appears in errors (tested).
- Limits: 10 requests/minute and 100/day per user (per IP for visitors).
- The AI features are tested with a mocked Gemini client (11 tests), so tests need no key and cost nothing.

> **Note:** the "AI-powered" recommendations on the home page rank listings using the student's chosen interests and order/chat history. They are a rule-based personalisation, not a call to Gemini. Gemini is used for the description generator and the assistant.

---

## 21. Testing and test cases

### 21.1 Test strategy
| Level | Tool | Count | What it covers |
|---|---|---|---|
| Backend unit/API | Django test runner + DRF `APITestCase` on PostgreSQL | **204** | Every endpoint, permissions, validation, database constraints, transactions, concurrency, stock quantities, search correction, email verification, AI error handling |
| Backend integration | `core/tests/test_workflow.py` | (included above) | The full 10-step workflow through the API with real JWT login |
| Frontend unit | Vitest + React Testing Library | **44** | Validation, formatting, API normalisers, error parsing, waiting for a sleeping server, fuzzy matching, LoginForm, ProductCard, FilterSidebar, SearchBar |
| End-to-end | Playwright (Chromium) | **19** | 10-step workflow through the real UI (with email verification), multi-unit orders, search correction, wishlist sync, editing, seller profile, contact, profile/password, email links, routes, admin access, phone layouts |

All 267 tests pass. How to run them: [TESTING.md](TESTING.md).

### 21.2 Representative test cases

| ID | Test case | Steps / input | Expected result | Result |
|---|---|---|---|---|
| TC01 | Register with college email | Valid name, `x@bmsce.ac.in`, strong password | 201, user created, password hashed, verification email sent | Pass |
| TC02 | Register with Gmail | `x@gmail.com` | 400 "Please use your college email" | Pass |
| TC03 | Weak / mismatched password | `12345678`; confirm differs | 400 with field errors | Pass |
| TC04 | Login | Correct email + password | 200 with access/refresh tokens | Pass |
| TC05 | Wrong password vs unknown email | Bad credentials | Same generic error (no account enumeration) | Pass |
| TC06 | Brute force | 4 logins with limit 3/min | 4th returns 429 "Too many attempts" | Pass |
| TC07 | Logout | POST refresh token, then refresh again | Refresh rejected (blacklisted) | Pass |
| TC08 | Verify email link | Open emailed link; open a forged link | Verified; forged link rejected | Pass |
| TC09 | Unverified student (verification required) | Try to sell, order, message | 403 "Please verify your college email" | Pass |
| TC10 | Create listing with photos | Multipart with 2 images | 201, seller = logged-in user, 2 image URLs | Pass |
| TC11 | Fake image upload | `.jpg` containing PHP text | 400 "Upload a valid image file" | Pass |
| TC12 | Invalid listing | Price 0, unknown category, short title | 400 with field errors | Pass |
| TC13 | Edit someone else's listing | PATCH as another student | 403 | Pass |
| TC14 | Delete listing with active order | DELETE while order pending | 400, listing kept | Pass |
| TC15 | Search and filters | `search=casio`, `category`, `min/max_price`, `condition`, `available` | Exactly the matching listings | Pass |
| TC16 | Sort | `ordering=price` / `-price` / default | Cheapest / dearest / newest first | Pass |
| TC17 | Buy own product | POST order for own listing | 403 "You cannot buy your own product" | Pass |
| TC18 | Duplicate order | Same buyer orders twice | 409 | Pass |
| TC19 | Accept order | Seller accepts the only unit | Order accepted, product reserved, others rejected | Pass |
| TC20 | Concurrent accepts | Two threads accept two orders for the last unit | Exactly one accepted, the other gets 409, no deadlock | Pass |
| TC21 | Cancel accepted order | Buyer cancels | Order cancelled, units back in stock, product available again | Pass |
| TC22 | Complete order | Seller completes | Buyer notified; product sold when no units are left | Pass |
| TC23 | Read someone else's order/chat | Third student requests it | 404 | Pass |
| TC24 | Spoof message sender | Body contains another `sender` | Message saved with the real sender | Pass |
| TC25 | Notifications | Place, accept, complete order; send messages | Correct recipient per event; unread messages collapse into one | Pass |
| TC26 | Wishlist | Add, list, re-add, remove | 201/200/204, no duplicates, private per user | Pass |
| TC27 | AI description | Valid input with mocked Gemini | Description returned, nothing saved | Pass |
| TC28 | AI errors | Gemini 429 / 500 / timeout / no key | 429 / 503 / 504 / 503 with friendly text, key not leaked | Pass |
| TC29 | AI input validation | Link or prompt-injection text in notes | 400, Gemini never called | Pass |
| TC30 | Transaction rollback | Crash while accepting an order | Order and product unchanged, no notification | Pass |
| TC31 | UI workflow (browser) | Register → sell → search → view → chat → order → accept → complete → histories | Every step succeeds in the browser | Pass |
| TC33 | Multi-unit listing | Listing with 3 units; buyers order 2 and 1, seller accepts both | Total = price × units; stock 3 → 1 → 0, then reserved | Pass |
| TC34 | Order more than stock | Order 3 of a 2-unit listing; accept a 2-unit order when 1 is left | 400 / 409 "Only 1 unit is available" | Pass |
| TC35 | Spelling correction | `search=calculater` | Casio calculator returned, `corrected_query` = "calculator" | Pass |
| TC36 | No matches | `search=grewal maths`, `search=xyzqw` | Empty results with similar items / popular items | Pass |
| TC37 | Verification required by default | New student tries to sell before and after opening the emailed link | 403, then 201 | Pass |
| TC32 | Responsive layout | Home, marketplace, product, login, register, contact, dashboard, orders, messages, sell at 390 px | No horizontal scrolling | Pass |

### 21.3 Defects found by testing and fixed
| Defect | Found by | Fix |
|---|---|---|
| Deadlock when two orders for one item were accepted at once | Concurrency test | Lock the product row before the order row, always in the same order |
| Users created outside registration had an empty username | Demo data command | Username generated in `User.save()` |
| Forged verification link accepted for already-verified accounts | Browser test | Always check the signed token first |
| Marketplace search row 57 px wider than a phone screen | Browser layout test | Allow the search box to shrink (`min-width: 0`) |
| Menus couldn't be closed with Escape | Browser test | Escape closes the profile menu and notifications |
| A seller editing an old copy of a listing could undo a stock change made by an accept | Unit test | Lock the listing while saving and keep the current stock and status |

---

## 22. Screenshots

Product photos in these screenshots are the generated demo images from `seed_demo_data`. The hero picture shows its fallback placeholder because image hosting was blocked in the screenshot environment.

| | |
|---|---|
| **Home page** ![Home](screenshots/01-home.jpg) | **Marketplace with filters** ![Marketplace](screenshots/02-marketplace.jpg) |
| **Product details** ![Product details](screenshots/03-product-details.jpg) | **Login** ![Login](screenshots/04-login.jpg) |
| **Registration validation** ![Register](screenshots/05-register-validation.jpg) | **Student dashboard (buyer & seller)** ![Dashboard](screenshots/06-dashboard.jpg) |
| **Sell an item with "Write with AI"** ![Sell](screenshots/07-sell-product.jpg) | **Messages** ![Messages](screenshots/08-messages.jpg) |
| **Wishlist** ![Wishlist](screenshots/09-wishlist.jpg) | **AI assistant** ![AI assistant](screenshots/10-ai-assistant.jpg) |
| **Seller: order requests** ![Seller orders](screenshots/11-seller-orders.jpg) | **Notifications** ![Notifications](screenshots/12-notifications.jpg) |
| **My Listings (edit / status / delete)** ![My listings](screenshots/13-my-listings.jpg) | **Public seller profile** ![Seller profile](screenshots/14-seller-profile.jpg) |
| **Admin dashboard** ![Admin](screenshots/15-admin-dashboard.jpg) | **Django admin** ![Django admin](screenshots/16-django-admin.jpg) |
| **Mobile: home** ![Mobile home](screenshots/17-mobile-home.jpg) | **Mobile: marketplace** ![Mobile marketplace](screenshots/18-mobile-marketplace.jpg) |

---

## 23. Deployment details

| Part | Platform | How |
|---|---|---|
| Frontend | **Vercel** | Root directory `frontend`, framework Vite, env `VITE_API_BASE_URL=https://<api>.onrender.com/api`; `vercel.json` rewrites all routes to `index.html` |
| Backend | **Render** web service (free plan) | Blueprint `render.yaml`: build `./build.sh` (install, collectstatic, migrate, admin account, demo data), start `gunicorn config.wsgi`, health check `/api/health/` |
| Database | **Render PostgreSQL** | Created by the Blueprint; URL passed as `DATABASE_URL` |
| Images | Service filesystem (free plan) | Demo listing photos are kept with the code in `backend/demo_photos/` and copied in on each deploy, so they survive restarts; a paid plan adds a persistent disk at `/var/data` (`MEDIA_ROOT=/var/data/media`) so uploads survive redeploys |
| Static files | WhiteNoise | Compressed, cache-busted admin/DRF assets |
| Secrets | Render environment | `SECRET_KEY` (generated), `ADMIN_EMAIL`/`ADMIN_PASSWORD`, `GEMINI_API_KEY`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_URL`, SMTP settings |

Production settings: `DEBUG=False`, HTTPS redirect, secure cookies, HSTS, `X-Frame-Options: DENY`, restricted CORS. `python manage.py check --deploy` passes (except the optional HSTS-preload opt-in).

Step-by-step instructions and a post-deployment checklist: [DEPLOYMENT.md](DEPLOYMENT.md).

| Deployed URL | |
|---|---|
| Frontend | `https://________________.vercel.app` *(fill in after deploying)* |
| Backend API | `https://________________.onrender.com/api/` |
| API docs | `https://________________.onrender.com/api/docs/` |

---

## 24. Limitations

1. **No online payment:** payment happens in person at pickup (by design for this project).
2. **Messages update by polling** every 5 seconds (notifications every 30 s), not instantly via WebSockets.
3. **Email needs SMTP in production:** without SMTP settings, verification/reset emails only appear in the server log. The live site needs a mail account (for example a Gmail app password), or an admin must verify students by hand.
4. **Stock is a simple count:** a listing has one price and one condition for all its units; there are no variants such as sizes or colours.
5. **Image storage on Render** needs a paid instance for a persistent disk; on the free tier, photos uploaded through the website are lost when the server restarts or redeploys (demo listing photos are kept with the code, so they stay).
6. **Search** corrects spelling only against words that appear in listing titles and categories, and results are not ranked by relevance.
7. **Recommendations** are rule-based (interests + history), not machine-learned.
8. **AI output can be wrong**, and students must review it; Gemini usage also depends on the API quota.
9. **No seller ratings or reviews** yet.
10. **Free hosting cold starts:** a Render free web service sleeps when idle, so the first request can take ~30 seconds.

---

## 25. Future scope

- **Real-time chat and notifications** with Django Channels (WebSockets); the messaging service layer is already separate from the views.
- **UPI / Razorpay payments** with escrow released when the buyer confirms pickup.
- **Seller ratings and reviews** after completed orders.
- **Ranked full-text search** with PostgreSQL `SearchVector`, and synonyms ("specs" → "spectacles").
- **AI image analysis:** Gemini suggests category/condition from photos and flags inappropriate images.
- **Gemini-based recommendations and price suggestions** based on similar sold items.
- **Mobile app** (React Native) and push notifications.
- **Multi-campus admin**, with campus-specific moderators and analytics.
- **Exchange/barter listings** and "wanted" requests.

---

## 26. Conclusion

Campus Connect meets its objectives. It provides a secure, verified, campus-only marketplace where students can list, discover, discuss and complete second-hand sales.

The React frontend gives a responsive, consistent experience across devices. The Django REST backend enforces every rule on the server: authentication, ownership, valid order transitions, private messaging and input validation. PostgreSQL constraints and row-level locking guarantee that an item can never be sold twice, even under simultaneous requests. The Google Gemini integration adds practical AI help (better listings and a shopping assistant) while keeping the API key secure and every AI output under the student's control.

A test suite of 267 automated tests, including the complete buyer–seller workflow in a real browser, verifies the system and found and fixed real defects during development. The project is organised for GitHub submission and ready to deploy on Vercel and Render.

---

## 27. References

1. Django documentation: https://docs.djangoproject.com/en/5.2/
2. Django REST Framework: https://www.django-rest-framework.org/
3. Simple JWT: https://django-rest-framework-simplejwt.readthedocs.io/
4. PostgreSQL documentation: https://www.postgresql.org/docs/
5. React documentation: https://react.dev/
6. Vite: https://vitejs.dev/ · Bootstrap 5: https://getbootstrap.com/
7. Google Gen AI SDK / Gemini API: https://ai.google.dev/gemini-api/docs
8. drf-spectacular: https://drf-spectacular.readthedocs.io/
9. Playwright: https://playwright.dev/ · Vitest: https://vitest.dev/
10. Render documentation: https://render.com/docs · Vercel documentation: https://vercel.com/docs
