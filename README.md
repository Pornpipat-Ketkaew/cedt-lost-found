# CEDT Lost & Found

[![CI](https://github.com/Pornpipat-Ketkaew/cedt-lost-found/actions/workflows/ci.yml/badge.svg)](https://github.com/Pornpipat-Ketkaew/cedt-lost-found/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Pornpipat-Ketkaew/cedt-lost-found)](https://github.com/Pornpipat-Ketkaew/cedt-lost-found/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A full-stack web app that helps students and TAs at **CEDT, Chulalongkorn University** return lost items to their owners.

Today, TAs post found items in Discord, where the messages get buried, can't be searched, and students have no way to report something they lost. This app gives everyone one searchable place, and a **safe way to prove an item is really yours** before it is handed over.

**Live site → https://cedt-lost-found.vercel.app** (hosted on free tiers: the server sleeps when idle, so the first load can take up to a minute)

![Home page](docs/screenshots/home.jpg)

## Features

- **Lost and found posts.** Report an item you found, or one you lost, with an optional photo. Reporting is a short step-by-step form with a "check your report" page before posting.
- **Search and filters.** Search by words (title, description, place), filter by lost/found and category. Filters live in the URL, so a search can be shared as a link.
- **Secret detail.** A finder can record one detail that only the real owner would know. It is never shown to anyone else, and the claimer must describe it.
- **Claims.** Say "this is mine" (or "I found it" on a lost post) with a message and a private proof photo. The poster approves or declines.
- **Privacy by default.** Contact details are only shared between the two people once a claim is approved. Proof photos are only visible to those two people.
- **Accounts.** Sign up with a university email, passwords stored as bcrypt hashes, login with signed JWT tokens.
- **Email verification.** A 6-digit code is emailed at sign-up (only its hash is stored; it expires after 15 minutes and stops working after 5 wrong tries). You need a verified email to post or claim.
- **Staff role.** TAs and office staff can close or remove any post. Staff rights need both a staff email in the settings **and** a verified email, so nobody can take a TA's role by signing up with their address first.
- **Brute-force protection.** Failed logins are limited per account and per IP address, and sign-ups per IP address ([OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)).
- **Security headers.** A Content Security Policy and other headers on the site and the API.
- **Safe photo uploads.** Every upload is checked, resized, and re-saved, which also strips hidden GPS data.
- **Works on phones.**
- **Plain, readable design.** A neutral interface where Chula pink only marks the main action, item status as small text labels, and grey placeholders while the list loads.
- **Privacy notice and "delete my account"** (PDPA).

| Owner reviewing a claim | Checking a report before posting | Phone |
| --- | --- | --- |
| ![Claim review](docs/screenshots/post-owner.jpg) | ![New post](docs/screenshots/new-post.jpg) | ![Phone](docs/screenshots/mobile.jpg) |

## Tech stack

| Part | Technology |
| --- | --- |
| Frontend | React 19, React Router, Vite, plain CSS |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy 2 |
| Database | PostgreSQL |
| Auth | bcrypt password hashing, JWT bearer tokens |
| Images | Pillow |
| Database changes | Alembic migrations, run automatically when the server starts |
| Tests and CI | pytest (50 tests, run on real PostgreSQL), Vitest + Testing Library, ESLint, GitHub Actions |
| Hosting (free tiers) | Render (API), Neon (PostgreSQL), Vercel (frontend) |

## How it fits together

```mermaid
flowchart LR
    Browser["React app<br/>(browser)"] -- "JSON over HTTP<br/>+ login token" --> API["FastAPI<br/>backend"]
    API -- "SQL via SQLAlchemy" --> DB[("PostgreSQL")]
```

The database has three main tables (plus a `photos` table that stores image bytes, so photos survive restarts on free hosting):

```mermaid
erDiagram
    USER ||--o{ POST : writes
    USER ||--o{ CLAIM : sends
    POST ||--o{ CLAIM : receives
    USER { int id string name string email string password_hash string role }
    POST { int id int user_id string type string title string secret_detail string status }
    CLAIM { int id int post_id int claimer_id string message string status }
```

## Run it on your computer

You need **Python 3.12+**, **Node.js 20+** and **PostgreSQL**. The backend commands are shown for Windows PowerShell and for macOS / Linux; the other commands are the same everywhere.

**1. Database.** In SQL Shell (psql): `CREATE DATABASE lostfound;`

**2. Backend** (first terminal)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
copy .env.example .env      # then put your PostgreSQL password in .env
python seed.py              # optional: demo data (with real photos), password for all accounts is password123
uvicorn main:app --reload
```

<details>
<summary>macOS / Linux</summary>

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env        # then put your PostgreSQL password in .env
python seed.py
uvicorn main:app --reload
```

</details>

The API runs at http://127.0.0.1:8000, with interactive docs at http://127.0.0.1:8000/docs.

**3. Frontend** (second terminal)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Demo login: `moo@student.chula.ac.th` / `password123`.

**4. Tests**

```powershell
cd backend
pytest

cd ../frontend
npm run lint
npm test
```

Backend tests use a temporary SQLite file by default. To run them on PostgreSQL like CI does, set `TEST_DATABASE_URL` to an empty test database first.

To try email verification locally, add `EMAIL_PROVIDER=console` to `backend/.env`: the code is printed in the backend terminal instead of being emailed.

## API overview

| Method | Path | Who | What it does |
| --- | --- | --- | --- |
| POST | `/auth/register` | anyone | Create an account, returns a token |
| POST | `/auth/login` | anyone | Log in, returns a token (limited after 10 failed tries in 15 minutes) |
| POST | `/auth/verify/send` | logged in | Email a new 6-digit code (once a minute) |
| POST | `/auth/verify` | logged in | Check the code and mark the email as verified |
| GET / PATCH / DELETE | `/auth/me` | logged in | Your profile, or delete your account and data |
| GET | `/posts` | anyone | Browse and search (`q`, `type`, `category`, `status`, `limit`, `offset`) |
| POST | `/posts` | verified | Create a post |
| GET | `/posts/{id}` | anyone | One post (secret detail only for its poster) |
| PATCH | `/posts/{id}` | poster | Edit |
| POST | `/posts/{id}/photo` | poster | Upload or replace the photo |
| PATCH | `/posts/{id}/returned` | poster, staff | Mark as returned |
| DELETE | `/posts/{id}` | poster, staff | Delete |
| POST | `/posts/{id}/claims` | verified | Send a claim |
| GET | `/posts/{id}/claims` | poster, staff | See claims with contact details |
| POST | `/claims/{id}/approve` | poster | Approve: closes the post and declines other claims |
| POST | `/claims/{id}/reject` | poster | Decline |
| POST / GET | `/claims/{id}/photo` | claimer / both people | Private proof photo |
| DELETE | `/claims/{id}` | claimer | Withdraw a pending claim |
| GET | `/me/posts`, `/me/claims` | logged in | Your posts and claims |
| GET | `/photos/posts/{name}` | anyone | A post photo |

## Project structure

```
backend/
  main.py        app setup: routers, CORS, photo folder
  config.py      settings from environment variables
  database.py    database connection
  models.py      tables: User, Post, Claim
  schemas.py     what the API accepts and returns
  security.py    passwords, tokens, roles, "who is calling?"
  ratelimit.py   limits on failed logins and sign-ups
  mailer.py      sends the verification code (Brevo, Resend or console)
  migrate.py     runs the Alembic migrations in migrations/versions
  storage.py     safe photo uploads (stored in the database)
  routers/       auth.py, posts.py, claims.py
  seed.py        demo data
  tests/         pytest tests (also checks the migrations match models.py)
frontend/src/
  api.js         every call to the backend
  auth.jsx       who is logged in
  pages/         Home, PostPage, PostForm, Dashboard, login and sign up
  components/    cards, badges, photo picker, ...
```

## Settings

Set these in `backend/.env` (see `.env.example`):

| Name | Default | Meaning |
| --- | --- | --- |
| `DATABASE_URL` | local `lostfound` database | PostgreSQL connection |
| `SECRET_KEY` | dev value | Signs login tokens. **Set a long random value in production.** |
| `STAFF_EMAILS` | none | Emails that get the staff role (once verified) |
| `ALLOWED_EMAIL_DOMAINS` | any | e.g. `student.chula.ac.th,chula.ac.th` |
| `CORS_ORIGINS` | `http://localhost:5173` | Where the frontend runs |
| `EMAIL_PROVIDER` | off | `brevo`, `resend`, or `console` (prints the code). Off means no verification emails and no staff rights. See [docs/email-setup.md](docs/email-setup.md) |
| `EMAIL_API_KEY`, `EMAIL_FROM` | none | Key and sender for the email service |

## Deploy

| Part | Service | Settings |
| --- | --- | --- |
| Database | [Neon](https://neon.tech) | Create a project, copy the connection string |
| API | [Render](https://render.com) Web Service | Root directory `backend`, build `pip install -r requirements.txt`, start `uvicorn main:app --host 0.0.0.0 --port $PORT`, health check `/health`. Env: `DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS`, `STAFF_EMAILS`, `ALLOWED_EMAIL_DOMAINS`, `EMAIL_PROVIDER`, `EMAIL_API_KEY`, `EMAIL_FROM`. Migrations run by themselves at start-up |
| Frontend | [Vercel](https://vercel.com) | Root directory `frontend`, env `VITE_API_URL` = the Render address |

`DATABASE_URL` can be pasted as given (`postgres://` or `postgresql://`); the app converts it.

## Roadmap

- [x] Email verification on sign up
- [x] Database migrations with Alembic
- [x] Rate limiting on login
- [ ] Email or Discord notifications when someone claims your item
- [ ] Log in with an httpOnly cookie instead of a token in localStorage (needs the API on the same site as the frontend, see [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html#local-storage))

See [docs/PLAN.md](docs/PLAN.md) for the original plan, user stories and data model, and [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

## Contributing

Ideas from students and TAs are very welcome in the [issues](https://github.com/Pornpipat-Ketkaew/cedt-lost-found/issues). Before opening a pull request, please read [CONTRIBUTING.md](CONTRIBUTING.md). Security problems: see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 Pornpipat Ketkaew
