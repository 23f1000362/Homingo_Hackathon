import os
import time
import streamlit as st
from dotenv import load_dotenv

st.set_page_config(page_title="NeuroSensei · AI tutor that proves learning", page_icon="🏔️", layout="wide")
load_dotenv()
try:
    for k in ("GEMINI_API_KEY", "GEMINI_MODEL", "GEMINI_THINKING", "ADMIN_PASSWORD", "ADMIN_USERNAME", "ADMIN_EMAIL",
              "ADMIN_CONTACT", "DB_PATH", "MAX_CALLS", "USER_DAILY_CALLS", "DEBUG_TOOLS", "TZ", "MATERIAL_MAX",
              "TURSO_DATABASE_URL", "TURSO_AUTH_TOKEN", "GROQ_API_KEY", "GROQ_MODEL", "OPENROUTER_API_KEY", "OPENROUTER_MODEL",
              "GEMINI_FALLBACK_MODELS", "SEED_DEMO", "SHOW_DEMO_LOGIN"):
        if k in st.secrets:
            os.environ[k] = st.secrets[k]
except Exception:
    pass

import admin, auth, db, landing, student  # noqa: E402

db.init()
S = st.session_state

# keep me signed in (token in the url)
if not S.get("user"):
    tok = st.query_params.get("s")
    if tok:
        u = db.user_by_token(tok)
        if u:
            S.user, S.token = u, tok
            S.setdefault("lang", u.get("lang") or "English")
            S.setdefault("level", u.get("level") or "Beginner")
        else:
            st.query_params.clear()

if not S.get("user"):
    (auth.screen if S.get("site") == "auth" else landing.screen)()
    st.stop()

# make sure the account still exists and is not suspended
fresh = db.public(S.user["id"])
if not fresh:
    auth.signout(("error", "Account not found", "This account no longer exists."))
if fresh["role"] != "admin" and db.is_suspended(fresh):
    S.clear()
    S["site"], S["auth_tab"] = "auth", "Sign in"
    S["_suspended"] = {"until": fresh["suspended_until"], "reason": fresh["suspend_reason"]}
    st.query_params.clear()
    st.rerun()
S.user = fresh
if time.time() - S.get("_touched", 0) > 60:     # one write a minute is enough
    db.touch(fresh["id"])
    S["_touched"] = time.time()

(admin.screen if fresh["role"] == "admin" else student.screen)()