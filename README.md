# MoodMap

A web app for logging how you feel and seeing your mood over time. Each mood you save also gets four small suggestions from an AI model: a task, some music, a food idea and a 5-minute challenge.

![MoodMap dashboard with sample data](docs/dashboard.png)

## Features

- Sign up and log in, with bcrypt password hashing and JWT tokens that expire after 60 minutes
- Log a mood (happy, calm, tired, stressed, sad or angry) with a score from 1 to 10 and an optional note
- See a chart of your average score per day over 7 or 30 days
- See your recent moods, newest first. Each user can only reach their own moods.
- Get AI suggestions for each mood from a local model (Ollama with Llama 3.2) or the Claude API, chosen with one setting
- If the AI is unavailable, the app shows built-in suggestions for the mood instead, so the user always gets ideas
- If a note mentions self-harm, the challenge is always replaced with a fixed message to reach out for support, whatever the AI returns

**Status:** all features work with Ollama running locally. The Claude API option is written and its error handling is tested, but it has not been run with a funded API account yet.

## How the AI part works

- `AI_PROVIDER` in `.env` picks the AI: `ollama` (free, runs on your own computer) or `claude` (paid API).
- The prompt asks for JSON with exactly four keys. The reply is checked with a Pydantic model before it is saved.
- Each saved suggestion records its source (`ollama`, `claude` or `built-in`), and the dashboard tells the user when built-in ideas are shown.

## Built with

| Part | Tools |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Database | MySQL, SQLAlchemy |
| Login | bcrypt, PyJWT |
| AI | Ollama with Llama 3.2 (`ollama` Python package), or the Claude API (`anthropic` Python package) |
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
- `suggestions`: the four ideas and their source, linked to their mood (one mood has at most one set)

## Run it yourself

You need Python 3.11 or newer, MySQL 8 and [Ollama](https://ollama.com/download). These commands are for Windows PowerShell.

1. Download the AI model (about 2 GB):

   ```powershell
   ollama pull llama3.2:3b
   ```

2. Create the database in MySQL:

   ```sql
   CREATE DATABASE moodmap_db;
   ```

3. Install the packages:

   ```powershell
   cd backend
   python -m venv venv
   .\venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and fill in your own values:

   ```powershell
   Copy-Item .env.example .env
   ```

5. Create the tables and start the backend:

   ```powershell
   .\venv\Scripts\python.exe create_tables.py
   .\venv\Scripts\python.exe -m uvicorn app.main:app --reload
   ```

6. In a second terminal, start the frontend from the project folder:

   ```powershell
   cd frontend
   python -m http.server 5500 --bind 127.0.0.1
   ```

7. Open http://127.0.0.1:5500/signup.html. The API docs are at http://127.0.0.1:8000/docs.

To use the Claude API instead of Ollama, set `AI_PROVIDER=claude` and add an `ANTHROPIC_API_KEY` with credit to `.env`.
