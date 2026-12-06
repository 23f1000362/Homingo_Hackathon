"""Mastery status, summaries and the learning-proof report."""
from datetime import datetime, timedelta
from statistics import mean

PASS = 0.66        # 2 of 3 on a fresh check
RETEST_H = 24
DONE = ("mastered", "retest_due", "retained")
LEARN = ("to_learn", "needs_work", "forgotten")
LABEL = {"to_learn": "Needs learning", "to_verify": "Verify with a check", "needs_work": "Not yet",
         "mastered": "Mastered", "retest_due": "Retest due", "retained": "Retained", "forgotten": "Forgotten"}
TONE = {"to_learn": "bad", "to_verify": "idle", "needs_work": "warn", "mastered": "ok",
        "retest_due": "warn", "retained": "ok", "forgotten": "bad"}
GROUP = {"mastered": "Mastered", "retained": "Mastered", "retest_due": "Retest due", "to_verify": "In progress",
         "needs_work": "In progress", "to_learn": "Needs learning", "forgotten": "Needs learning"}
GROUP_COLOR = {"Mastered": "#2E8B6A", "Retest due": "#6B4C8A", "In progress": "#E0A030", "Needs learning": "#B5306A"}


def pct(x):
    return "-" if x is None else f"{round(x * 100)}%"


def gain_txt(g):
    return "-" if g is None else f"{round(g * 100):+d} pts"


def status(c, nw):
    if c["pre"] is None:
        return "to_verify"
    if c["post"] is None:
        return "to_learn" if c["pre"] == 0 else "to_verify"
    if c["post"] < PASS:
        return "needs_work"
    if c["retest"] is None:
        waited = nw - datetime.fromisoformat(c["post_at"])
        return "retest_due" if waited >= timedelta(hours=RETEST_H) else "mastered"
    return "retained" if c["retest"] >= PASS else "forgotten"


def summary(cs, nw):
    done = [c for c in cs if c["post"] is not None and c["pre"] is not None]
    pre = mean(c["pre"] for c in done) if done else None
    post = mean(c["post"] for c in done) if done else None
    sts = [status(c, nw) for c in cs]
    return {"total": len(cs), "mastered": sum(s in DONE for s in sts), "pre": pre, "post": post,
            "gain": None if pre is None else post - pre,
            "retested": sum(c["retest"] is not None for c in cs), "retained": sts.count("retained")}


def rows(cs, nw):
    return [{"Concept": c["name"], "Before": pct(c["pre"]), "After": pct(c["post"]),
             "24h retest": pct(c["retest"]), "Status": LABEL[status(c, nw)]} for c in cs]


def topic_rows(ts, nw):
    out = []
    for t in ts:
        s = summary(t["concepts"], nw)
        out.append({"Topic": t["title"], "Mastered": f"{s['mastered']}/{s['total']}", "Before": pct(s["pre"]),
                    "After": pct(s["post"]), "Gain": gain_txt(s["gain"]), "Retained": f"{s['retained']}/{s['retested']}"})
    return out


def report_md(title, cs, nw):
    s = summary(cs, nw)
    lines = [f"# Learning proof: {title}", "",
             f"- Concepts mastered: {s['mastered']}/{s['total']}",
             f"- Average before: {pct(s['pre'])}, after: {pct(s['post'])}, gain: {gain_txt(s['gain'])}",
             f"- Retained at 24h retest: {s['retained']}/{s['retested']}", "",
             "| Concept | Before | After | 24h retest | Status |", "|---|---|---|---|---|"]
    lines += [f"| {r['Concept']} | {r['Before']} | {r['After']} | {r['24h retest']} | {r['Status']} |" for r in rows(cs, nw)]
    lines += ["", "Before = diagnostic question. After = new questions never shown before. Retest = again after 24h."]
    return "\n".join(lines)
