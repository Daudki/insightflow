# InsightFlow — Flask Blog Platform

InsightFlow is a production-ready Flask blog platform with secure auth, SEO optimization, and content management features.

## Features

### Core
- Blog posts with categories, tags, featured images, and reading time
- Threaded comments with admin moderation
- Email/password auth with OTP and verification flows
- Role-based access for Admin, Author, and Subscriber
- Dark mode and responsive, mobile-first UI

### Content Management
- Media upload with file validation
- Post series and ordered collections
- Polls with voting and live results
- Contact form inbox and newsletter subscriptions

### Admin Panel
- Dashboard analytics and site metrics
- Manage posts, users, comments, categories, and media
- Read/unread message inbox
- Site configuration controls

### User Experience
- Profile editing for display name, bio, avatar, timezone, language
- Password changes that invalidate existing sessions
- Notification APIs with unread counts

### SEO & Metadata
- Open Graph and Twitter Card meta tags
- JSON-LD schema support
- Auto-generated `sitemap.xml`
- `robots.txt` and canonical URLs

### Security
- CSP and CSRF protection
- Rate limits for global, auth, and contact endpoints
- JWT blacklisting on logout and password reset
- File upload validation for common media types
- Request body limits for safe input handling

### Production Ready
- Docker + docker-compose support
- PostgreSQL + Redis deployment options
- Gunicorn WSGI deployment
- Environment-based configuration

## Quick Start (Development)

1. **Clone and enter the project:**
   ```bash
   cd insightflow
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Copy configuration:**
   ```bash
   cp .env.example .env
   # Update .env with your settings and SMTP values
   ```

5. **Run the application:**
   ```bash
   python run.py
   ```

6. **Open** http://localhost:8000

### Optional local run
```bash
flask --app app.main:app run --host 0.0.0.0 --port 8000 --debug
```

### Default Admin Credentials
- **Email:** admin@insightflow.com
- **Password:** AdminPass123!

## Production Deployment

1. **Update `.env` for production** or use `.env.production`
2. **Set `APP_URL`** to your production domain
3. **Generate secrets:**
   ```bash
   python3 -c "import secrets; print(secrets.token_hex(32))"
   ```
4. **Configure PostgreSQL** and update `DATABASE_URL`
5. **Set up SSL** using Certbot or your provider
6. **Run with Docker:**
   ```bash
   docker-compose up -d
   ```

## Project Structure

```
app/
├── main.py                  # Flask entry point
├── flask_compat.py          # Blueprint/router shim for route modules
├── fastapi_shim.py          # Import aliases (route modules use APIRouter pattern)
├── auth/                    # Authentication & security
│   ├── jwt_handler.py       # JWT token creation/validation
│   ├── dependencies.py      # Auth dependencies (JWT / cookies)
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

- **Backend:** Flask, SQLAlchemy, Alembic
- **Frontend:** Jinja2, TailwindCSS (CDN), Alpine.js
- **Auth:** JWT (python-jose), bcrypt, email-verification
- **Database:** SQLite (dev) / PostgreSQL (prod)
- **Cache:** Redis (optional)
- **Email:** SMTP (Gmail)
- **Deployment:** Docker, nginx, Gunicorn (sync workers), Let's Encrypt

### MindLens (optional)

The `/mindlens` page uses the local `cognitive-mirror/` package. Train models before predict works:

```bash
cd cognitive-mirror && pip install -r requirements.txt && python -m ml.train
```

InsightFlow also lists `numpy`, `scikit-learn`, and `joblib` in `requirements.txt` for integrated inference.

## License

MIT
