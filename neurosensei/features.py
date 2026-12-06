"""Student features: voice teach-back, confidence rating, photo problems, exam plan + daily goal,
badges + streak freeze, mock tests, weekly summary and the calibration report."""
import hashlib, math, time
from datetime import timedelta
import pandas as pd
import streamlit as st
import charts, db, mastery, tutor, tz, ui
from ui import H, esc, note

S = st.session_state
CONF = ["Sure", "Maybe", "Guess"]
IMG_TYPES = ["png", "jpg", "jpeg", "webp"]
MAX_IMG = 8 * 1024 * 1024
MOCK_SIZES = {"5 questions · 8 min": (5, 8), "10 questions · 15 min": (10, 15), "15 questions · 22 min": (15, 22)}


def uid():
    return S.user["id"]


def _goto(page, **kw):
    S["_next"] = (page, kw)
    st.rerun()


# ============================================================ confidence rating
def conf_radio(key):
    return st.radio("How sure are you?", CONF, index=1, horizontal=True, key=key)


def sure_but_wrong(confs, good):
    return sum(1 for c, g in zip(confs, good) if c == "Sure" and not g)


# ============================================================ voice teach-back
def voice_into(key):
    """Record speech, transcribe it and drop the text into the text area that uses `key`.
    Must be called BEFORE the text_area is created."""
    if not hasattr(st, "audio_input"):
        return
    a = st.audio_input("Or speak your explanation (English, Hindi or Hinglish)", key=key + "_aud")
    if a is None:
        return
    data = a.getvalue()
    h = hashlib.md5(data).hexdigest()
    if S.get(key + "_h") == h:
        return
    S[key + "_h"] = h
    with st.spinner("Listening…"):
        try:
            text = tutor.transcribe(data, a.type or "audio/wav", S.lang)
        except Exception as e:
            return note("error", "Couldn't transcribe", str(e))
    S[key] = (S.get(key, "") + " " + text).strip()
    st.caption("Transcribed below. Fix anything that is wrong, then grade it.")


# ============================================================ photo of a problem
def view_solve():
    st.subheader("Solve a problem from a photo")
    st.caption("Photograph a maths, science or accounts problem. You get a step-by-step solution, then 2 similar problems to practise.")
    n = S.setdefault("sv_n", 0)
    sv = S.get("solve")
    if not sv:
        up = st.file_uploader("Photo of the problem (on a phone this opens the camera)", type=IMG_TYPES, key=f"sv_up{n}")
        cam = st.camera_input("Take a photo", key=f"sv_cam{n}") if st.toggle("Use the camera instead", key=f"sv_tog{n}") else None
        extra = st.text_input("Anything to add? (optional)", key=f"sv_x{n}", placeholder="e.g. Solve part (b) only")
        src = cam or up
        if st.button("Solve step by step", type="primary", disabled=src is None, key="sv_go"):
            data = src.getvalue()
            if len(data) > MAX_IMG:
                return note("warn", "That photo is too large", "Please use an image under 8 MB.")
            mime = src.type or "image/jpeg"
            st.image(data, width=320)
            with st.chat_message("assistant"):
                try:
                    out = st.write_stream(tutor.solve_stream(data, mime, extra, S.lang, S.level))
                except Exception as e:
                    return note("error", "Couldn't solve it", str(e))
            db.log(uid(), None, None, "solve", None, 5)
            S.solve = {"img": data, "text": out, "practice": None, "result": None}
            st.rerun()
        return
    st.image(sv["img"], width=320)
    with st.chat_message("assistant"):
        st.markdown(sv["text"])
    if sv["practice"] is None:
        if st.button("Give me 2 similar problems", type="primary", key="sv_prac"):
            with st.spinner("Writing practice problems…"):
                try:
                    sv["practice"] = tutor.similar_problems(sv["text"], S.lang, S.level)
                except Exception as e:
                    return note("error", "Couldn't make practice problems", str(e))
            st.rerun()
    elif sv["result"] is None:
        st.markdown("#### Now you try")
        with st.form("sv_form", border=False):
            picks = [st.radio(f"**{i + 1}. {q['q']}**", q["options"], index=None, key=f"svp{i}") for i, q in enumerate(sv["practice"])]
            ok = st.form_submit_button("Check my answers", type="primary")
        if ok:
            if None in picks:
                return note("warn", "Almost there", "Please answer both problems.")
            good = [q["options"].index(p) == q["answer"] for q, p in zip(sv["practice"], picks)]
            db.log(uid(), None, None, "solve", sum(good) / len(good), 5 * sum(good))
            sv["result"] = {"picks": picks, "good": good}
            st.rerun()
    else:
        r = sv["result"]
        note("success" if all(r["good"]) else "info", f"{sum(r['good'])} of {len(r['good'])} correct",
             "Great, you can solve this type on your own." if all(r["good"]) else "Read the explanations below, then try another photo.")
        for q, p, g in zip(sv["practice"], r["picks"], r["good"]):
            st.markdown(f"**{'Correct' if g else 'Missed'}: {q['q']}**  \nYour answer: {p}  \nCorrect answer: {q['options'][q['answer']]}  \n{q['why']}")
    if st.button("Solve another problem", key="sv_new"):
        S.solve = None
        S.sv_n = n + 1
        st.rerun()


# ============================================================ exam plan + daily goal
def plan_card(allc, due_n, retests, nw):
    g, pts = db.goal(uid()), db.points_today(uid())
    st.markdown("### Today's plan")
    left, right = st.columns([1.4, 1], gap="large")
    with left:
        if g["date"]:
            days = (g["date"] - nw.date()).days
            label = g["name"] or "Your exam"
            if days > 0:
                todo = [c for _, c, s in allc if s not in mastery.DONE]
                msg = f"**{label}: {days} day{'s' if days != 1 else ''} left.**"
                if allc:
                    per = math.ceil(len(todo) / days) if todo else 0
                    msg += (f" {len(todo)} concept{'s' if len(todo) != 1 else ''} still to master, so aim for about {per} a day."
                            if todo else " Every concept is mastered. Keep reviewing and take a mock test.")
                else:
                    msg += " Add a topic in Learn and the app will plan your days."
                st.markdown(msg)
            elif days == 0:
                st.markdown(f"**{label} is today. You've got this.**")
            else:
                st.markdown(f"**{label} was {-days} day{'s' if days != -1 else ''} ago.** Clear it in the plan settings.")
        st.progress(min(1.0, pts / g["goal"]), text=f"Daily goal: {pts}/{g['goal']} study points" + (" ✓ done" if pts >= g["goal"] else ""))
        st.caption("Points: review 1 · diagnosis 2 · photo problem 2 · check, retest or teach-back 3 · mock test 5.")
        nxt = next(((t, c) for t, c, s in allc if s in ("to_verify", "to_learn", "needs_work", "forgotten")), None)
        b1, b2, b3, b4 = st.columns(4)
        if due_n and b1.button(f"Review {due_n}", key="pl_rev", type="primary"):
            _goto("Review")
        if retests and b2.button(f"Retest ({len(retests)})", key="pl_rt"):
            t, c = retests[0]
            S.checks.pop(f"{c['id']}-retest", None), S.results.pop(f"{c['id']}-retest", None)
            _goto("Learn", lmode="My topics", tid=t["id"], lview="check", cid=c["id"], mode="retest")
        if nxt and b3.button("Next concept", key="pl_next"):
            _goto("Learn", lmode="My topics", tid=nxt[0]["id"], lview="hub", cid=None, mode=None)
        if b4.button("Mock test", key="pl_mock"):
            _goto("Learn", lmode="Mock test")
    with right:
        with st.expander("Set exam date and daily goal", expanded=not g["date"]):
            with st.form("goalform", border=False):
                name = st.text_input("Exam or goal name", value=g["name"], placeholder="e.g. Class 10 Boards")
                d = st.date_input("Exam date", value=g["date"], min_value=min(nw.date(), g["date"]) if g["date"] else nw.date(), format="DD/MM/YYYY")
                opts = sorted({5, 10, 15, 25, g["goal"]})
                goal = st.selectbox("Daily goal (study points)", opts, index=opts.index(g["goal"]))
                if st.form_submit_button("Save plan", type="primary"):
                    db.set_goal(uid(), name, d, goal)
                    ui.flash("success", "Plan saved", "Your daily plan is updated.")
                    st.rerun()
            if g["date"] and st.button("Clear exam date", key="pl_clear"):
                db.set_goal(uid(), "", None, g["goal"])
                st.rerun()


# ============================================================ badges + streak
def _badges(b, mastered):
    return [("First step", "Finish a diagnosis", b["diagnosed"] >= 1),
            ("Proof earned", "Pass your first check", b["checks_passed"] >= 1),
            ("It stuck", "Pass a 24-hour retest", b["retained"] >= 1),
            ("Rising star", "Master 5 concepts", mastered >= 5),
            ("On a roll", "3-day streak", b["longest"] >= 3),
            ("One week strong", "7-day streak", b["longest"] >= 7),
            ("Unstoppable", "30-day streak", b["longest"] >= 30),
            ("Teacher", "Score 80%+ in a teach-back", b["best_teachback"] >= 0.8),
            ("Review ritual", "Answer 25 review cards", b["reviews"] >= 25),
            ("Honest learner", "Rate your confidence 20 times", b["rated"] >= 20),
            ("Exam ready", "Score 80%+ in a mock test", b["best_mock"] >= 0.8),
            ("Problem solver", "Solve 3 photo problems", b["solves"] >= 3),
            ("Goal getter", "Hit your daily goal 3 times", b["goal_days"] >= 3)]


@st.dialog("Streak and badges", width="large")
def streak_dialog(allc):
    badges_card(allc)


def badges_card(allc):
    info = db.streak_info(uid())
    mastered = sum(s in mastery.DONE for _, _, s in allc)
    bd = _badges(db.badge_data(uid()), mastered)
    st.markdown(f"### Streak and badges · {sum(x[2] for x in bd)}/{len(bd)}")
    msg = f"**{info['streak']}-day streak.** Best: {info['longest']} days. "
    if info["frozen"] and any((tz.today() - f).days < 7 for f in info["frozen"]):
        msg += "A streak freeze saved one missed day. It recharges in a week."
    else:
        msg += "A streak freeze is ready: one missed day will not break it."
    st.markdown(msg)
    chips = "".join(
        f"<span title='{esc(d)}' style='display:inline-block;margin:0 6px 8px 0;padding:6px 12px;border-radius:999px;font-size:.85rem;"
        + ("background:#F6E3EE;color:#7A2556;border:1px solid #E8BFD5;font-weight:700'>★ " if ok else "background:#F1EFF3;color:#8F889A;border:1px solid #E3DFE8'>🔒 ")
        + f"{esc(n)}<span style='font-weight:400;opacity:.8'> · {esc(d)}</span></span>" for n, d, ok in bd)
    st.markdown(H(f"<div>{chips}</div>"), unsafe_allow_html=True)


# ============================================================ weekly summary
def _delta(a, b):
    return None if a is None or b is None else a - b


def week_card():
    w = db.week_stats(uid())
    a, b = w["this"], w["last"]
    st.markdown("### Your week")
    if not a["active_days"] and not b["active_days"]:
        return note("info", "Your weekly summary appears here", "Study on a few days and this card will compare this week with last week.")
    pc = lambda x: "-" if x is None else f"{round(x * 100)}%"
    m = st.columns(2)
    m[0].metric("Days active", f"{a['active_days']}/7", _delta(a["active_days"], b["active_days"]))
    m[1].metric("XP earned", a["xp"], _delta(a["xp"], b["xp"]))
    m = st.columns(2)
    m[0].metric("Checks passed", f"{a['passed']}/{a['checks']}", _delta(a["passed"], b["passed"]))
    m[1].metric("Average check score", pc(a["avg_check"]), None if a["avg_check"] is None or b["avg_check"] is None else f"{round((a['avg_check'] - b['avg_check']) * 100):+d} pts")
    m = st.columns(2)
    m[0].metric("Review cards", a["reviews"], _delta(a["reviews"], b["reviews"]))
    m[1].metric("Mock tests", a["mocks"], _delta(a["mocks"], b["mocks"]))
    bits = []
    if a["retained"]:
        bits.append(f"{a['retained']} concept{'s' if a['retained'] != 1 else ''} confirmed after the 24-hour retest")
    if a["avg_teachback"] is not None:
        bits.append(f"teach-back average {pc(a['avg_teachback'])}")
    if a["solves"]:
        bits.append(f"{a['solves']} photo problem{'s' if a['solves'] != 1 else ''} solved")
    if bits:
        st.caption("Also this week: " + ", ".join(bits) + ".")


def week_text():
    """Markdown weekly summary (used by the download button on the Report page)."""
    w = db.week_stats(uid())
    a, b = w["this"], w["last"]
    pc = lambda x: "-" if x is None else f"{round(x * 100)}%"
    return (f"# My NeuroSensei week\n\n- Days active: {a['active_days']}/7 (last week {b['active_days']})\n- XP: {a['xp']} (last week {b['xp']})\n"
            f"- Checks passed: {a['passed']}/{a['checks']}\n- Average check score: {pc(a['avg_check'])}\n- Review cards: {a['reviews']}\n"
            f"- Mock tests: {a['mocks']} (average {pc(a['avg_mock'])})\n- Retests passed: {a['retained']}\n- Photo problems: {a['solves']}\n")


# ============================================================ calibration (Report page)
def calibration_section():
    rows = db.calibration(uid())
    st.markdown("### How well do you know what you know?")
    if not rows:
        return st.caption("Rate how sure you are on checks and the diagnosis. Your confidence report appears here.")
    df = pd.DataFrame(rows)
    out = []
    for c in CONF:
        d = df[df["conf"] == c]
        out.append({"Confidence": c, "Answers": len(d), "Accuracy (%)": round(100 * d["correct"].mean()) if len(d) else 0})
    t = pd.DataFrame(out)
    a, b = st.columns([1, 1.3], gap="large")
    a.dataframe(t, hide_index=True)
    with b:
        charts.bars(t, "Confidence", "Accuracy (%)", color=charts.PLUM, height=190)
    sure = df[df["conf"] == "Sure"]
    wrong = sure[sure["correct"] == 0]
    if len(wrong):
        top = wrong["cname"].fillna("a concept").value_counts().head(3)
        note("warn", f"Sure but wrong: {len(wrong)} of {len(sure)} confident answers",
             "These are your most dangerous gaps because you don't know you have them. Revisit: " + ", ".join(top.index) + ".")
    elif len(sure) >= 5:
        note("success", "Your confidence is well calibrated", "When you say you're sure, you are right.")
    else:
        st.caption("Rate a few more answers as Sure, Maybe or Guess to see how well your confidence matches your results.")


# ============================================================ mock test
def view_mock():
    st.subheader("Mock test")
    m = S.get("mock")
    if m and m.get("result"):
        return _mock_result(m)
    if m:
        return _mock_run(m)
    ts = [t for t in db.topics(uid()) if t["concepts"]]
    if not ts:
        return note("info", "Add a topic first", "Create a topic in My topics. A mock test covers all of its concepts.")
    st.caption("A timed test across every concept in a topic, like a real exam. Questions are new. Wrong answers go to your Review queue.")
    tid = st.selectbox("Topic", [t["id"] for t in ts], format_func=lambda i: next(t["title"] for t in ts if t["id"] == i), key="mk_topic")
    size = st.radio("Length", list(MOCK_SIZES), horizontal=True, key="mk_size")
    if st.button("Start mock test", type="primary", key="mk_start"):
        t = next(x for x in ts if x["id"] == tid)
        n, mins = MOCK_SIZES[size]
        with st.spinner("Building your test…"):
            try:
                qs = tutor.mock_questions(t["title"], [c["name"] for c in t["concepts"]], n, S.lang, S.level, t["material"])
            except Exception as e:
                return note("error", "Couldn't build the test", str(e))
        S.mock = {"id": int(time.time()), "tid": tid, "title": t["title"], "qs": qs, "start": time.time(), "limit": mins * 60,
                  "cmap": {c["name"]: c["id"] for c in t["concepts"]}, "result": None}
        st.rerun()
    _mock_history()


@st.fragment(run_every=1)
def _timer(deadline, limit):
    left = int(deadline - time.time())
    if left <= 0:
        st.rerun()
    st.progress(max(0.0, min(1.0, left / limit)), text=f"Time left: {left // 60:02d}:{left % 60:02d}")


def _mock_run(m):
    deadline = m["start"] + m["limit"]
    if time.time() >= deadline:
        note("warn", "Time is up", "Your answers so far were submitted.")
        _grade(m)
        st.rerun()
    st.markdown(f"**{m['title']}** · {len(m['qs'])} questions. Unanswered questions count as wrong.")
    _timer(deadline, m["limit"])
    for i, q in enumerate(m["qs"]):
        st.radio(f"**{i + 1}. {q['q']}**", q["options"], index=None, key=f"mk{m['id']}_{i}")
    c1, c2 = st.columns([1, 1])
    if c1.button("Submit test", type="primary", key="mk_submit"):
        _grade(m)
        st.rerun()
    if c2.button("Cancel test", key="mk_cancel"):
        S.pop("mock", None)
        st.rerun()


def _grade(m):
    qs = m["qs"]
    picks = [S.get(f"mk{m['id']}_{i}") for i in range(len(qs))]
    good = [p is not None and q["options"].index(p) == q["answer"] for q, p in zip(qs, picks)]
    score = sum(good) / len(qs)
    secs = int(min(time.time() - m["start"], m["limit"]))
    by = {}
    for q, g in zip(qs, good):
        r = by.setdefault(q["concept"], [0, 0])
        r[0] += int(g)
        r[1] += 1
        if not g:
            cid = m["cmap"].get(q["concept"]) or next(iter(m["cmap"].values()))
            db.add_card(uid(), m["tid"], cid, {k: q[k] for k in ("q", "options", "answer", "why")})
    db.log(uid(), m["tid"], None, "mock", score, round(score * 40))
    db.add_mock(uid(), m["tid"], score, len(qs), secs, by)
    m["result"] = {"score": score, "good": good, "picks": picks, "secs": secs, "by": by}


def _mock_result(m):
    r = m["result"]
    st.markdown(f"## Score: {mastery.pct(r['score'])}  ({sum(r['good'])}/{len(r['good'])})")
    st.caption(f"{m['title']} · finished in {r['secs'] // 60} min {r['secs'] % 60} s")
    rows = [{"Concept": k, "Correct": f"{v[0]}/{v[1]}", "Score": f"{round(100 * v[0] / v[1])}%"} for k, v in r["by"].items()]
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    weak = min(r["by"].items(), key=lambda kv: kv[1][0] / kv[1][1])
    if weak[1][0] < weak[1][1]:
        note("info", f"Revise next: {weak[0]}", "It was your weakest concept in this test. Missed questions were added to your Review queue.")
    else:
        note("success", "Perfect across every concept", "Excellent work.")
    with st.expander("Review every question"):
        for q, p, g in zip(m["qs"], r["picks"], r["good"]):
            st.markdown(f"**{'Correct' if g else 'Missed'}: {q['q']}**  \nYour answer: {p or 'No answer'}  \nCorrect answer: {q['options'][q['answer']]}  \n{q['why']}")
    if st.button("Take another mock test", type="primary", key="mk_again"):
        S.pop("mock", None)
        st.rerun()


def _mock_history():
    ms = db.mocks(uid())
    if not ms:
        return
    st.markdown("#### Your mock test history")
    df = pd.DataFrame([{"When": pd.to_datetime(x["ts"]), "Score": round(100 * x["score"]), "Test": "Mock test", "Topic": x["title"] or "-"} for x in ms])
    if len(df) >= 2:
        charts.line(df, "When", "Score", "Test", ["Mock test"], [charts.BERRY], height=200)
    st.dataframe(df.assign(When=df["When"].dt.strftime("%d %b %Y, %I:%M %p"))[["When", "Topic", "Score"]].iloc[::-1], hide_index=True)
