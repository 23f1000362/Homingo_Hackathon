"""Sign in, create account, forgot password, sign out."""
import os
from datetime import date, datetime
import streamlit as st
import db, ui
import tz
from catalog import EDUCATION, INTERESTS, LEVELS, LANG_RULES
from ui import note, esc, H

S = st.session_state
PHOTO_TYPES = ["png", "jpg", "jpeg", "webp"]


def _fmt(iso):
    return datetime.fromisoformat(iso).strftime("%d %b %Y, %I:%M %p")


def suspended_note(info):
    until = (info or {}).get("until") or ""
    when = "until an administrator lifts it" if until.startswith("9999") else f"until {_fmt(until)}" if until else ""
    body = f"Your account is suspended {when}. Please contact the administrator to regain access."
    if (info or {}).get("reason"):
        body += f"<br><b>Reason:</b> {esc(info['reason'])}"
    import os
    if os.getenv("ADMIN_CONTACT"):
        body += f"<br><b>Contact:</b> {esc(os.getenv('ADMIN_CONTACT'))}"
    note("lock", "Account suspended", body, raw=True)


def finish(u, keep):
    S.user = u
    if keep and u.get("role") != "admin":   # no login token in the url for admins
        S.token = db.make_token(u["id"])
        st.query_params["s"] = S.token
    S.site, S.page = "app", "Dashboard"
    S.setdefault("lang", u.get("lang") or "English")
    S.setdefault("level", u.get("level") or "Beginner")
    ui.flash("success", f"Welcome, {u['name'].split()[0]}", "You are signed in.")
    st.rerun()


def signout(flash=None):
    if S.get("token"):
        db.drop_token(S.token)
    st.query_params.clear()
    S.clear()
    if flash:
        S["_flash"] = flash
    st.rerun()


def _signin():
    with st.form("signin", border=False):
        ident = st.text_input("Username or email", key="si_id", placeholder="e.g. priya.sharma")
        pw = st.text_input("Password", type="password", key="si_pw")
        keep = st.toggle("Keep me signed in on this device", value=True, key="si_keep")
        ok = st.form_submit_button("Sign in", type="primary")
    if st.button("Forgot password?", key="to_forgot"):
        S["reset_mode"] = True
        st.rerun()
    if os.getenv("SHOW_DEMO_LOGIN", "1") != "0":
        if "_demo_ok" not in S:
            S["_demo_ok"] = db.demo_ready()
        if S["_demo_ok"]:
            note("info", "Just looking around?", "Sign in as the demo student: username priya, password Demo@1234.")
    if ok:
        if not ident.strip() or not pw:
            return note("warn", "Missing details", "Enter your username or email and your password.")
        u, err = db.authenticate(ident, pw)
        if u:
            finish(u, keep)
        code, info = err
        if code == "suspended":
            suspended_note(info)
        elif code == "locked":
            note("warn", "Too many attempts", f"Too many wrong tries. For your security, sign-in is paused until {_fmt(info)}.")
        else:
            left = f" You have {info} attempt{'s' if info != 1 else ''} left before a short pause." if isinstance(info, int) else ""
            note("error", "We couldn't sign you in", "Check your username or email and your password, then try again." + left)


def _hint(msg):
    st.markdown(f"<div class='fhint'>{esc(msg)}</div>", unsafe_allow_html=True)


def _signup():
    more = st.toggle("Add optional details now (mobile, address, interests, photo)", key="su_more")
    with st.container(key="signup_box"):
        name = st.text_input("Full name *", key="su_name", placeholder="e.g. Priya Sharma")
        username = st.text_input("Username *", key="su_user", placeholder="priya.sharma")
        un = db.norm_user(username)
        if un and not db.USER_RE.match(un):
            _hint("Use 3-24 letters, numbers, dot or underscore.")
        elif un and db.taken("username", un):
            _hint("That username is already taken.")
        dob = ui.dob_input("Date of birth *", "su_dob")
        email = st.text_input("Email *", key="su_email", placeholder="name@example.com")
        em = email.strip().lower()
        if em and not db.EMAIL_RE.match(em):
            _hint("Enter a valid email, like name@example.com")
        elif em and db.taken("email", em):
            _hint("That email is already registered.")
        c3, c4 = st.columns(2)
        pw = c3.text_input("Password *", type="password", key="su_pw", help="At least 8 characters, with a letter and a number.")
        if pw and db.password_problem(pw):
            with c3:
                _hint(db.password_problem(pw))
        pw2 = c4.text_input("Confirm password *", type="password", key="su_pw2")
        if pw2 and pw and pw != pw2:
            with c4:
                _hint("Passwords don't match.")
        extra = {}
        if more:
            st.markdown("<div class='small' style='margin:6px 0'>Optional. You can skip these and fill them in later from your profile.</div>", unsafe_allow_html=True)
            extra["mobile"] = st.text_input("Mobile number", key="su_mob", placeholder="9876543210")
            extra["address"] = st.text_area("Address", key="su_addr", height=70)
            e1, e2 = st.columns(2)
            extra["education"] = e1.selectbox("Education", EDUCATION, key="su_edu")
            extra["institution"] = e2.text_input("School / college", key="su_inst")
            extra["interests"] = st.multiselect("Interests (type to search, or add your own)", INTERESTS, accept_new_options=True, key="su_int")
            l1, l2 = st.columns(2)
            extra["lang"] = l1.selectbox("Preferred tutor language", list(LANG_RULES), key="su_lang")
            extra["level"] = l2.selectbox("Level", LEVELS, key="su_level")
            photo = st.file_uploader("Profile photo", type=PHOTO_TYPES, key="su_photo")
        else:
            photo = None
        keep = st.toggle("Keep me signed in on this device", value=True, key="su_keep")
        ok = st.button("Create account", type="primary", key="su_submit")
    if not ok:
        return
    if pw != pw2:
        return note("warn", "Passwords don't match", "Type the same password in both boxes.")
    uid, errs = db.create_user({"name": name, "username": username, "email": email, "dob": dob, "password": pw, **extra})
    if errs:
        return note("error", "Please fix this", " ".join(errs.values()))
    if photo is not None:
        try:
            db.set_photo(uid, ui.process_photo(photo.getvalue()))
        except Exception:
            ui.flash("warn", "Photo skipped", "We couldn't read that image. You can add a photo later in your profile.")
    finish(db.public(uid), keep)


def _forgot():
    st.markdown("**Reset your password**")
    st.caption("Confirm three details from your account and choose a new password.")
    with st.form("forgot_form", border=False):
        ident = st.text_input("Username or email", key="fg_id")
        email = st.text_input("Email on the account", key="fg_email")
        dob = ui.dob_input("Date of birth", "fg_dob")
        c1, c2 = st.columns(2)
        pw = c1.text_input("New password", type="password", key="fg_pw", help="At least 8 characters, with a letter and a number.")
        pw2 = c2.text_input("Confirm new password", type="password", key="fg_pw2")
        ok = st.form_submit_button("Update password", type="primary")
    if st.button("Back to sign in", key="back_signin"):
        S.pop("reset_mode", None)
        st.rerun()
    if ok:
        if pw != pw2:
            return note("warn", "Passwords don't match", "Type the same password in both boxes.")
        if not ident.strip() or not email.strip() or dob is None:
            return note("warn", "Missing details", "Fill in every field.")
        err = db.reset_password(ident, email, dob, pw)
        if err:
            return note("error", "We couldn't reset it", err)
        S.pop("reset_mode", None)
        ui.flash("success", "Password updated", "Sign in with your new password.")
        st.rerun()


def screen():
    ui.inject(sidebar=False)
    S.setdefault("auth_tab", "Sign in")
    top = st.columns([4, 1.1], vertical_alignment="center")
    top[0].markdown(ui.LOGO, unsafe_allow_html=True)
    if top[1].button("← Back to home", key="auth_home"):
        S.site = "landing"
        st.rerun()
    L, R = st.columns([1.05, 1], gap="large", vertical_alignment="center")
    with L:
        ui.show_flash()
        if S.get("_suspended"):
            suspended_note(S.pop("_suspended"))
        tab = S.get("auth_tab") or "Sign in"
        head = "Welcome back" if tab == "Sign in" else "Create your account"
        sub = "Pick up where you left off." if tab == "Sign in" else "Start free. Only the starred fields are required."
        if S.get("reset_mode") and tab == "Sign in":
            head, sub = "Forgot your password?", "No problem. We'll verify it's you."
        st.markdown(f"<h1 style='font-size:2.7rem;margin:.6rem 0 .1rem'>{head}</h1><p class='small' style='font-size:1.05rem'>{sub}</p>", unsafe_allow_html=True)
        with st.container(key="authcard"):
            st.segmented_control("Account", ["Sign in", "Create account"], key="auth_tab", label_visibility="collapsed")
            tab = S.get("auth_tab") or "Sign in"
            if tab == "Sign in":
                _forgot() if S.get("reset_mode") else _signin()
            else:
                _signup()
    with R:
        st.markdown(H(f"""<div class='illus'>{ui.svg_img(ui.LOGIN_SVG, '', 'Study illustration')}
            <h3 style='margin:.9rem 0 .2rem'>Your own tutor, in your language</h3>
            <p class='small'>Learn in 8 languages. Every concept is tested again after 24 hours.</p></div>"""), unsafe_allow_html=True)