# MoodMap

A web app for logging how you feel and seeing your mood over time. Each mood you save can also get four small suggestions from the Claude API: a task, some music, a food idea and a 5-minute challenge.

![MoodMap dashboard with sample data](docs/dashboard.png)

## Features

- Sign up and log in, with bcrypt password hashing and JWT tokens that expire after 60 minutes
- Log a mood (happy, calm, tired, stressed, sad or angry) with a score from 1 to 10 and an optional note
- See a chart of your average score per day over 7 or 30 days
- See your recent moods, newest first. Each user can only reach their own moods.
- Get AI suggestions for each mood. If the AI is unavailable, the mood is still saved.

**Status:** everything except the AI suggestions is working. The Claude API code is written and its error handling is tested, but it has not been run with a funded API account yet.

## Built with

| Part | Tools |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Database | MySQL, SQLAlchemy |
| Login | bcrypt, PyJWT |
| AI | Claude API (`anthropic` Python package) |
| Frontend | HTML, CSS, JavaScript, Chart.js |

## API

| Method | URL | What it does | Login needed |
|---|---|---|---|
| GET | `/` | Health check | No |
| POST | `/auth/signup` | Create an account | No |
| POST | `/auth/login` | Check the password and return a token | No |
| GET | `/auth/me` | Return the logged-in user | Yes |
| POST | `/moods` | Save a mood and ask for suggestions | Yes |
| GET | `/moods` | List your moods, newest first | Yes |
| GET | `/moods/stats?days=7` | Average score per day | Yes |
| GET | `/moods/{id}` | Get one mood | Yes |
| DELETE | `/moods/{id}` | Delete one mood | Yes |

## Database

- `users`: one row per account
- `mood_logs`: each mood, linked to its user (one user has many moods)
- `suggestions`: the AI ideas, linked to their mood (one mood has at most one set)

## Run it yourself

You need Python 3.11 or newer and MySQL 8. These commands are for Windows PowerShell.

1. Create the database in MySQL:

   ```sql
   CREATE DATABASE moodmap_db;
   ```

2. Install the packages:

   ```powershell
   cd backend
   python -m venv venv
   .\venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in your own values:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Create the tables and start the backend:

   ```powershell
   .\venv\Scripts\python.exe create_tables.py
   .\venv\Scripts\python.exe -m uvicorn app.main:app --reload
   ```

5. In a second terminal, start the frontend from the project folder:

   ```powershell
   cd frontend
   python -m http.server 5500 --bind 127.0.0.1
   ```

6. Open http://127.0.0.1:5500/signup.html. The API docs are at http://127.0.0.1:8000/docs.

AI suggestions need a Claude API key with credit. The rest of the app works without one.
