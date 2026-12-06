# NeuroSensei: an AI tutor that proves learning

Hackathon problem C3, "A tutor for every learner". Diagnose, teach, check on brand-new questions, retest after 24 hours, then show the proof.
Model: **Gemini 3.5 Flash-Lite** (`gemini-3.5-flash-lite`).

## What is inside
- Landing page with navbar anchors, animated hero and Log in / Sign up buttons
- Accounts: full name, username, email, date of birth and password are required; mobile, address, interests (autocomplete plus your own), photo, education are optional
- Profile page: edit everything, change password, download your data, delete your account
- Dashboard: hello, streak, XP, pie and bar charts (hidden until there is progress)
- Learn: study chat with a bottom bar and a paperclip for photos, PDFs and notes; plus mastery topics (diagnosis, Socratic tutor, checks, teach-back)
- Review (spaced repetition of missed questions) and a detailed Report with downloads
- New (module `features.py`): voice teach-back, confidence rating (Sure/Maybe/Guess) with a calibration report, photo-of-a-problem solver with practice, exam date + daily goal plan, badges and a streak freeze, timed mock tests, weekly summary card
- Voice and camera need a microphone/camera and a secure page (localhost or https)
- Admin console: student profiles and usage counts only (never chats), suspend temporarily, reinstate, delete
- Suspended students see a "contact the administrator" notice at sign-in
- Sign-in lockout after 5 wrong passwords, password recovery (username/email + email + date of birth)

## Run on Windows (PowerShell)
Open PowerShell in the folder that contains `neurosensei.zip`:

```powershell
Expand-Archive .\neurosensei.zip -DestinationPath .
cd .\neurosensei
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```
In Notepad, paste your Gemini API key, set `ADMIN_PASSWORD` to your own password, save and close. Then:

```powershell
streamlit run app.py
```
Open http://localhost:8501. Next time, activate the environment again and run only the last command.

## Admin login
Username `admin`, password from `ADMIN_PASSWORD` in `.env` (default `ChangeMe@123`, change it). Use the normal Log in button.

## Notes
- Old data from earlier versions is not used. The database is `data/neurosensei.db`.
- "Keep me signed in" keeps you signed in through refreshes by storing a token in the page address.
- Password recovery uses username/email, email and date of birth because there is no email service.
- Test the 24-hour retest: set `DEBUG_TOOLS=1` in `.env`, then use Advance clock 1 day in the sidebar (Testing tools). Keep it `0` for real users.
- Each student gets `USER_DAILY_CALLS` AI questions per day (default 150); `MAX_CALLS` is only a server-wide safety cap.
- Optional: set `GEMINI_THINKING=low` in `.env` for more careful questions.
- Evaluation: `python eval\run_eval.py` writes `eval\results.md`.

- Time zone: day boundaries (streaks, daily AI limit) use `TZ` (default `Asia/Kolkata`).
- "Keep me signed in" is for students only (admins always sign in fresh) and lasts 7 days.

## Deploy (Render)
Build `pip install -r requirements.txt`. Start `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`. Env vars from `.env.example`. Attach a Disk and set `DB_PATH=/var/data/neurosensei.db`.