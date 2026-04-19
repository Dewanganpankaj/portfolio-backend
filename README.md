# 🛠 Portfolio Backend — FastAPI + SQLAlchemy + SQLite/PostgreSQL

Full backend API for the developer portfolio. Handles contact form submissions with
email notifications, project CRUD, GitHub integration, and page analytics.

---

## 📁 Project Structure

```
portfolio-backend/
├── app/
│   ├── main.py                    # FastAPI app factory + middleware
│   ├── core/
│   │   └── config.py              # Settings from .env (pydantic-settings)
│   ├── db/
│   │   └── database.py            # Async SQLAlchemy engine + session
│   ├── models/
│   │   └── models.py              # ORM models (ContactMessage, Project, Skill, PageVisit)
│   ├── schemas/
│   │   └── schemas.py             # Pydantic request/response schemas
│   ├── services/
│   │   ├── email_service.py       # SMTP email: owner notification + visitor confirmation
│   │   └── github_service.py      # GitHub API proxy
│   └── api/routes/
│       ├── contact.py             # POST/GET /api/contact
│       ├── projects.py            # CRUD /api/projects
│       └── misc.py                # Skills, analytics, GitHub, health check
├── tests/
│   └── test_api.py                # pytest async tests
├── lib/
│   └── api.ts                     # ← COPY THIS to your Next.js project's /lib folder
├── components/
│   └── ContactSection.tsx         # ← REPLACE the one in your Next.js project
├── .env.example                   # Template for your .env file
├── requirements.txt
└── README.md
```

---

## ⚡ Quick Start

### Step 1 — Create virtual environment

```bash
cd portfolio-backend
python -m venv venv

# Activate (Mac/Linux)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate
```

### Step 2 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 3 — Configure environment

```bash
# Copy the example env file
cp .env.example .env

# Open .env and fill in:
#   OWNER_EMAIL      → your email (receives contact notifications)
#   MAIL_USERNAME    → your Gmail address
#   MAIL_PASSWORD    → your Gmail App Password (NOT your regular password)
#   GITHUB_USERNAME  → your GitHub username
#   GITHUB_TOKEN     → optional, increases rate limit from 60 to 5000/hr
nano .env        # or use VS Code / any editor
```

### Step 4 — Run the development server

```bash
uvicorn app.main:app --reload --port 8000
```

The API is now available at:
- **API root:** http://localhost:8000
- **Swagger docs:** http://localhost:8000/docs
- **ReDoc docs:** http://localhost:8000/redoc

---

## 📧 Gmail App Password Setup

1. Go to your Google Account → **Security**
2. Enable **2-Step Verification** (required)
3. Go to **App Passwords** (search for it)
4. Create a new App Password for "Mail"
5. Copy the 16-character password into `.env` as `MAIL_PASSWORD`

> ⚠️ Never use your regular Gmail password. App Passwords are safe and can be revoked.

---

## 🔌 Connect Frontend to Backend

### 1. Copy the API client

```bash
# From the portfolio-backend folder, copy lib/api.ts to your Next.js project
cp lib/api.ts ../portfolio/lib/api.ts
```

### 2. Copy the updated ContactSection

```bash
cp components/ContactSection.tsx ../portfolio/components/ContactSection.tsx
```

### 3. Set the backend URL in Next.js

In your portfolio folder, create `.env.local`:

```bash
# portfolio/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

For production (Vercel), set this as an environment variable in the Vercel dashboard:
```
NEXT_PUBLIC_API_URL=https://your-backend.onrender.com/api
```

---

## 📡 API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/health | Health check |
| POST | /api/contact/ | Submit contact form → saves to DB + sends 2 emails |
| GET | /api/contact/ | List all contact messages |
| PATCH | /api/contact/{id}/read | Mark message as read |
| GET | /api/projects/ | List all projects (filterable) |
| POST | /api/projects/ | Create a project |
| GET | /api/projects/{id} | Get single project |
| PATCH | /api/projects/{id} | Update a project |
| DELETE | /api/projects/{id} | Soft-delete a project |
| GET | /api/skills/ | List skills |
| POST | /api/skills/ | Add a skill |
| POST | /api/analytics/track | Track a page visit |
| GET | /api/analytics/summary | Get analytics summary |
| GET | /api/github/repos | Fetch GitHub repos |
| GET | /api/github/profile | Fetch GitHub profile |

---

## 🗄 Database

### Development (SQLite — default, zero config)
```
DATABASE_URL=sqlite+aiosqlite:///./portfolio.db
```
A `portfolio.db` file is created automatically on first run.

### Production (PostgreSQL — recommended)
```
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/portfolio_db
```

Tables are created automatically on startup. For production, use Alembic migrations:
```bash
alembic init alembic
# Then configure alembic.ini and run:
alembic revision --autogenerate -m "initial"
alembic upgrade head
```

---

## 🧪 Running Tests

```bash
pip install pytest pytest-asyncio httpx aiosqlite
pytest tests/ -v
```

---

## 🚀 Deploy to Render (free tier)

1. Push your `portfolio-backend` folder to GitHub
2. Go to [render.com](https://render.com) → New → Web Service
3. Connect your repo
4. Set:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add all your `.env` variables in Render's Environment tab
6. Set `ALLOWED_ORIGINS=https://your-portfolio.vercel.app`
7. Deploy!

---

## 🔐 Security Notes

- The contact list endpoint (`GET /api/contact`) is currently public.
  Add authentication (JWT or API key header) before going to production.
- Rate limiting is applied globally (200 req/hr) and can be tightened per route.
- All emails are sent asynchronously — email failure never causes API errors.
- CORS is locked to your `ALLOWED_ORIGINS` list only.
