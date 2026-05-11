# InsightFlow — Full-Featured Blog Platform

A production-ready blog platform built with **FastAPI**, **Jinja2**, **TailwindCSS**, and **SQLAlchemy**.

## Features

### Core
- Blog posts with categories, tags, featured images, and reading time
- Threaded (nested) comments with moderation
- User authentication (email + password) with OTP verification
- Email verification via Gmail SMTP
- Role-based access: Admin, Author, Subscriber
- Dark mode toggle
- Responsive design (mobile-first)

### Content Management
- Rich media library with upload, browse, delete (magic-byte validation)
- Post series (group posts into ordered collections)
- Polls with voting and live results
- Contact form with message inbox
- Newsletter subscription

### Admin Panel
- Dashboard with site statistics
- Manage posts, users, comments, categories
- Message inbox (read/unread)
- Site settings

### User Features
- Profile page (display name, bio, avatar, timezone, language)
- Change password (invalidates all other sessions)
- Notifications (unread count via API, mark read)

### SEO
- Meta tags (Open Graph, Twitter Cards)
- JSON-LD schema markup (Article, Breadcrumb, Organization, Website)
- Auto-generated sitemap.xml
- robots.txt
- Canonical URLs
- security.txt

### Security
- CSP headers (backward-compatible with `'unsafe-inline'`)
- CSRF protection with origin/referer validation
- Rate limiting (global 60/min, auth 10/min, contact 5/min)
- JWT token blacklisting on logout / password change
- Account lockout after 5 failed logins in 15 minutes
- File upload validation via magic bytes (JPEG/PNG/GIF/PDF/WebP)
- Audit logging for sensitive actions
- Request body size limit (5MB)
- Email enumeration prevention
- Comment moderation (admin approval required)

### Production Ready
- Docker + docker-compose (PostgreSQL, Redis, nginx)
- Certbot / Let's Encrypt SSL
- Gunicorn + Uvicorn workers
- Environment-based configuration

## Quick Start (Development)

1. **Clone and enter the project:**
   ```bash
   cd insightflow
   ```

2. **Set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your settings (generate secrets, add SMTP credentials)
   ```

3. **Create virtual environment and install dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

5. **Open** http://localhost:8000

### Default Admin Credentials
- **Email:** admin@insightflow.com
- **Password:** AdminPass123!

## Production Deployment

1. **Update `.env` with production values** (or use `.env.production`)
2. **Set `APP_URL`** to your domain
3. **Generate secrets:** `python3 -c "import secrets; print(secrets.token_hex(32))"`
4. **Configure PostgreSQL** and update `DATABASE_URL`
5. **Set up SSL** via Certbot
6. **Run with Docker:**
   ```bash
   docker-compose up -d
   ```

## Project Structure

```
app/
├── main.py                  # FastAPI entry point
├── auth/                    # Authentication & security
│   ├── jwt_handler.py       # JWT token creation/validation
│   ├── dependencies.py      # FastAPI dependency injection
│   ├── security.py          # Password hashing
│   └── security_utils.py    # JTI blacklist, lockout, file validation
├── config/
│   ├── settings.py          # Environment configuration
│   └── database/
│       ├── connection.py    # DB engine & session
│       └── seed.py          # Initial data seeding
├── middleware/
│   └── security_middleware.py  # CSP, CSRF, rate limiting
├── models/                  # SQLAlchemy models
├── routes/                  # Route handlers
│   ├── auth_routes.py
│   ├── blog_routes.py
│   ├── admin_routes.py
│   ├── api_routes.py
│   ├── page_routes.py
│   ├── profile_routes.py
│   ├── media_routes.py
│   ├── poll_routes.py
│   ├── series_routes.py
│   ├── notification_routes.py
│   └── seo_routes.py
├── services/                # Business logic
├── seo/                     # SEO utilities
├── utils/                   # Helpers, validators, slugify
├── templates/               # Jinja2 templates
└── static/                  # CSS, JS, images
```

## Tech Stack

- **Backend:** FastAPI, SQLAlchemy, Alembic
- **Frontend:** Jinja2, TailwindCSS (CDN), Alpine.js
- **Auth:** JWT (python-jose), bcrypt, email-verification
- **Database:** SQLite (dev) / PostgreSQL (prod)
- **Cache:** Redis (optional)
- **Email:** SMTP (Gmail)
- **Deployment:** Docker, nginx, Gunicorn, Let's Encrypt

## License

MIT
