# NeuroSensei

An AI tutor that proves learning. It diagnoses what a student does not know, teaches it, checks with brand-new questions, and retests after 24 hours.

## Requirements
- Python 3.10 or newer
- A Gemini API key (free from Google AI Studio)

## Run it

**Windows (PowerShell)**
```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
streamlit run app.py
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env
streamlit run app.py
```

In `.env`, set `GEMINI_API_KEY` to your key and `ADMIN_PASSWORD` to a password of your choice. Everything else is optional. Then open http://localhost:8501.

The next time, activate the environment again and run only `streamlit run app.py`.

## Logins
- **Student demo:** username `priya`, password `Demo@1234`. Sample students are added automatically when the database is empty.
- **Admin:** username `admin`, password from `ADMIN_PASSWORD` in `.env` (default `ChangeMe@123`).
- **New student:** use Sign up on the landing page.

## Optional settings (`.env`)
| Setting | What it does |
|---|---|
| `TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN` | Store data in a hosted Turso database. Without them, data is kept in `data/neurosensei.db`. |
| `GROQ_API_KEY` or `OPENROUTER_API_KEY` | Backup AI used only when Gemini is busy (text features only). |
| `SEED_DEMO=0` | Do not add the demo students. |
| `SHOW_DEMO_LOGIN=0` | Hide the demo login hint on the sign-in page. |
| `DEBUG_TOOLS=1` | Shows a sidebar tool to advance the clock by a day, to try the 24-hour retest. |
| `TZ` | Time zone for streaks and daily limits (default `Asia/Kolkata`). |
| `USER_DAILY_CALLS` | AI questions each student gets per day (default 150). |

## Troubleshooting

**`GEMINI_API_KEY is not set`**
Open `.env` and check the key is on the line `GEMINI_API_KEY=...` with no quotes or spaces. Restart the app after saving.

**`The AI is very busy right now`**
Gemini is overloaded. Wait a few seconds and try again, or set `GROQ_API_KEY` for a backup.

**`You have used today's AI questions`**
The daily limit was reached. It resets the next day, or raise `USER_DAILY_CALLS`.

**PowerShell will not activate the environment**
Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again.

**`pip` fails with an `ImportError` inside the `.venv` folder**
The environment is damaged. Delete the `.venv` folder, create it again with `python -m venv .venv`, activate it and run `pip install -r requirements.txt`.

**`streamlit` is not recognised**
The environment is not active. Activate it (the prompt should start with `(.venv)`) and try again.

**Port 8501 is already in use**
Run `streamlit run app.py --server.port 8502`.

**Microphone or camera does not work**
Voice and photo features need a microphone or camera, permission in the browser, and a secure page (`localhost` or https).

**Data disappeared after moving or redeploying the app**
Data lives in `data/neurosensei.db` next to the app, so copy that file with the app, or use Turso (see the settings above).

**I forgot the admin password**
Change `ADMIN_PASSWORD` in `.env`, delete the `data` folder and restart. This also removes all student data.

**Page looks old after an update**
Hard refresh the browser (Ctrl+F5) and restart `streamlit run app.py`.

**Student Login Id**
username : rahulyadav
password : rahulyadav1
