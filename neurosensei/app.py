import os
import streamlit as st
from dotenv import load_dotenv

st.set_page_config(page_title="NeuroSensei · AI tutor that proves learning", page_icon="🏔️", layout="wide")
load_dotenv()
try:
    for k in ("GEMINI_API_KEY", "GEMINI_MODEL", "GEMINI_THINKING", "ADMIN_PASSWORD", "ADMIN_USERNAME", "ADMIN_EMAIL",
              "ADMIN_CONTACT", "DB_PATH", "MAX_CALLS", "USER_DAILY_CALLS", "DEBUG_TOOLS", "TZ", "MATERIAL_MAX"):
        if k in st.secrets:
            os.environ[k] = st.secrets[k]
except Exception:
    pass

import admin, auth, db, landing, student  # noqa: E402

db.init()
S = st.session_state

# refresh-safe sign-in ("keep me signed in")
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

# every run: make sure the account still exists and is not suspended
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
db.touch(fresh["id"])

(admin.screen if fresh["role"] == "admin" else student.screen)()
