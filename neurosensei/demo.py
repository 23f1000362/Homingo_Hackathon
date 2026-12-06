"""Demo students with sample progress. Added once, only when the database has no students yet.

Sign in as priya / Demo@1234 to see a student with a few weeks of activity.
"""
import json
import random
from datetime import timedelta

import db

PW = "Demo@1234"


def Q(q, options, answer, why):
    return {"q": q, "options": options, "answer": answer, "why": why}


def C(name, q, pre, diag, post=None, post_ago=None, retest=None, retest_ago=None, teachback=None):
    # times are "hours ago"
    return {"name": name, "q": q, "pre": pre, "diag": diag, "post": post, "post_ago": post_ago,
            "retest": retest, "retest_ago": retest_ago, "teachback": teachback}


PHOTO = [
    C("Light-dependent reactions", Q("Where in the chloroplast do the light-dependent reactions take place?",
      ["Stroma", "Thylakoid membranes", "Outer membrane", "Cytoplasm"], 1,
      "Chlorophyll and the electron transport chain sit in the thylakoid membranes. The stroma is where the Calvin cycle runs."),
      1, 285, 1.0, 262, 1.0, 238, (80, 240)),
    C("Calvin cycle", Q("What is the main job of the Calvin cycle?",
      ["Split water to release oxygen", "Capture light energy in chlorophyll", "Use ATP and NADPH to turn CO2 into sugar",
       "Break down glucose to release energy"], 2,
      "The Calvin cycle uses the ATP and NADPH from the light reactions to fix CO2 into sugar. Splitting water happens earlier."),
      0, 285, 0.67, 260, 0.33, 236),
    C("Chlorophyll and pigments", Q("Why do leaves look green?",
      ["Chlorophyll absorbs green light", "Chlorophyll reflects green light", "Leaves make their own green light",
       "Stomata filter out the other colours"], 1,
      "Chlorophyll absorbs mostly red and blue light and reflects green, so green is the colour we see."),
      1, 285, 1.0, 235, 1.0, 210),
    C("Factors affecting the rate", Q("A plant is in bright light but has very little CO2. What limits the rate of photosynthesis?",
      ["Light intensity", "CO2 concentration", "Chlorophyll colour", "Leaf size only"], 1,
      "When light is already plentiful, the scarcest input (here CO2) is the limiting factor."),
      0, 285, 0.67, 210),
]

NEWTON = [
    C("Inertia", Q("A bus suddenly stops and passengers lurch forward. Which idea explains this?",
      ["Inertia", "Friction only", "Gravity", "Action and reaction"], 0,
      "Passengers keep moving forward because an object keeps its state of motion unless a force acts on it."),
      1, 141, 1.0, 120, 1.0, 96, (90, 100)),
    C("F = ma", Q("A 2 kg trolley is pushed with a net force of 6 N. What is its acceleration?",
      ["3 m/s²", "12 m/s²", "0.33 m/s²", "4 m/s²"], 0, "a = F ÷ m = 6 ÷ 2 = 3 m/s²."),
      0, 141, 0.67, 100),
    C("Action and reaction", Q("When you push a wall, the wall pushes back on you. Which law is this?",
      ["First law", "Second law", "Third law", "Law of gravitation"], 2,
      "Forces come in equal and opposite pairs acting on different objects. That is Newton's third law."),
      0, 141, 0.33, 50),
    C("Friction", Q("Which statement about friction is correct?",
      ["It always helps motion", "It acts opposite to the direction of sliding", "It only exists in liquids",
       "It increases when surfaces are polished"], 1,
      "Friction opposes relative motion between surfaces. Polishing usually reduces it."), None, None),
]

BONDING = [
    C("Ionic bonds", Q("Which pair is most likely to form an ionic bond?", ["Na and Cl", "C and H", "O and O", "N and H"], 0,
      "Sodium (a metal) gives an electron to chlorine (a non-metal), making Na+ and Cl-."), 0, 28),
    C("Covalent bonds", Q("In a covalent bond, atoms ...",
      ["transfer electrons completely", "share pairs of electrons", "lose all their electrons", "share protons"], 1,
      "Covalent bonds form when atoms share pairs of electrons."), 1, 28, 1.0, 3),
    C("Metallic bonding", Q("Why do metals conduct electricity?",
      ["Free (delocalised) electrons can move", "Their atoms are charged ions only", "They contain free protons", "They are all magnetic"], 0,
      "A sea of delocalised electrons can move through the metal and carry charge."), None, None),
]

PYTHON = [
    C("Lists", Q("Python mein `len([4, 8, 15])` kya return karta hai?", ["2", "3", "15", "4"], 1,
      "len() list ke items ginta hai. Yahan 3 items hain."), 1, 118, 1.0, 96),
    C("For loops", Q("`for i in range(4):` loop ki body kitni baar chalegi?", ["3 baar", "4 baar", "5 baar", "Kabhi nahi"], 1,
      "range(4) se 0, 1, 2, 3 milte hain, isliye body 4 baar chalti hai."), 0, 118, 0.67, 70),
    C("While loops", Q("`while` loop kab rukta hai?",
      ["Jab uski condition False ho jaye", "Exactly 10 baar chalne ke baad", "Jab file khatam ho", "Kabhi nahi rukta"], 0,
      "while loop tab tak chalta hai jab tak condition True rahe."), 0, 118),
]

FRACTIONS = [
    C("Equivalent fractions", Q("Which fraction is equal to 2/4?", ["1/2", "2/3", "3/4", "1/4"], 0,
      "Divide the top and bottom of 2/4 by 2 and you get 1/2."), 0, 70, 1.0, 40),
    C("Adding fractions", Q("What is 1/4 + 2/4?", ["3/8", "3/4", "2/8", "1/2"], 1,
      "The denominators match, so add the tops and keep the bottom: 3/4."), 1, 70),
    C("Comparing fractions", Q("Which fraction is the largest?", ["1/2", "2/3", "3/8", "1/4"], 1,
      "2/3 is about 0.67, which is more than 1/2, 3/8 and 1/4."), None, None),
]

STUDENTS = [
    {"name": "Priya Sharma", "username": "priya", "email": "priya.demo@example.com", "dob": "2008-03-14",
     "education": "School (Class 11-12)", "institution": "Delhi Public School", "lang": "English", "level": "Intermediate",
     "interests": ["Physics", "Biology", "NEET Preparation"], "bio": "Class 11 student preparing for NEET.",
     "joined": 20, "exam": ("NEET 2027", 150), "goal": 10, "days": list(range(12)), "asks": (1, 3), "review_days": [0, 1, 2, 4, 5, 7],
     "solve_days": [2, 6, 9], "topics": [("Photosynthesis", 288, PHOTO), ("Newton's Laws of Motion", 144, NEWTON), ("Chemical Bonding", 30, BONDING)],
     "mocks": [(9, 0, [2, 1, 2, 1], [2, 3, 2, 3], 540), (3, 1, [3, 2, 3, 1], [3, 3, 3, 3], 610), (1, 1, [3, 3, 2, 3], [3, 3, 3, 3], 480)],
     "chats": [
         (8, [("user", "Why are leaves green?"),
              ("assistant", "Leaves look green because chlorophyll absorbs mostly red and blue light and reflects green light back to your eyes.\n\n"
                            "In autumn some trees stop making chlorophyll, so the yellow and orange pigments underneath become visible.")]),
         (3, [("user", "Explain Newton's third law with an everyday example."),
              ("assistant", "Newton's third law says forces come in pairs: if object A pushes on object B, then B pushes back on A with an equal "
                            "force in the opposite direction.\n\n**Everyday example:** when you jump from a small boat onto the shore, you push the "
                            "boat backwards and the boat pushes you forwards. That is why the boat drifts away as you leap.\n\n"
                            "**Check yourself:** when you push a wall, does the wall push back? Which object feels each force?"),
              ("user", "Yes, the wall pushes back on my hand. So the two forces act on different objects?"),
              ("assistant", "Exactly. The pair acts on *different* objects (your hand and the wall), which is why the two forces don't cancel out. "
                            "Want a short quiz on this?")])],
     "tutor": (1, 1, [("assistant", "Let's start with F = ma. If you push a 2 kg trolley with a net force of 6 N, how do you think its motion changes?"),
                      ("user", "It speeds up?"),
                      ("assistant", "Yes, it accelerates. The net force and the mass decide how quickly. Using a = F ÷ m, what acceleration do you get?"),
                      ("user", "6 divided by 2, so 3 m/s²."),
                      ("assistant", "Correct, 3 m/s². Now, what would happen to the acceleration if the mass doubled to 4 kg with the same force?")])},
    {"name": "Arjun Mehta", "username": "arjun", "email": "arjun.demo@example.com", "dob": "2004-09-02",
     "education": "Undergraduate", "institution": "Pune Institute of Technology", "lang": "Hinglish", "level": "Beginner",
     "interests": ["Python", "Data Structures"], "bio": "Learning Python for placements.", "joined": 6, "exam": None, "goal": 10,
     "days": [0, 1, 2, 3], "asks": (1, 2), "review_days": [1, 3], "solve_days": [], "topics": [("Python Lists and Loops", 120, PYTHON)],
     "mocks": [], "chats": [
         (2, [("user", "for loop ka simple example do"),
              ("assistant", "Ye lo ek simple example:\n\n```python\nfor i in range(3):\n    print(i)\n```\n\nYe 0, 1, 2 print karega. "
                            "range(3) se 3 numbers milte hain: 0, 1 aur 2.")])], "tutor": None},
    {"name": "Meera Iyer", "username": "meera", "email": "meera.demo@example.com", "dob": "2010-06-21",
     "education": "School (Class 9-10)", "institution": "Chennai Public School", "lang": "English", "level": "Beginner",
     "interests": ["Mathematics"], "bio": "", "joined": 4, "exam": None, "goal": 6, "days": [0, 2, 3], "asks": (1, 2),
     "review_days": [2], "solve_days": [3], "topics": [("Fractions", 72, FRACTIONS)], "mocks": [], "chats": [], "tutor": None},
    {"name": "Kabir Singh", "username": "kabir", "email": "kabir.demo@example.com", "dob": "2006-12-05",
     "education": "Diploma", "institution": "", "lang": "English", "level": "Beginner", "interests": [], "bio": "",
     "joined": 1, "exam": None, "goal": 10, "days": [], "asks": (0, 0), "review_days": [], "solve_days": [], "topics": [],
     "mocks": [], "chats": [], "tutor": None},
]

EV = "insert into events(user_id,topic_id,concept_id,kind,score,xp,ts) values(?,?,?,?,?,?,?)"
AN = "insert into answers(user_id,topic_id,concept_id,mode,conf,correct,ts) values(?,?,?,?,?,?,?)"
CARD = "insert into cards(user_id,topic_id,concept_id,qjson,due,reps) values(?,?,?,?,?,?)"
MSG = "insert into msgs(user_id,scope,role,content,ts) values(?,?,?,?,?)"
CHAT = "insert into chats(concept_id,role,content,ts) values(?,?,?,?)"


def seed():
    rng = random.Random(11)
    now = db._now()
    ago = lambda h: db.iso(now - timedelta(hours=h))

    def at(days, hour):
        t = (now - timedelta(days=days)).replace(hour=hour, minute=rng.randint(0, 59), second=0, microsecond=0)
        return db.iso(min(t, now - timedelta(minutes=5)))

    def conf(good):
        r = rng.random()
        if good:
            return "Sure" if r < .6 else ("Maybe" if r < .9 else "Guess")
        return "Sure" if r < .3 else ("Maybe" if r < .65 else "Guess")

    for s in STUDENTS:
        uid, err = db.create_user({**{k: s[k] for k in ("name", "username", "email", "dob", "education", "institution",
                                                          "lang", "level", "interests", "bio")}, "password": PW})
        if err:
            continue
        stm = [("update users set created=? where id=?", (ago(24 * s["joined"]), uid))]
        if s["exam"]:
            stm.append(("update users set exam_name=?, exam_date=?, daily_goal=? where id=?",
                        (s["exam"][0], (now.date() + timedelta(days=s["exam"][1])).isoformat(), s["goal"], uid)))
        else:
            stm.append(("update users set daily_goal=? where id=?", (s["goal"], uid)))
        logins = [ago(24 * s["joined"] - 1)] if not s["days"] else []
        tids = []

        # topics and what the student did in each
        for title, h_ago, items in s["topics"]:
            tid = db.ex("insert into topics(user_id,title,material,created) values(?,?,?,?)", (uid, title, "", ago(h_ago)))
            tids.append(tid)
            for c in items:
                cid = db.ex("insert into concepts(topic_id,name,diag,seen) values(?,?,?,?)",
                            (tid, c["name"], json.dumps(c["q"], ensure_ascii=False), json.dumps([c["q"]["q"]], ensure_ascii=False)))
                c["id"] = cid
                good = c["pre"] == 1
                pick = c["q"]["options"][c["q"]["answer"] if good else (c["q"]["answer"] + 1) % 4]
                if c["pre"] is not None:
                    stm.append((EV, (uid, tid, cid, "diagnose", float(c["pre"]), 0, ago(c["diag"]))))
                    stm.append((AN, (uid, tid, cid, "diagnose", conf(good), int(good), ago(c["diag"]))))
                if c["post"] is not None:
                    for k in (2, 3):
                        stm.append((EV, (uid, tid, cid, "teach", None, 2, ago(c["post_ago"] + k))))
                    stm.append((EV, (uid, tid, cid, "check", c["post"], round(c["post"] * 30) + 20, ago(c["post_ago"]))))
                    for i in range(3):
                        stm.append((AN, (uid, tid, cid, "check", *(lambda g: (conf(g), int(g)))(i < round(c["post"] * 3)), ago(c["post_ago"]))))
                if c["retest"] is not None:
                    stm.append((EV, (uid, tid, cid, "retest", c["retest"], round(c["retest"] * 30), ago(c["retest_ago"]))))
                    for i in range(3):
                        stm.append((AN, (uid, tid, cid, "retest", *(lambda g: (conf(g), int(g)))(i < round(c["retest"] * 3)), ago(c["retest_ago"]))))
                if c["teachback"]:
                    stm.append((EV, (uid, tid, cid, "teachback", c["teachback"][0] / 100, round(c["teachback"][0] / 5), ago(c["teachback"][1]))))
                post_at = ago(c["post_ago"]) if c["post"] is not None else None
                stm.append(("update concepts set pre=?, pre_choice=?, post=?, post_at=?, retest=? where id=?",
                            (None if c["pre"] is None else float(c["pre"]), pick if c["pre"] is not None else None,
                             c["post"], post_at, c["retest"], cid)))
                blob = json.dumps(c["q"], ensure_ascii=False, sort_keys=True)
                if c["pre"] == 0:      # missed in the diagnosis, so it waits in the review queue
                    stm.append((CARD, (uid, tid, cid, blob, ago(rng.randint(2, 30)), 0)))
                elif c["retest"] is not None and c["retest"] >= .66:
                    stm.append((CARD, (uid, tid, cid, blob, db.iso(now + timedelta(days=rng.randint(7, 20))), 3)))

        # mock tests
        for d, ti, right, total, secs in s["mocks"]:
            title, _, items = s["topics"][ti]
            by = {c["name"]: [right[i], total[i]] for i, c in enumerate(items[:len(right)])}
            score = sum(right) / sum(total)
            ts = at(d, 17)
            stm.append(("insert into mocks(user_id,topic_id,ts,score,total,secs,detail) values(?,?,?,?,?,?,?)",
                        (uid, tids[ti], ts, score, sum(total), secs, json.dumps(by, ensure_ascii=False))))
            stm.append((EV, (uid, tids[ti], None, "mock", score, round(score * 40), ts)))

        # day by day activity so streaks, XP and the weekly summary have something to show
        for d in s["days"]:
            logins.append(at(d, rng.randint(8, 20)))
            for _ in range(rng.randint(*s["asks"])):
                stm.append((EV, (uid, None, None, "ask", None, 1, at(d, rng.randint(8, 21)))))
            if d in s["review_days"]:
                for _ in range(rng.randint(2, 3)):
                    good = rng.random() < .75
                    stm.append((EV, (uid, None, None, "review", 1.0 if good else 0.0, 5 if good else 0, at(d, rng.randint(18, 21)))))
            if d in s["solve_days"]:
                stm.append((EV, (uid, None, None, "solve", None, 5, at(d, 19))))
        for t in logins:
            stm.append((EV, (uid, None, None, "login", None, 0, t)))
        if logins:
            last = max(logins)
            stm.append(("update users set login_count=?, last_login=?, last_seen=? where id=?",
                        (len(logins), last, last if s["username"] != "priya" else db.iso(now - timedelta(minutes=12)), uid)))

        # saved study chats and one tutor conversation
        for d, msgs in s["chats"]:
            when = now - timedelta(days=d)
            scope = f"study:{int(when.timestamp() * 1000)}"
            for i, (role, text) in enumerate(msgs):
                stm.append((MSG, (uid, scope, role, text, db.iso(when + timedelta(minutes=i)))))
        if s["tutor"]:
            ti, ci, msgs = s["tutor"]
            cid = s["topics"][ti][2][ci]["id"]
            for i, (role, text) in enumerate(msgs):
                stm.append((CHAT, (cid, role, text, ago(99 - i))))
        db._many(stm)