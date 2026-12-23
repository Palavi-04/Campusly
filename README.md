# Campusly – College Event & Club Management System

A web application built with **Python, Django, SQLite, HTML, CSS, JavaScript and Bootstrap 5** that automates
event registration, QR-code attendance, club management, notifications and reports for a college.
It implements the SRS of the SE mini-project (Roles: Student, Club Leader, Administrator).

## Features
| Area | What it does |
|------|--------------|
| Authentication | Register / login with email, password reset by email, role-based access control, 30-minute inactivity logout |
| Events | Create, edit, delete (with confirmation), search by name/venue/club, filter by date and category, upcoming/past |
| Registration | One registration per student, deadline and seat limit enforced, cancel and re-register, confirmation email with QR code |
| QR attendance | Unique QR per registration; organizer scans with the camera (or pastes the code); invalid, duplicate and wrong-event QR codes rejected |
| Clubs | Browse/search, membership requests, leader approve/reject, announcements emailed to members, admin approves new clubs |
| Feedback | 1–5 rating + comments, only after attendance, only once |
| Notifications | In-app notifications and email (with retry); reminder command for tomorrow's events |
| Dashboards & reports | Separate Student / Club Leader / Administrator dashboards, attendance and registration report, CSV export |
| Admin | Django admin for managing users, clubs, events and data |

## Repository structure
```
Campusly/
├── backend/            Django project (settings, apps, tests)
│   ├── campusly/       settings.py, urls.py, wsgi.py
│   ├── accounts/       users, login/register, dashboards, notifications
│   ├── clubs/          clubs, memberships, announcements
│   ├── events/         events, registrations, QR attendance, feedback, reports, management commands
│   └── manage.py
├── css/                style.css
├── js/                 main.js, scanner.js (QR scanner)
├── includes/           reusable template parts (navbar, footer, messages, form fields, event card, pagination)
├── src/                page templates (home, login, dashboards, events, clubs ...)
├── schema.sql          database schema
├── requirements.txt    runtime dependencies
├── requirements-dev.txt  + flake8, coverage
├── .github/workflows/ci-cd.yml   GitHub Actions CI/CD pipeline
├── Procfile, build.sh  deployment files
└── .env.example        configuration template
```

## Run locally
```bash
# 1. create and activate a virtual environment
python -m venv venv
venv\Scripts\activate           # Windows      (Linux/macOS: source venv/bin/activate)

# 2. install packages
pip install -r requirements.txt

# 3. configuration (optional for development)
copy .env.example .env          # Linux/macOS: cp .env.example .env

# 4. create the database and demo data
cd backend
python manage.py migrate
python manage.py seed_demo      # demo users, clubs and events

# 5. start the server
python manage.py runserver
```
Open http://127.0.0.1:8000/

| Role | Email | Password |
|------|-------|----------|
| Administrator | admin@campusly.edu | Admin@1234 |
| Club Leader | leader@campusly.edu | Leader@1234 |
| Student | student1@campusly.edu | Student@1234 |

To create your own administrator: `python manage.py createsuperuser`.
Emails are printed in the terminal until you set `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD` in `.env`.

## Try the main flow
1. Log in as the **student**, open **Events → Tech Fest 2026 → Register**. A QR code appears.
2. Log in as the **leader** (another browser or private window), open the event → **Attendance & scanner**.
   Paste the QR text (the token) or scan the QR with the camera. Attendance is marked once.
3. As the student, open the event again and click **Give feedback**.
4. As the **administrator**, open **Reports** to see registrations, attendance and ratings; download the CSV.

> Camera scanning needs HTTPS or `localhost`. Each QR code also shows its text code on the event page, so an organizer can paste it instead of scanning.

## Tests and quality
```bash
cd backend
python manage.py test                 # 50 automated tests
coverage run manage.py test && coverage report
flake8 . --config ../.flake8
```
The tests cover registration/login rules, password and participant-limit boundaries, duplicate and closed
registration, QR validation, duplicate attendance, feedback rules, club workflow, permissions and reports.

## CI/CD (GitHub Actions)
`.github/workflows/ci-cd.yml` builds, lints, checks migrations and runs the tests on every push and pull request,
packages a release artifact from `main`, and deploys after approval of the `production` environment.
Add the secret `DEPLOY_HOOK_URL` (for example the Render deploy hook) in *Settings → Secrets and variables → Actions*.

## Deploy (example: Render)
1. Push the repository to GitHub and create a **Web Service** on Render.
2. Build command: `./build.sh` &nbsp; Start command: `cd backend && gunicorn campusly.wsgi`
3. Environment variables: `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS=your-app.onrender.com`,
   `CSRF_TRUSTED_ORIGINS=https://your-app.onrender.com`, `DJANGO_PRODUCTION=1`, and the email settings.
4. SQLite is stored in a file; for real production use a persistent disk or switch `DATABASES` to PostgreSQL
   (no model code changes are needed).

## Scheduled reminders
Run once a day (cron / scheduler): `python manage.py send_reminders` – emails students about events starting tomorrow.

## Technology
Python 3.11+, Django 4.2–5.x, SQLite, Bootstrap 5, html5-qrcode (camera scanner), `qrcode` + Pillow (QR images), WhiteNoise, Gunicorn.
