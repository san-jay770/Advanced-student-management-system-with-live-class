# Advanced LMS with Live Classes

A Django-based Learning Management System supporting **Students**, **Instructors**, **Course Management**, **Duplicate-Safe Enrollment**, and **Role-Scoped Live Classes**.

## Tech Stack
- Python 3.13
- Django 6.1.4
- SQLite (default local database)
- HTML5, CSS3, Django Templates

## Features
- **Authentication & Roles**: Student and Instructor registration, login, logout, unique email validation, and profile role management.
- **Role-Based Dashboards**:
  - **Student Dashboard**: Enrolled courses and upcoming live classes for enrolled courses.
  - **Instructor Dashboard**: Owned courses (published and draft), enrollment counts, and scheduled live classes.
  - **Admin/Superuser Safe Handling**: Graceful account overview with quick access to Django Admin.
- **Courses & Enrollment**: Create, edit, publish/unpublish, browse published courses, and enroll once (enforced at both view and database levels).
- **Live Classes**: Instructor-only scheduling restricted to the instructor's own courses, future-date validation, HTTP/HTTPS meeting link validation, and enrollment-scoped visibility for students.
- **Responsive UI**: Reusable base layout, sticky navbar, collapsible mobile sidebar, cards, alerts, and empty states.

## Local Setup

1. **Activate the virtual environment** (Windows PowerShell):
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
2. **Verify dependencies**:
   ```powershell
   python -m pip show Django
   ```
3. **(Optional) Configure environment variables**:
   Copy `.env.example` to `.env` and adjust values as needed. By default, local development runs with `DJANGO_DEBUG=True` and SQLite (`db.sqlite3`).
4. **Apply migrations** (if setting up on a fresh machine):
   ```powershell
   python manage.py migrate
   ```
5. **Run the development server**:
   ```powershell
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/` in your browser.

## Verification & Testing

Run Django checks, migration checks, static collection, and the full test suite:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test
python manage.py collectstatic --noinput
```

## Production Deployment Checklist

Before deploying to production:
1. Set `DJANGO_DEBUG=False`.
2. Generate and set a strong `DJANGO_SECRET_KEY` environment variable (the app refuses to start with `DJANGO_DEBUG=False` if an insecure default key is used).
3. Set `DJANGO_ALLOWED_HOSTS` (e.g. `lms.yourdomain.com`) and `DJANGO_CSRF_TRUSTED_ORIGINS` (e.g. `https://lms.yourdomain.com`).
4. Serve collected static files from `staticfiles/` (`python manage.py collectstatic --noinput`) via your web server or WhiteNoise.
5. Use a production WSGI/ASGI server (such as Gunicorn or Uvicorn behind Nginx/Caddy with HTTPS enabled).
6. For multi-user production traffic, switch `DATABASES` to PostgreSQL and configure regular backups.
7. Run `python manage.py check --deploy` with production environment variables set.
