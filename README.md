# UniRegistry – Student Management System

A university administration app: students, courses and grades, with an administrator login and a dashboard.
Built with Flask, SQLite, Flask-SQLAlchemy and Flask-Login. Plain HTML, CSS and JavaScript on the front end.

## Run it on Windows (VS Code terminal, PowerShell)

Requires Python 3.10 or newer. Open the project folder in VS Code, then open a terminal (Ctrl+`).

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1
#    If PowerShell blocks the script, run once:  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
#    Paste the printed value after SECRET_KEY= in the .env file

# 4. Initialize the database (creates instance\sms.db)
flask --app run.py init-db

# 5. Create the administrator (you are asked for a password, minimum 8 characters)
flask --app run.py create-admin --username admin

# 6. Run the application
flask --app run.py run

# 7. Open http://127.0.0.1:5000 and sign in
```

On macOS or Linux, activate with `source .venv/bin/activate` and use `cp` instead of `copy`.

### Optional demo data
```powershell
flask --app run.py seed-demo    # 6 students, 4 courses, 24 grades, all marked "Demo"
flask --app run.py clear-demo   # removes only the demo records
```
Demo records show a yellow **Demo** badge and use IDs that start with `DEMO-`.

## Tests
```powershell
python -m pytest
```
63 tests cover login/logout, access protection, CRUD and search for students, courses and grades, validation,
duplicate prevention, dashboard statistics, cascade deletion, database constraints, CSRF and the CLI commands.

## Project structure
```
app/
  __init__.py     application factory, CSRF protection, error pages
  models.py       User, Student, Course, Grade
  cli.py          init-db, create-admin, seed-demo, clear-demo
  utils.py        login protection helper, safe commit, search escaping
  routes/         auth, main (dashboard), students, courses, grades
  templates/      Jinja templates (students/, courses/, grades/)
  static/         css/style.css, js/app.js
tests/            pytest suite
config.py         settings read from environment variables
run.py            entry point
```

## Design decisions
- **Deletion policy:** deleting a student or a course also deletes its grades, and the confirmation dialog says how
  many. Deleting a grade never affects the student or course. Foreign keys are enforced by SQLite (`PRAGMA foreign_keys=ON`).
- **One grade per student and course:** enforced by a unique constraint and a form check. To change a result, edit the record.
  Multiple attempts are not supported.
- **Grades** must be between 0 and 20 (checked in the form and by a database constraint). 10 or above is Passed.
- **Security:** passwords hashed with Werkzeug, no public registration, `SECRET_KEY` read from the environment (the app
  refuses to start without it), CSRF token on every POST, logout is a POST, redirects after login stay on this site.

## Known limitations
- No login rate limiting, password reset or multi-admin management. Add these before any real deployment.
- Lists are not paginated, which is fine for a classroom-sized dataset.
- Fonts load from Google Fonts when online and fall back to system fonts offline.
- There are no database migrations; `init-db` only creates missing tables. If you change a model, delete
  `instance/sms.db` and run `init-db` again.
