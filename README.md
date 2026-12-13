# Sai Healthcare

A prototype healthcare management web app with a Python HTTP server, SQLite
storage, and a browser-based interface for patient and doctor workflows.

> **Development/demo project:** Do not use this application with real patient
> data or expose it to the public internet. Review authentication, encryption,
> deployment, and privacy requirements before any production use.

## Features

- Patient and doctor registration and login
- Patient and doctor dashboards
- One-time, local-only administrator setup for M SAITEJA
- Appointment, attendance, prescription, and lab-report workflows
- Password recovery and optional WhatsApp OTP integration
- Local SQLite storage

## Requirements

- Python 3
- `requests` for the optional database seeding script
- `pytest` to run the test suite

## Run locally (Windows PowerShell)

From this directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python app.py
```

Open `http://127.0.0.1:8000`. The local environment example binds to loopback
and enables mock WhatsApp OTP behavior. Mock OTP is for development only.
Configure real Twilio credentials through environment variables when testing
real message delivery; never commit credentials.

## Administrator account

| Detail | Value |
| --- | --- |
| Display name | M SAITEJA |
| Admin ID | `MSAITEJA` |
| Setup page | `http://127.0.0.1:8000/admin-setup.html` |
| Sign-in page | `http://127.0.0.1:8000/admin-login.html` |
password Saiteja@1234
| Access | Change patient/doctor account status and cancel requested or scheduled appointments; clinical notes are not available |

Create the password locally during the one-time setup. Use a unique password
with at least eight characters, including uppercase and lowercase letters, a
number, and a symbol. Store it in a password manager; the application stores a
password hash and cannot display the original password. Never put the password
in this README, `.env`, source code, or GitHub.

To run the tests:

```powershell
python -m pytest
```

To populate demo data, start the server first and run this in another terminal:

```powershell
python seed_database.py
```

## Project layout

All browser-facing files are grouped directly in `frontend/`. The app serves
that folder at the site root, so the landing page opens at `/` and the existing
page URLs continue to work. Earlier `/pages/...` URLs redirect to the
corresponding page in `frontend/`.

| Files | Purpose |
| --- | --- |
| `app.py` | HTTP server and API |
| `database.py`, `security.py` | SQLite data access and security helpers |
| `seed_database.py` | Optional demo-data seeder |
| `test_*.py` | Automated tests |
| `frontend/` | All HTML pages, shared `styles.css`, `api.js`, and `theme.js` |

## Local data and Git

The generated SQLite database, `.env`, encryption key, Python bytecode, test
caches, and virtual environments are excluded by `.gitignore`. Keep local
database files and encryption keys backed up securely; do not upload them to
GitHub. The application stores its encryption key outside this project
directory, so preserve that key when migrating encrypted local data.

## License

No license is included. Add one after choosing the terms under which you want
this project shared.
