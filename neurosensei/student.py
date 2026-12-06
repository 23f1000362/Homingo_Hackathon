"""Student experience: dashboard, learn (study chat + mastery topics), review, report, profile."""
import json, mimetypes, os
from datetime import date, datetime, timedelta
import pandas as pd
import streamlit as st
import auth, charts, db, features, mastery, tutor, tz, ui
from catalog import EDUCATION, INTERESTS, LEVELS
from ui import H, esc, note

S = st.session_state
PAGES = ["Dashboard", "Learn", "Review", "Report", "Profile"]
CHAT_TYPES = ["png", "jpg", "jpeg", "webp", "pdf", "txt", "md", "csv"]
MAX_FILE = 8 * 1024 * 1024


def uid():
    return S.user["id"]


def now():
    return db.clock(uid())


def goto(page, **kw):
    S["_next"] = (page, kw)
    st.rerun()


def go(view, cid=None, mode=None):
    S.lview, S.cid, S.mode = view, cid, mode
    st.rerun()


def pill(s):
    return f"<span class='pill {mastery.TONE[s]}'>{mastery.LABEL[s]}</span>"


def _p(x):
    return None if x is None else round(x * 100)


# shell
def screen():
    for k, v in dict(page="Dashboard", lmode="Study chat", lview="hub", tid=None, cid=None, mode=None, checks={}, results={}, rv=None).items():
        S.setdefault(k, v)
    if S.get("_next"):
        pg, kw = S.pop("_next")
        S.page = pg
        S.update(kw)
    if S.get("_set_prefs"):          # set before the sidebar widgets are created
        S.lang, S.level = S.pop("_set_prefs")
    tutor.set_user(uid())
    ui.inject(calm=(S.get("page") == "Learn"))
    sidebar()
    c1, c2, c3 = st.columns([1.5, 4.6, 1.8], vertical_alignment="center")
    c1.markdown(ui.LOGO, unsafe_allow_html=True)
    with c2:
        st.segmented_control("Navigate", PAGES, key="page", label_visibility="collapsed")
    c3.markdown(H(f"<div style='display:flex;justify-content:flex-end;align-items:center;gap:10px'><b>{esc(S.user['name'].split()[0])}</b>{ui.avatar(S.user, 40)}</div>"),
                unsafe_allow_html=True)
    page = S.page if S.page in PAGES else "Dashboard"
    {"Dashboard": page_dashboard, "Learn": page_learn, "Review": page_review, "Report": page_report, "Profile": page_profile}[page]()


def sidebar():
    sb = st.sidebar
    sb.markdown("**Tutor settings**")
    sb.selectbox("Tutor language", list(tutor.LANG), key="lang")
    sb.selectbox("Level", LEVELS, key="level")
    sb.caption(f"AI questions left today: {tutor.remaining()}")
    if os.getenv("DEBUG_TOOLS") == "1":   # testing only
        n, avg, tok = tutor.stats_summary()
        sb.caption(f"Server AI calls: {n} · avg {avg:.1f}s · {tok:,} tokens · model {tutor.MODEL}")
        with sb.expander("Testing tools"):
            st.caption("Jump the clock forward to see the 24-hour retest and spaced reviews without waiting.")
            if st.button("Advance clock 1 day", key="adv"):
                db.shift(uid(), 24)
                st.rerun()
    if sb.button("Sign out", key="signout"):
        auth.signout()


# AI answering (shared)
def _unpack(inp):
    if isinstance(inp, str):
        return inp, []
    try:
        return inp.text or "", list(inp.files or [])
    except AttributeError:
        return inp.get("text", "") or "", list(inp.get("files", []) or [])


def answer(text, hist, scope, files=(), concise=False):
    names = [f[0] for f in files]
    label = text + (f"\n\n*Attached: {', '.join(names)}*" if names else "")
    db.say(uid(), scope, "user", label)
    db.log(uid(), None, None, "ask", None, 2 if files else 1)
    with st.chat_message("user"):
        st.markdown(label)
        for n, mime, data in files:
            if mime.startswith("image/"):
                st.image(data, width=220)
    with st.chat_message("assistant"):
        try:
            out = st.write_stream(tutor.study_stream(hist, text, list(files), S.lang, S.level, S.user["interests"], concise))
            db.say(uid(), scope, "assistant", out)
        except Exception as e:
            note("error", "The AI couldn't answer", str(e))
            db.pop_last(uid(), scope)


# dashboard
def page_dashboard():
    u, nw = S.user, now()
    ts = db.topics(uid())
    allc = [(t, c, mastery.status(c, nw)) for t in ts for c in t["concepts"]]
    mastered = sum(x[2] in mastery.DONE for x in allc)
    due_n = len(db.due_cards(uid()))
    retests = [(t, c) for t, c, s in allc if s == "retest_due"]
    sentence = (f"You have mastered {mastered} of {len(allc)} concepts across {len(ts)} topic{'s' if len(ts) != 1 else ''}."
                if allc else "Open Learn to start your first topic.")
    with st.container(key="hellobox"):
        st.markdown(H(f"""<div class='hello reveal'><div>{ui.avatar(u, 66)}</div>
            <div class='htxt'><h1>Hello, {esc(u['name'].split()[0])}</h1><p>{sentence}</p></div>
            </div>"""),
                    unsafe_allow_html=True)
        with st.container(horizontal=True, gap="small", vertical_alignment="center", key="hchips2"):   # xp chip and streak button
            st.markdown(f"<span class='chip alt'>{db.xp(uid())} XP</span>", unsafe_allow_html=True)
            if st.button(f"{db.streak(uid())}-day streak", key="streak_btn"):
                features.streak_dialog(allc)
    ui.show_flash()
    pc = ui.completeness(u)
    if pc < 70:
        note("info", f"Your profile is {pc}% complete", "Add a photo, your interests and a mobile number in Profile whenever you like.")

    m = st.columns(5)
    m[0].metric("Day streak", db.streak(uid()))
    m[1].metric("XP", db.xp(uid()))
    m[2].metric("Concepts mastered", f"{mastered}/{len(allc)}")
    m[3].metric("Reviews due", due_n)
    m[4].metric("Retests due", len(retests))

    features.plan_card(allc, due_n, retests, nw)
    features.week_card()

    if any(c["pre"] is not None for _, c, _ in allc):
        a, b = st.columns(2, gap="large")
        groups = {}
        for _, c, s in allc:
            if c["pre"] is not None:
                groups[mastery.GROUP[s]] = groups.get(mastery.GROUP[s], 0) + 1
        with a:
            st.markdown("#### Where you stand")
            charts.pie([(g, n, mastery.GROUP_COLOR[g]) for g, n in groups.items()])
        rows = []
        for t in ts:
            sm = mastery.summary(t["concepts"], nw)
            name = t["title"] if len(t["title"]) <= 16 else t["title"][:15] + "…"
            for stage, v in (("Before", sm["pre"]), ("After", sm["post"])):
                if v is not None:
                    rows.append({"Topic": name, "Stage": stage, "Score": round(v * 100)})
        with b:
            st.markdown("#### Before vs after")
            if rows:
                charts.grouped(pd.DataFrame(rows), "Topic", "Stage", "Score", ["Before", "After"], [charts.LAV, charts.BERRY])
            else:
                st.caption("Take a check to see how much you improved.")
        ev = pd.DataFrame([e for e in db.events(uid()) if e["kind"] != "login"])
        c1, c2 = st.columns([3, 2], gap="large")
        with c1:
            if not ev.empty:
                st.markdown("#### Activity, last 14 days")
                ev["day"] = pd.to_datetime(ev["ts"]).dt.normalize()
                days = pd.date_range(end=pd.Timestamp(nw.date()), periods=14)
                act = ev.groupby("day").size().reindex(days, fill_value=0)
                charts.bars(pd.DataFrame({"Day": [d.strftime("%d %b") for d in days], "Actions": act.values}), "Day", "Actions", height=200)
        with c2:
            st.markdown("#### Today")
            if due_n and st.button(f"Review {due_n} missed question{'s' if due_n != 1 else ''}", key="d_rev", type="primary"):
                goto("Review")
            for t, c in retests:
                if st.button(f"Retest: {c['name']}", key=f"d_rt{c['id']}"):
                    S.checks.pop(f"{c['id']}-retest", None), S.results.pop(f"{c['id']}-retest", None)
                    goto("Learn", lmode="My topics", tid=t["id"], lview="check", cid=c["id"], mode="retest")
            if not due_n and not retests:
                st.caption("Nothing due today. Nice.")
            if st.button("Continue learning", key="d_cont"):
                goto("Learn")
    elif allc:
        note("info", "Your charts appear after the diagnosis", "Finish the diagnosis for a topic and your progress charts will show up here.")
    else:
        if st.button("Start your first topic", key="d_first", type="primary"):
            goto("Learn", lmode="My topics")


# learn
def page_learn():
    st.segmented_control("Learn mode", ["Study chat", "My topics", "Solve a problem", "Mock test"], key="lmode", label_visibility="collapsed")
    ui.show_flash()
    {"My topics": view_topics, "Solve a problem": features.view_solve, "Mock test": features.view_mock}.get(S.get("lmode"), view_chat)()


def suggestions(u):
    base = ["Explain a topic to me like I'm new to it", "Quiz me with 5 questions", "Help me plan my revision this week", "Teach me a study technique that works"]
    ints = u["interests"]
    if ints:
        base[0] = f"Explain the basics of {ints[0]} simply"
    if len(ints) > 1:
        base[1] = f"Quiz me with 5 questions on {ints[1]}"
    return base


def view_chat():
    u = S.user
    inp = st.chat_input("Ask anything, or attach notes with the paperclip…", key="study_in", accept_file="multiple", file_type=CHAT_TYPES)
    chats = db.chat_list(uid())
    titles = {c["scope"]: c["title"] for c in chats}
    scope = S.get("study_scope") or (chats[0]["scope"] if chats else db.new_scope(uid()))
    S.study_scope = scope
    opts = ([scope] if scope not in titles else []) + [c["scope"] for c in chats]
    hist = db.history(uid(), scope, 60)
    st.markdown(H(f"""<div class='studyhead'>{ui.svg_img(ui.STUDY_SVG, '', 'Notebook')}<div><h2>Study with NeuroSensei</h2>
        <p>Ask anything. Use the paperclip to attach a photo of your notes, a PDF or a text file, and I'll make it readable and explain it.</p></div></div>"""),
                unsafe_allow_html=True)
    c1, c2, c3 = st.columns([4, 1.2, 1.2], vertical_alignment="center")
    pick = c1.selectbox("Your chats", opts, index=opts.index(scope), label_visibility="collapsed",
                        format_func=lambda s_: titles.get(s_, "New chat"))
    if pick != scope:
        S.study_scope = pick
        st.rerun()
    if c2.button("New chat", key="newchat", disabled=not hist):
        S.study_scope = db.new_scope(uid())     # old chat stays in the list
        st.rerun()
    if c3.button("Delete chat", key="delchat", disabled=not hist):
        db.clear_history(uid(), scope)
        S.study_scope = None
        st.rerun()
    pending = S.pop("pending_prompt", None)
    if not hist and not inp and not pending:
        cols = st.columns(2)
        for i, s_ in enumerate(suggestions(u)):
            if cols[i % 2].button(s_, key=f"chip{i}"):
                S.pending_prompt = s_
                st.rerun()
    for m in hist:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    if inp or pending:
        text, uploads = _unpack(inp) if inp else (pending, [])
        files = []
        for f in uploads:
            data = f.getvalue()
            if len(data) > MAX_FILE:
                note("warn", f"{f.name} is too large", "Please attach files under 8 MB.")
                continue
            files.append((f.name, f.type or mimetypes.guess_type(f.name)[0] or "application/octet-stream", data))
        text = text.strip() or "Please read what I attached, make it clear and readable, and summarise the key points."
        answer(text, hist, scope, files)


def new_topic_form(expanded):
    with st.expander("Add a topic", expanded=expanded):
        with st.form("newtopic", border=False):
            title = st.text_input("What do you want to learn?", placeholder="Photosynthesis, Python loops, GST basics")
            notes = st.text_area("Your notes (optional). If given, the tutor uses only these.", height=90)
            up = st.file_uploader("Or upload notes (PDF, TXT, MD)", type=["pdf", "txt", "md"])
            ok = st.form_submit_button("Create and start diagnosis", type="primary")
        if ok and title.strip():
            material, warn = notes, None
            if up is not None:
                try:
                    if up.name.lower().endswith(".pdf"):
                        from pypdf import PdfReader
                        text = "\n".join((p.extract_text() or "") for p in PdfReader(up).pages)
                    else:
                        text = up.getvalue().decode("utf-8", "ignore")
                    if len(text.strip()) < 40:
                        warn = ("No readable text", f"{up.name} has no readable text (a scanned PDF?). The tutor will use general knowledge, "
                                "not your file. Photograph the pages in the Study chat to turn them into notes, then paste them here.")
                    material += "\n" + text
                except Exception:
                    warn = ("Couldn't read the file", "The tutor will continue without it.")
            if len(material.strip()) > tutor.MATERIAL_MAX:
                warn = ("Long notes were shortened", f"Only the first {tutor.MATERIAL_MAX:,} characters are used. Split the rest into another topic.")
            with st.spinner("The AI is building your diagnosis…"):
                try:
                    items = tutor.diagnose(title.strip(), S.lang, S.level, material.strip())
                except Exception as e:
                    return note("error", "Could not build the diagnosis", str(e))
            tid = db.add_topic(uid(), title.strip(), material.strip(), items)
            if warn:
                ui.flash("warn", *warn)
            S.checks, S.results = {}, {}
            goto("Learn", lmode="My topics", tid=tid, lview="diagnose", cid=None, mode=None)
        elif ok:
            note("warn", "Add a topic name", "Type what you would like to learn.")


def view_topics():
    ts = db.topics(uid())
    new_topic_form(not ts)
    if not ts:
        return note("info", "No topics yet", "Add a topic above. The AI will diagnose where you are and build a path for you.")
    ids = [t["id"] for t in ts]
    if S.tid not in ids:
        S.tid = ids[0]
    prev = S.tid
    S.tid = st.selectbox("Topic", ids, index=ids.index(S.tid), format_func=lambda i: next(t["title"] for t in ts if t["id"] == i))
    if S.tid != prev:
        S.lview = "hub"
    t = next(t for t in ts if t["id"] == S.tid)
    cs = t["concepts"]
    if any(c["pre"] is None for c in cs):
        S.lview = "diagnose"
    {"hub": view_hub, "diagnose": view_diagnose, "teach": view_teach, "check": view_check, "teachback": view_teachback}[S.lview](t, cs)


def cur(cs):
    return next(c for c in cs if c["id"] == S.cid)


def view_diagnose(t, cs):
    st.subheader(f"Diagnosis: {t['title']}")
    st.caption("One question per concept. It isn't marked against you; it shows us where to start.")
    with st.form("diag", border=False):
        picks, confs = [], []
        for i, c in enumerate(cs):
            st.markdown(f"**{i + 1}. {c['name']}**: {c['diag']['q']}")
            picks.append(st.radio("Answer", c["diag"]["options"], index=None, key=f"d{c['id']}", label_visibility="collapsed"))
            confs.append(features.conf_radio(f"dc{c['id']}"))
        ok = st.form_submit_button("Submit", type="primary")
    if ok:
        if None in picks:
            return note("warn", "Almost there", "Please answer every question.")
        for c, p, cf in zip(cs, picks, confs):
            good = c["diag"]["options"].index(p) == c["diag"]["answer"]
            db.save_answers(uid(), t["id"], c["id"], "diagnose", [(cf, good)])
            db.upd(c["id"], pre=1.0 if good else 0.0, pre_choice=p)
            db.log(uid(), t["id"], c["id"], "diagnose", 1.0 if good else 0.0, 0)
            if not good:
                db.add_card(uid(), t["id"], c["id"], c["diag"])
        go("hub")


def view_hub(t, cs):
    nw, tb = now(), db.best_teachback(uid())
    for c in cs:
        s = mastery.status(c, nw)
        with st.container(border=True, key=f"card_c{c['id']}"):
            a, b, d, e = st.columns([6, 1.1, 1.1, 1.6], vertical_alignment="center")
            a.markdown(f"**{esc(c['name'])}** &nbsp; {pill(s)}", unsafe_allow_html=True)
            a.markdown(f"<span class='small'>Before {mastery.pct(c['pre'])} · After {mastery.pct(c['post'])} · Retest {mastery.pct(c['retest'])} · Teach-back {mastery.pct(tb.get(c['id']))}</span>", unsafe_allow_html=True)
            if b.button("Learn", key=f"l{c['id']}"):
                go("teach", c["id"])
            if s == "retest_due" and d.button("Retest", key=f"r{c['id']}"):
                S.checks.pop(f"{c['id']}-retest", None), S.results.pop(f"{c['id']}-retest", None)
                go("check", c["id"], "retest")
            elif s in ("to_learn", "to_verify", "needs_work", "forgotten") and d.button("Check", key=f"c{c['id']}"):
                S.checks.pop(f"{c['id']}-check", None), S.results.pop(f"{c['id']}-check", None)
                go("check", c["id"], "check")
            if e.button("Teach it back", key=f"t{c['id']}"):
                S.results.pop(f"tb{c['id']}", None)
                go("teachback", c["id"])
    with st.expander("Topic settings"):
        sure = st.checkbox("I understand this deletes the topic and its progress", key=f"sure{t['id']}")
        if st.button("Delete this topic", key=f"deltopic{t['id']}", disabled=not sure):
            db.delete_topic(uid(), t["id"])
            ui.flash("success", "Topic deleted", f"“{t['title']}” has been removed.")
            S.tid = None
            st.rerun()


def reply(t, c, msgs):
    with st.chat_message("assistant"):
        try:
            text = st.write_stream(tutor.tutor_stream(t["title"], c, msgs, S.lang, S.level, t["material"]))
            db.add_msg(c["id"], "assistant", text)
        except Exception as e:
            note("error", "Tutor error", str(e))
            if msgs and msgs[-1]["role"] == "user":
                db.pop_msg(c["id"])


def view_teach(t, cs):
    c = cur(cs)
    p = st.chat_input("Answer, or ask anything (Hindi in English letters is fine)", key="teach_in")
    st.subheader(f"Learning: {c['name']}")
    a, b, _ = st.columns([2, 1, 6])
    if a.button("Ready for the check", type="primary"):
        S.checks.pop(f"{c['id']}-check", None), S.results.pop(f"{c['id']}-check", None)
        go("check", c["id"], "check")
    if b.button("Back"):
        go("hub")
    msgs = db.chat(c["id"])
    for m in msgs:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    if not msgs:
        reply(t, c, msgs)
    if p:
        db.add_msg(c["id"], "user", p)
        db.log(uid(), t["id"], c["id"], "teach", None, 2)
        with st.chat_message("user"):
            st.markdown(p)
        reply(t, c, db.chat(c["id"]))


def view_check(t, cs):
    c, mode = cur(cs), S.mode
    k = f"{c['id']}-{mode}"
    st.subheader(("Retest: " if mode == "retest" else "Check: ") + c["name"])
    st.caption("New questions you haven't seen. No hints.")
    if k not in S.checks:
        with st.spinner("Preparing new questions…"):
            try:
                qs = tutor.check_questions(t["title"], c["name"], S.lang, S.level, t["material"], c["seen"])
            except Exception as e:
                note("error", "Couldn't prepare questions", str(e))
                if st.button("Back"):
                    go("hub")
                return
        S.checks[k] = qs
        db.upd(c["id"], seen=c["seen"] + [q["q"] for q in qs])
    qs = S.checks[k]
    if k not in S.results:
        with st.form(f"f{k}", border=False):
            picks, confs = [], []
            for j, q in enumerate(qs):
                picks.append(st.radio(f"**{j + 1}. {q['q']}**", q["options"], index=None, key=f"r{k}{j}"))
                confs.append(features.conf_radio(f"c{k}{j}"))
            ok = st.form_submit_button("Submit answers", type="primary")
        if ok:
            if None in picks:
                return note("warn", "Almost there", "Please answer every question.")
            good = [q["options"].index(p) == q["answer"] for q, p in zip(qs, picks)]
            score = sum(good) / len(qs)
            first = mode == "check" and score >= mastery.PASS and (c["post"] is None or c["post"] < mastery.PASS)
            if mode == "check":
                db.upd(c["id"], post=score, post_at=now().isoformat(timespec="seconds"), retest=None)
            else:
                db.upd(c["id"], retest=score)
            db.log(uid(), t["id"], c["id"], mode, score, round(score * 30) + (20 if first else 0))
            db.save_answers(uid(), t["id"], c["id"], mode, list(zip(confs, good)))
            for q, g in zip(qs, good):
                if not g:
                    db.add_card(uid(), t["id"], c["id"], q)
            S.results[k] = {"score": score, "picks": picks, "confs": confs}
            st.rerun()
        return
    r = S.results[k]
    passed = r["score"] >= mastery.PASS
    st.subheader(f"Score: {mastery.pct(r['score'])}")
    if passed:
        note("success", "Retained" if mode == "retest" else "Mastered", "It stuck!" if mode == "retest" else "A retest unlocks in 24 hours to confirm it stuck.")
    else:
        note("warn", "Not there yet", "Missed questions were added to your Review queue. Go back to Learn and try again.")
    goods = [q["options"].index(p) == q["answer"] for q, p in zip(qs, r["picks"])]
    sbw = features.sure_but_wrong(r.get("confs", []), goods)
    if sbw:
        note("warn", f"You were sure but wrong on {sbw} question{'s' if sbw != 1 else ''}", "These are the most important gaps to fix, because you did not know they were there.")
    for q, p, good, cf in zip(qs, r["picks"], goods, r.get("confs", [""] * len(qs))):
        st.markdown(f"**{'Correct' if good else 'Missed'}: {q['q']}**  \nYour answer: {p} (you said: {cf or '-'})  \nCorrect answer: {q['options'][q['answer']]}  \n{q['why']}")
    if st.button("Back to topic", type="primary"):
        S.checks.pop(k, None), S.results.pop(k, None)
        go("hub")


def view_teachback(t, cs):
    c = cur(cs)
    k = f"tb{c['id']}"
    st.subheader(f"Teach it back: {c['name']}")
    st.write("Explain the concept in your own words, as if to a classmate. The tutor grades correctness and completeness.")
    if k not in S.results:
        features.voice_into(f"tbt{c['id']}")
        text = st.text_area("Your explanation", height=180, key=f"tbt{c['id']}")
        if st.button("Grade my explanation", type="primary", disabled=len(text.strip()) < 30):
            with st.spinner("Reading your explanation…"):
                try:
                    r = tutor.grade_explanation(t["title"], c["name"], text, S.lang, S.level, t["material"])
                except Exception as e:
                    return note("error", "Couldn't grade it", str(e))
            db.log(uid(), t["id"], c["id"], "teachback", r["score"] / 100, round(r["score"] / 5))
            S.results[k] = r
            st.rerun()
        if len(text.strip()) < 30:
            st.caption("Write at least a couple of sentences to enable grading.")
    else:
        r = S.results[k]
        st.subheader(f"Score: {r['score']}%")
        if r["got"]:
            note("success", "What you got right", " · ".join(r["got"]))
        if r["missing"]:
            note("warn", "Gaps or errors", " · ".join(r["missing"]))
        if r["tip"]:
            note("info", "How to improve", r["tip"])
    if st.button("Back to topic"):
        S.results.pop(k, None)
        go("hub")


# review
def page_review():
    st.title("Review")
    cs_ = db.card_stats(uid())
    st.caption(f"Every question you miss comes back on a spaced schedule (1, 3, 7, 14, 30 days). Cards so far: {cs_['total']}.")
    ui.show_flash()
    if S.rv:
        q = S.rv["q"]
        note("success", "Correct", "It will come back later.") if S.rv["good"] else note("error", "Not quite", "It will come back in 10 minutes.")
        st.markdown(f"**{q['q']}**  \nYour answer: {S.rv['pick']}  \nCorrect answer: {q['options'][q['answer']]}  \n{q['why']}")
        if st.button("Next card", type="primary"):
            S.rv = None
            st.rerun()
        return
    cards = db.due_cards(uid())
    if not cards:
        return note("info", "Nothing due right now", "Missed questions appear here when they are due for review.")
    c = cards[0]
    q = c["q"]
    st.caption(f"{len(cards)} due · from {c['cname']}")
    with st.form(f"rv{c['id']}", border=False):
        pick = st.radio(q["q"], q["options"], index=None)
        ok = st.form_submit_button("Submit", type="primary")
    if ok:
        if pick is None:
            return note("warn", "Pick an answer", "Choose one option to continue.")
        good = q["options"].index(pick) == q["answer"]
        db.review(c["id"], good, uid())
        db.log(uid(), c["topic_id"], c["concept_id"], "review", 1.0 if good else 0.0, 5 if good else 0)
        S.rv = {"q": q, "pick": pick, "good": good}
        st.rerun()


# report
KIND_LABEL = {"ask": "AI questions", "teach": "Tutor chat", "diagnose": "Diagnoses", "check": "Checks", "retest": "Retests",
              "review": "Reviews", "teachback": "Teach-backs", "mock": "Mock tests", "solve": "Photo problems"}
KIND_COLOR = {"AI questions": "#4966C5", "Tutor chat": "#347F9D", "Diagnoses": "#A9BDE5", "Checks": "#24A078",
              "Retests": "#E0A030", "Reviews": "#347F9D", "Teach-backs": "#8CA3E6", "Mock tests": "#8A6FB0", "Photo problems": "#8FA3B8"}


def page_report():
    st.title("Report")
    ui.show_flash()
    nw = now()
    ts = db.topics(uid())
    allc = [(t, c) for t in ts for c in t["concepts"]]
    if not any(c["pre"] is not None for _, c in allc):
        return note("info", "No progress to report yet", "Finish a diagnosis in Learn and your detailed report will appear here.")
    sm = mastery.summary([c for _, c in allc], nw)
    k = st.columns(5)
    k[0].metric("Concepts tracked", sm["total"])
    k[1].metric("Mastered", sm["mastered"])
    k[2].metric("Before → After", f"{mastery.pct(sm['pre'])} → {mastery.pct(sm['post'])}")
    k[3].metric("Learning gain", mastery.gain_txt(sm["gain"]))
    k[4].metric("Retained", f"{sm['retained']}/{sm['retested']}")

    ev = pd.DataFrame([e for e in db.events(uid()) if e["kind"] != "login"])
    if not ev.empty:
        ev["ts"] = pd.to_datetime(ev["ts"])
        n = ev.groupby("kind").size()
        a = st.columns(4)
        a[0].metric("AI questions asked", int(n.get("ask", 0)))
        a[1].metric("Checks and retests", int(n.get("check", 0) + n.get("retest", 0)))
        a[2].metric("Questions reviewed", int(n.get("review", 0)))
        a[3].metric("Tutor messages sent", int(n.get("teach", 0)))

    st.markdown("### By topic")
    st.dataframe(mastery.topic_rows(ts, nw), hide_index=True)

    st.markdown("### Topic deep-dive")
    titles = {t["id"]: t["title"] for t in ts}
    tid = st.selectbox("Choose a topic", list(titles), format_func=lambda i: titles[i], key="rep_topic")
    t = next(t for t in ts if t["id"] == tid)
    cs = t["concepts"]
    tb = db.best_teachback(uid())
    st.dataframe(pd.DataFrame([{"Concept": c["name"], "Before": _p(c["pre"]), "After": _p(c["post"]), "24h retest": _p(c["retest"]),
                                "Teach-back": _p(tb.get(c["id"])), "Status": mastery.LABEL[mastery.status(c, nw)]} for c in cs]),
                 hide_index=True, column_config={n: st.column_config.ProgressColumn(n, min_value=0, max_value=100, format="%d%%")
                                                 for n in ("Before", "After", "24h retest", "Teach-back")})
    long = [{"Concept": c["name"][:20], "Stage": s, "Score": v} for c in cs
            for s, v in (("Before", _p(c["pre"])), ("After", _p(c["post"])), ("Retest", _p(c["retest"]))) if v is not None]
    if long:
        charts.grouped(pd.DataFrame(long), "Concept", "Stage", "Score", ["Before", "After", "Retest"], [charts.LAV, charts.BERRY, charts.GREEN], height=270)
    scored = [c for c in cs if c["post"] is not None]
    if scored:
        best = max(scored, key=lambda c: (c["post"], c["retest"] or 0))
        weak = min(scored, key=lambda c: (c["post"], c["retest"] or 0))
        b1, b2 = st.columns(2)
        b1.markdown(H(f"<div class='panel'><span class='chip'>Strongest</span><h4 style='margin:.5rem 0 0'>{esc(best['name'])}</h4><p class='small'>After: {mastery.pct(best['post'])}</p></div>"), unsafe_allow_html=True)
        b2.markdown(H(f"<div class='panel'><span class='chip alt'>Focus next</span><h4 style='margin:.5rem 0 0'>{esc(weak['name'])}</h4><p class='small'>After: {mastery.pct(weak['post'])}</p></div>"), unsafe_allow_html=True)

    if not ev.empty:
        st.markdown("### Trends")
        c1, c2 = st.columns(2, gap="large")
        sc = ev[ev["kind"].isin(["check", "retest", "teachback"]) & ev["score"].notna()].copy()
        with c1:
            st.markdown("#### Scores over time")
            if sc.empty:
                st.caption("Take a check to start the trend line.")
            else:
                sc["Score"] = (sc["score"] * 100).round()
                sc["Type"] = sc["kind"].map(KIND_LABEL)
                charts.line(sc[["ts", "Score", "Type"]], "ts", "Score", "Type", ["Checks", "Retests", "Teach-backs"], [charts.BERRY, charts.GREEN, charts.PLUM])
        with c2:
            st.markdown("#### What you spend time on")
            mix = ev.groupby("kind").size()
            charts.pie([(KIND_LABEL.get(kd, kd), int(v), KIND_COLOR.get(KIND_LABEL.get(kd, kd), "#999")) for kd, v in mix.items()])
        st.markdown("#### Activity, last 14 days")
        ev["day"] = ev["ts"].dt.normalize()
        days = pd.date_range(end=pd.Timestamp(nw.date()), periods=14)
        act = ev.groupby("day").size().reindex(days, fill_value=0)
        charts.bars(pd.DataFrame({"Day": [d.strftime("%d %b") for d in days], "Actions": act.values}), "Day", "Actions", height=200)

    features.calibration_section()

    st.markdown("### Memory and review")
    cstat = db.card_stats(uid())
    r1, r2, r3 = st.columns(3)
    r1.metric("Review cards", cstat["total"])
    r2.metric("Due now", cstat["due"])
    r3.metric("Well remembered", cstat["strong"])
    if cstat["per_concept"]:
        st.markdown("#### Where you miss most questions")
        charts.bars(pd.DataFrame({"Concept": [k[:22] for k in cstat["per_concept"]], "Missed": list(cstat["per_concept"].values())}),
                    "Concept", "Missed", color=charts.PLUM, horizontal=True, height=max(120, 38 * len(cstat["per_concept"])))

    st.markdown("### Download")
    d1, d2, d3 = st.columns(3)
    d3.download_button("Weekly summary (Markdown)", features.week_text(), "my_week.md", key="dl_week")
    d1.download_button("Learning-proof report (Markdown)", mastery.report_md(t["title"], cs, nw), f"proof_{t['id']}.md", key="dl_md")
    if not ev.empty:
        d2.download_button("All activity (CSV)", ev.drop(columns=[c for c in ("day",) if c in ev]).to_csv(index=False), "activity.csv", key="dl_csv")


# profile
def _save(fields, title="Saved"):
    e = db.update_profile(uid(), fields)
    if e:
        return note("error", "Please fix this", " ".join(e.values()))
    ui.flash("success", title, "Your profile has been updated.")
    st.rerun()


def page_profile():
    u = db.public(uid())
    ui.show_flash()
    pc = ui.completeness(u)
    joined = datetime.fromisoformat(u["created"]).strftime("%d %b %Y")
    st.markdown(H(f"""<div class='phead reveal'>{ui.avatar(u, 92)}<div><h2>{esc(u['name'])}</h2>
        <p>@{esc(u['username'])} · {esc(u['email'])}</p><p class='small'>Member since {joined}</p></div></div>"""), unsafe_allow_html=True)
    st.progress(pc / 100, text=f"Profile {pc}% complete. Everything beyond the required details is optional.")
    S.setdefault("psec", "Personal")
    st.segmented_control("Profile section", ["Personal", "Contact", "Learning", "Security", "Account"], key="psec", label_visibility="collapsed")
    sec = S.get("psec") or "Personal"

    if sec == "Personal":
        with st.form("pf_personal", border=False):
            name = st.text_input("Full name *", value=u["name"])
            username = st.text_input("Username *", value=u["username"])
            dob = ui.dob_input("Date of birth *", "pf_dob", date.fromisoformat(u["dob"]) if u["dob"] else None)
            bio = st.text_area("About me", value=u["bio"] or "", max_chars=280, height=90)
            if st.form_submit_button("Save changes", type="primary"):
                _save({"name": name, "username": username, "dob": dob, "bio": bio})
        st.markdown("##### Profile photo")
        up = st.file_uploader("Upload a square-ish photo (PNG or JPG)", type=["png", "jpg", "jpeg", "webp"], key="pf_photo")
        p1, p2, _ = st.columns([1, 1, 3])
        if p1.button("Save photo", disabled=up is None, key="savephoto"):
            try:
                db.set_photo(uid(), ui.process_photo(up.getvalue()))
                ui.flash("success", "Photo updated", "Looking good.")
                st.rerun()
            except Exception:
                note("error", "Couldn't read that image", "Try a PNG or JPG file.")
        if p2.button("Remove photo", disabled=not db.photo(uid()), key="rmphoto"):
            db.set_photo(uid(), None)
            ui.flash("success", "Photo removed", "Your initials are shown instead.")
            st.rerun()

    elif sec == "Contact":
        with st.form("pf_contact", border=False):
            email = st.text_input("Email *", value=u["email"] or "")
            mobile = st.text_input("Mobile number", value=u["mobile"] or "", placeholder="9876543210")
            address = st.text_area("Address", value=u["address"] or "", height=100)
            if st.form_submit_button("Save changes", type="primary"):
                _save({"email": email, "mobile": mobile, "address": address})

    elif sec == "Learning":
        opts = sorted(set(INTERESTS) | set(u["interests"]))
        with st.form("pf_learning", border=False):
            ints = st.multiselect("Interests (type to search, or add your own)", opts, default=u["interests"], accept_new_options=True)
            c1, c2 = st.columns(2)
            edu = c1.selectbox("Education", EDUCATION, index=EDUCATION.index(u["education"]) if u["education"] in EDUCATION else 0)
            inst = c2.text_input("School / college", value=u["institution"] or "")
            c3, c4 = st.columns(2)
            langs = list(tutor.LANG)
            lang = c3.selectbox("Default tutor language", langs, index=langs.index(u["lang"]) if u["lang"] in langs else 0)
            level = c4.selectbox("Default level", LEVELS, index=LEVELS.index(u["level"]) if u["level"] in LEVELS else 0)
            if st.form_submit_button("Save changes", type="primary"):
                S["_set_prefs"] = (lang, level)
                _save({"interests": ints, "education": edu, "institution": inst, "lang": lang, "level": level})
        if u["interests"]:
            st.markdown("".join(f"<span class='tag'>{esc(i)}</span>" for i in u["interests"]), unsafe_allow_html=True)

    elif sec == "Security":
        with st.form("pf_pw", border=False):
            cur_pw = st.text_input("Current password", type="password")
            c1, c2 = st.columns(2)
            new = c1.text_input("New password", type="password", help="At least 8 characters, with a letter and a number.")
            new2 = c2.text_input("Confirm new password", type="password")
            if st.form_submit_button("Change password", type="primary"):
                if not db.verify_password(uid(), cur_pw):
                    note("error", "Current password is wrong", "Try again.")
                elif db.password_problem(new):
                    note("warn", "Choose a stronger password", db.password_problem(new))
                elif new != new2:
                    note("warn", "Passwords don't match", "Type the same password in both boxes.")
                else:
                    db.set_password(uid(), new)
                    db.drop_all_tokens(uid(), keep=S.get("token"))
                    ui.flash("success", "Password changed", "Other devices have been signed out.")
                    st.rerun()
        if st.button("Sign out of all other devices", key="allout"):
            db.drop_all_tokens(uid(), keep=S.get("token"))
            note("success", "Done", "Other devices are signed out.")

    else:
        st.markdown("##### Your data")
        st.download_button("Download my data (JSON)", json.dumps(db.export_user(uid()), indent=2, ensure_ascii=False, default=str),
                           "my_neurosensei_data.json", key="dl_me")
        st.markdown("##### Delete account")
        note("warn", "This is permanent", "Your profile, topics, progress and chats are deleted and cannot be recovered.")
        with st.form("pf_del", border=False):
            un = st.text_input("Type your username to confirm")
            pw = st.text_input("Your password", type="password")
            if st.form_submit_button("Delete my account"):
                if un.strip().lower() != u["username"] or not db.verify_password(uid(), pw):
                    note("error", "Couldn't confirm", "Check your username and password.")
                else:
                    db.delete_user(uid())
                    auth.signout(("success", "Account deleted", "Your data has been removed."))