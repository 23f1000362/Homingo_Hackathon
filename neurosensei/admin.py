"""Admin console: student profiles and usage COUNTS only. Never chats, topics, answers or scores."""
import os
from datetime import date, datetime
import pandas as pd
import streamlit as st
import auth, charts, db, tz, ui
from ui import H, esc, note

S = st.session_state
PAGES = ["Overview", "Students", "Activity log", "Settings"]
KIND = {"ask": "AI questions", "teach": "Tutor messages", "diagnose": "Diagnoses", "check": "Checks", "retest": "Retests",
        "review": "Reviews", "teachback": "Teach-backs", "mock": "Mock tests", "solve": "Photo problems"}
COLORS = ["#B5306A", "#6B4C8A", "#CDB8E4", "#2E8B6A", "#E0A030", "#8A3A94", "#D96A9B"]
DURATIONS = {"1 day": 1, "3 days": 3, "7 days": 7, "30 days": 30, "Until I lift it": None}


def _d(iso):
    return datetime.fromisoformat(iso).strftime("%d %b %Y, %I:%M %p") if iso else "Never"


def _state(s):
    if db.is_suspended(s):
        return "Suspended" + (" (indefinite)" if s["suspended_until"].startswith("9999") else f" until {_d(s['suspended_until'])}")
    return "Active"


def _daily(sql, label, days=14):
    rows = db.q(sql)
    m = {r["d"]: r["n"] for r in rows}
    ds = pd.date_range(end=pd.Timestamp(tz.today()), periods=days)
    return pd.DataFrame({"Day": [d.strftime("%d %b") for d in ds], label: [m.get(d.strftime("%Y-%m-%d"), 0) for d in ds]})


def screen():
    ui.inject(sidebar=False)
    S.setdefault("apage", "Overview")
    c1, c2, c3 = st.columns([2, 4.5, 1.2], vertical_alignment="center")
    c1.markdown(H(f"{ui.LOGO} &nbsp;<span class='chip alt'>Admin</span>"), unsafe_allow_html=True)
    with c2:
        st.segmented_control("Admin navigation", PAGES, key="apage", label_visibility="collapsed")
    if c3.button("Sign out", key="a_out"):
        auth.signout()
    ui.show_flash()
    if db.verify_password(S.user["id"], db.DEFAULT_ADMIN_PW):
        note("warn", "Change the default admin password", "This account still uses the default password. Open Settings and change it now.")
    {"Overview": overview, "Students": students, "Activity log": log_page, "Settings": settings}[S.get("apage") or "Overview"]()


def overview():
    st.title("Overview")
    ss = db.students()
    wk = (tz.now() - pd.Timedelta(days=7)).isoformat()
    m = st.columns(4)
    m[0].metric("Students", len(ss))
    m[1].metric("Active, last 7 days", sum(bool(s["last_seen"]) and s["last_seen"] >= wk for s in ss))
    m[2].metric("New, last 7 days", sum(s["created"] >= wk for s in ss))
    m[3].metric("Suspended", sum(db.is_suspended(s) for s in ss))
    if not ss:
        return note("info", "No students yet", "Students appear here after they create an account.")
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("#### Sign-ups, last 14 days")
        charts.bars(_daily("select substr(created,1,10) d, count(*) n from users where role='student' group by d", "Sign-ups"), "Day", "Sign-ups", height=210)
    with b:
        st.markdown("#### Platform activity, last 14 days")
        charts.bars(_daily("select substr(ts,1,10) d, count(*) n from events where kind!='login' group by d", "Actions"), "Day", "Actions", color=charts.PLUM, height=210)
    mix = db.q("select kind, count(*) n from events where kind!='login' group by kind")
    if mix:
        st.markdown("#### What students use")
        charts.pie([(KIND.get(r["kind"], r["kind"]), r["n"], COLORS[i % len(COLORS)]) for i, r in enumerate(mix)])
    st.caption("Admins see profile details and usage counts only. Conversations, topics, answers and scores are never shown here.")


def students():
    st.title("Students")
    ss = db.students()
    if not ss:
        return note("info", "No students yet", "Students appear here after they create an account.")
    f = st.text_input("Search by name, username or email", key="a_search", placeholder="Type to filter…").strip().lower()
    shown = [s for s in ss if f in f"{s['name']} {s['username']} {s['email']}".lower()] if f else ss
    st.dataframe(pd.DataFrame([{"Name": s["name"], "Username": s["username"], "Email": s["email"], "Joined": _d(s["created"]),
                                "Last active": _d(s["last_seen"]), "Sign-ins": s["login_count"] or 0, "Status": _state(s)} for s in shown]),
                 hide_index=True)
    if not shown:
        return note("info", "No match", "Try a different search.")
    pick = st.selectbox("Open a student", [s["id"] for s in shown], format_func=lambda i: next(f"{s['name']} (@{s['username']})" for s in shown if s["id"] == i), key="a_pick")
    st.divider()
    u = db.public(pick)
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        tags = "".join(f"<span class='tag'>{esc(i)}</span>" for i in u["interests"]) or "<span class='small'>None added</span>"
        rows = [("Email", u["email"]), ("Mobile", u["mobile"]), ("Date of birth", u["dob"]), ("Address", u["address"]),
                ("Education", u["education"]), ("Institution", u["institution"]), ("Joined", _d(u["created"])),
                ("Last sign-in", _d(u["last_login"])), ("Last active", _d(u["last_seen"]))]
        body = "".join(f"<p style='margin:.25rem 0'><span class='small'>{k}</span><br><b>{esc(v) if v else '-'}</b></p>" for k, v in rows)
        st.markdown(H(f"""<div class='panel'><div style='display:flex;gap:16px;align-items:center'>{ui.avatar(u, 76)}
            <div><h3 style='margin:0'>{esc(u['name'])}</h3><p class='small' style='margin:0'>@{esc(u['username'])}</p></div></div>
            <div style='margin:14px 0 6px'>{body}</div><p class='small' style='margin:.6rem 0 2px'>Interests</p>{tags}
            <p class='small' style='margin:.8rem 0 0'>About: {esc(u['bio']) or '-'}</p></div>"""), unsafe_allow_html=True)
    with right:
        st.markdown("##### Usage (counts only)")
        use = db.usage(pick)
        cols = st.columns(3)
        for i, (k, v) in enumerate(use.items()):
            cols[i % 3].metric(k, v)
        st.markdown("##### Status")
        sus = next(s for s in ss if s["id"] == pick)
        if db.is_suspended(sus):
            note("lock", _state(sus), (f"Reason: {sus['suspend_reason']}" if sus["suspend_reason"] else "No reason recorded."))
            if st.button("Reinstate this student", key=f"re{pick}", type="primary"):
                db.reinstate(pick)
                db.alog(S.user["id"], "reinstate", u["username"])
                ui.flash("success", "Student reinstated", f"{u['name']} can sign in again.")
                st.rerun()
        else:
            note("success", "Active", "This student can sign in normally.")
            with st.form(f"sus{pick}", border=False):
                dur = st.selectbox("Suspend for", list(DURATIONS))
                why = st.text_input("Reason (shown to the student)", placeholder="e.g. Suspicious activity")
                if st.form_submit_button("Suspend student"):
                    db.suspend(pick, DURATIONS[dur], why)
                    db.alog(S.user["id"], "suspend", u["username"], f"{dur}. {why}")
                    ui.flash("warn", "Student suspended", f"{u['name']} is suspended ({dur.lower()}).")
                    st.rerun()
        st.markdown("##### Delete")
        with st.form(f"del{pick}", border=False):
            conf = st.text_input(f"Type @{u['username']} to confirm permanent deletion")
            if st.form_submit_button("Delete student permanently"):
                if conf.strip().lstrip("@").lower() == u["username"]:
                    db.delete_user(pick)
                    db.alog(S.user["id"], "delete", u["username"])
                    ui.flash("success", "Student deleted", f"{u['name']} and all their data were removed.")
                    st.rerun()
                else:
                    note("error", "Confirmation doesn't match", f"Type @{u['username']} exactly.")


def log_page():
    st.title("Activity log")
    rows = db.q("select a.ts, a.action, a.target, a.detail, u.username admin from admin_log a left join users u on u.id=a.admin_id order by a.id desc limit 200")
    if not rows:
        return note("info", "No admin actions yet", "Suspensions, reinstatements and deletions are recorded here.")
    st.dataframe(pd.DataFrame([{"When": _d(r["ts"]), "Admin": r["admin"], "Action": r["action"], "Student": r["target"], "Details": r["detail"]} for r in rows]), hide_index=True)


def settings():
    st.title("Settings")
    st.caption(f"Signed in as @{S.user['username']}. Contact shown to suspended students: {os.getenv('ADMIN_CONTACT') or 'not set (set ADMIN_CONTACT)'}")
    with st.form("a_pw", border=False):
        cur = st.text_input("Current password", type="password")
        c1, c2 = st.columns(2)
        new = c1.text_input("New password", type="password")
        new2 = c2.text_input("Confirm new password", type="password")
        if st.form_submit_button("Change admin password", type="primary"):
            if not db.verify_password(S.user["id"], cur):
                note("error", "Current password is wrong", "Try again.")
            elif len(new) < 8 or new != new2:
                note("warn", "Check the new password", "Use at least 8 characters and type it twice the same.")
            else:
                db.set_password(S.user["id"], new)
                ui.flash("success", "Password changed", "Use it next time you sign in.")
                st.rerun()