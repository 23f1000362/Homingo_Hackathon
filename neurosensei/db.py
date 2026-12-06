"""SQLite storage for NeuroSensei: accounts, sessions, topics, activity, review cards, admin log."""
import base64, hashlib, hmac, json, os, re, secrets, sqlite3, threading
from datetime import date, datetime, timedelta
from pathlib import Path
import time
import tz
import mastery

PATH = Path(os.getenv("DB_PATH", "data/neurosensei.db"))
# with these two set, data lives in Turso (hosted) and survives every redeploy; without them it uses the local file
TURSO_URL = os.getenv("TURSO_DATABASE_URL", "").strip()
TURSO_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "").strip()
USE_TURSO = bool(TURSO_URL and TURSO_TOKEN)
STEPS = [1, 3, 7, 14, 30]          # review gaps in days
MAX_FAILS, LOCK_MIN = 5, 5          # wrong tries allowed, then locked for LOCK_MIN minutes
FOREVER = "9999-12-31T00:00:00"
DEFAULT_ADMIN_PW = "ChangeMe@123"

SCHEMA = """
create table if not exists users(id integer primary key, name text, salt text, pin text, created text, offset_h integer default 0);
create table if not exists topics(id integer primary key, user_id integer, title text, material text, created text);
create table if not exists concepts(id integer primary key, topic_id integer, name text, diag text, pre real, pre_choice text, post real, post_at text, retest real, seen text default '[]');
create table if not exists chats(id integer primary key, concept_id integer, role text, content text, ts text);
create table if not exists events(id integer primary key, user_id integer, topic_id integer, concept_id integer, kind text, score real, xp integer, ts text);
create table if not exists cards(id integer primary key, user_id integer, topic_id integer, concept_id integer, qjson text, due text, reps integer default 0);
create table if not exists msgs(id integer primary key, user_id integer, scope text, role text, content text, ts text);
create table if not exists sessions(token text primary key, user_id integer, expires text);
create table if not exists admin_log(id integer primary key, admin_id integer, action text, target text, detail text, ts text);
create table if not exists answers(id integer primary key, user_id integer, topic_id integer, concept_id integer, mode text, conf text, correct integer, ts text);
create table if not exists mocks(id integer primary key, user_id integer, topic_id integer, ts text, score real, total integer, secs integer, detail text);
"""
USER_COLS = {"username": "text", "email": "text", "dob": "text", "mobile": "text", "address": "text", "bio": "text",
             "education": "text", "institution": "text", "lang": "text default 'English'", "level": "text default 'Beginner'",
             "interests": "text default '[]'", "photo": "blob", "role": "text default 'student'", "last_login": "text",
             "login_count": "integer default 0", "last_seen": "text", "suspended_until": "text", "suspend_reason": "text",
             "fail_count": "integer default 0", "locked_until": "text",
             "exam_name": "text", "exam_date": "text", "daily_goal": "integer default 10"}
PUB = ("id,name,username,email,dob,mobile,address,bio,education,institution,lang,level,interests,role,created,"
       "last_login,last_seen,login_count,suspended_until,suspend_reason,offset_h")
USER_RE = re.compile(r"^[a-z0-9_.]{3,24}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
MOBILE_RE = re.compile(r"^\+?[0-9]{10,13}$")


def _now():
    return tz.now()


def iso(d):
    return d.isoformat(timespec="seconds")


def _conn():
    PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(PATH, timeout=10)
    c.row_factory = sqlite3.Row
    return c


# turso over plain https, so no extra package is needed
_tl = threading.local()


def _arg(v):
    if v is None:
        return {"type": "null"}
    if isinstance(v, bool):
        return {"type": "integer", "value": str(int(v))}
    if isinstance(v, int):
        return {"type": "integer", "value": str(v)}
    if isinstance(v, float):
        return {"type": "float", "value": v}
    if isinstance(v, (bytes, bytearray, memoryview)):
        return {"type": "blob", "base64": base64.b64encode(bytes(v)).decode()}
    if hasattr(v, "isoformat"):
        return {"type": "text", "value": v.isoformat()}
    return {"type": "text", "value": str(v)}


def _val(c):
    t = c.get("type")
    if t == "null":
        return None
    if t == "integer":
        return int(c["value"])
    if t == "float":
        return float(c["value"])
    if t == "blob":
        b = c.get("base64", "")
        return base64.b64decode(b + "=" * (-len(b) % 4))
    return c.get("value")


def _turso(stmts):
    """Runs statements in one round trip. Returns [(rows, last_insert_id)] in the same order."""
    import requests
    ses = getattr(_tl, "ses", None)
    if ses is None:
        ses = _tl.ses = requests.Session()
    url = TURSO_URL.replace("libsql://", "https://", 1).rstrip("/") + "/v2/pipeline"
    body = {"requests": [{"type": "execute", "stmt": {"sql": sql, "args": [_arg(a) for a in args]}} for sql, args in stmts]
            + [{"type": "close"}]}
    r, last = None, None
    for k in range(3):
        try:
            r = ses.post(url, json=body, headers={"Authorization": f"Bearer {TURSO_TOKEN}"}, timeout=(5, 30))
        except requests.ConnectionError as e:     # nothing was sent, safe to try again
            last = e
            time.sleep(0.5 * (k + 1))
            continue
        except requests.RequestException as e:
            raise RuntimeError(f"Database did not answer: {e}")
        if r.status_code in (502, 503, 504) and k < 2:
            time.sleep(0.5 * (k + 1))
            continue
        break
    if r is None:
        raise RuntimeError(f"Could not reach the database: {last}")
    if r.status_code != 200:
        raise RuntimeError(f"Database error {r.status_code}: {r.text[:200]}")
    out = []
    for res in r.json()["results"][:len(stmts)]:
        if res["type"] == "error":
            msg = res["error"].get("message", "database error")
            raise (sqlite3.IntegrityError if "constraint" in msg.lower() else RuntimeError)(msg)
        res = res["response"]["result"]
        names = [c["name"] for c in res["cols"]]
        rows = [dict(zip(names, (_val(c) for c in row))) for row in res["rows"]]
        lid = res.get("last_insert_rowid")
        out.append((rows, int(lid) if lid not in (None, "") else None))
    return out


def q(sql, args=(), one=False):
    if USE_TURSO:
        rows = _turso([(sql, args)])[0][0]
        return (rows[0] if rows else None) if one else rows
    c = _conn()
    try:
        rows = [dict(r) for r in c.execute(sql, args).fetchall()]
        return (rows[0] if rows else None) if one else rows
    finally:
        c.close()


def ex(sql, args=()):
    if USE_TURSO:
        return _turso([(sql, args)])[0][1]
    c = _conn()
    try:
        cur = c.execute(sql, args)
        c.commit()
        return cur.lastrowid
    finally:
        c.close()


def _many(stmts):
    """Many writes at once (100 per round trip on Turso)."""
    if USE_TURSO:
        for i in range(0, len(stmts), 100):
            _turso(stmts[i:i + 100])
        return
    c = _conn()
    try:
        for sql, args in stmts:
            c.execute(sql, args)
        c.commit()
    finally:
        c.close()


_READY = False
_INIT_LOCK = threading.Lock()


def init():
    global _READY
    if _READY:
        return
    with _INIT_LOCK:
        if _READY:
            return
        _setup()
        _READY = True


def _setup():
    _many([(st, ()) for st in (x.strip() for x in SCHEMA.split(";")) if st])
    have = {r["name"] for r in q("pragma table_info(users)")}
    stmts = [(f"alter table users add column {col} {typ}", ()) for col, typ in USER_COLS.items() if col not in have]
    stmts += [("update users set username=lower(replace(name,' ','')) where username is null or username=''", ()),
              ("update users set role='student' where role is null or role=''", ())]
    _many(stmts)
    for stmt in ("create unique index if not exists ux_username on users(username)",
                 "create unique index if not exists ux_email on users(lower(email)) where email is not null and email!=''"):
        try:
            ex(stmt)
        except sqlite3.IntegrityError:
            pass
    if not q("select id from users where role='admin'", one=True):
        salt = secrets.token_hex(8)
        pw = os.getenv("ADMIN_PASSWORD", DEFAULT_ADMIN_PW)
        ex("insert into users(name,salt,pin,created,username,email,role) values(?,?,?,?,?,?,'admin')",
           ("Administrator", salt, _hash(pw, salt), iso(_now()), os.getenv("ADMIN_USERNAME", "admin").lower(),
            os.getenv("ADMIN_EMAIL", "admin@neurosensei.local")))
    # sample students so a brand new database never looks empty (set SEED_DEMO=0 to turn off)
    if os.getenv("SEED_DEMO", "1") != "0" and not q("select id from users where role='student' limit 1", one=True):
        try:
            import demo
            demo.seed()
        except Exception as e:
            print("demo data was not added:", e)


def demo_ready():
    """True when the demo student exists, so the sign-in page can mention it."""
    return taken("email", "priya.demo@example.com")



# passwords, validation
def _hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120_000).hex()


def norm_user(s):
    return re.sub(r"\s+", "", (s or "").strip().lower())


def taken(field, value, exclude=None):
    col = "lower(email)" if field == "email" else "username"
    return bool(q(f"select id from users where {col}=? and id is not ?", (value, exclude), one=True))


def _age(d):
    t = tz.today()
    return t.year - d.year - ((t.month, t.day) < (d.month, d.day))


COMMON_PW = {"password", "password1", "password123", "12345678", "123456789", "1234567890", "qwerty123", "qwertyuiop",
             "11111111", "abcd1234", "admin123", "welcome1", "iloveyou1", "letmein123"}


def password_problem(pw):
    """Returns a message if the password is not allowed, else None."""
    pw = pw or ""
    if len(pw) < 8:
        return "Use at least 8 characters."
    if len(pw) > 128:
        return "Use 128 characters or fewer."
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return "Add at least one letter and one number."
    if pw.lower() in COMMON_PW:
        return "That password is too common. Pick something harder to guess."
    return None


def check_fields(f, uid=None):
    """Return {field: message} for anything invalid."""
    e = {}
    if len((f.get("name") or "").strip()) < 2:
        e["name"] = "Enter your full name."
    un = norm_user(f.get("username"))
    if not USER_RE.match(un):
        e["username"] = "Use 3-24 characters: letters, numbers, dot or underscore."
    elif taken("username", un, uid):
        e["username"] = "That username is already taken."
    em = (f.get("email") or "").strip().lower()
    if not EMAIL_RE.match(em):
        e["email"] = "Enter a valid email address."
    elif taken("email", em, uid):
        e["email"] = "That email is already registered."
    d = f.get("dob")
    try:
        d = d if isinstance(d, date) else date.fromisoformat(str(d))
        if d >= tz.today() or _age(d) > 110:
            e["dob"] = "That date of birth doesn't look right."
    except (TypeError, ValueError):
        e["dob"] = "Select your date of birth."
    mob = (f.get("mobile") or "").replace(" ", "")
    if mob and not MOBILE_RE.match(mob):
        e["mobile"] = "Enter 10 to 13 digits (country code optional)."
    return e


def _clean(f):
    out = {"name": (f.get("name") or "").strip(), "username": norm_user(f.get("username")),
           "email": (f.get("email") or "").strip().lower(),
           "dob": (f["dob"].isoformat() if isinstance(f.get("dob"), date) else str(f.get("dob") or "")),
           "mobile": (f.get("mobile") or "").replace(" ", ""), "address": (f.get("address") or "").strip(),
           "bio": (f.get("bio") or "").strip(), "education": f.get("education") or "Not specified",
           "institution": (f.get("institution") or "").strip(), "lang": f.get("lang") or "English",
           "level": f.get("level") or "Beginner",
           "interests": json.dumps(sorted({str(i).strip() for i in (f.get("interests") or []) if str(i).strip()}), ensure_ascii=False)}
    return {k: v for k, v in out.items() if k in f}


def create_user(f):
    """f needs name, username, email, dob, password. Returns (uid, None) or (None, {field: msg})."""
    e = check_fields(f)
    bad_pw = password_problem(f.get("password"))
    if bad_pw:
        e["password"] = bad_pw
    if e:
        return None, e
    c = _clean({**{"education": "Not specified", "lang": "English", "level": "Beginner", "interests": []}, **f})
    salt = secrets.token_hex(8)
    cols = list(c)
    uid = ex(f"insert into users(salt,pin,created,role,{','.join(cols)}) values(?,?,?,'student',{','.join('?' * len(cols))})",
             (salt, _hash(f["password"], salt), iso(_now()), *[c[k] for k in cols]))
    return uid, None


def update_profile(uid, f):
    """Partial update with validation. Returns {field: msg} or None."""
    cur = public(uid)
    e = check_fields({**cur, **f}, uid)
    e = {k: v for k, v in e.items() if k in f}
    if e:
        return e
    c = _clean(f)
    ex(f"update users set {','.join(k + '=?' for k in c)} where id=?", (*c.values(), uid))
    return None


def public(uid):
    u = q(f"select {PUB} from users where id=?", (uid,), one=True)
    if u:
        u["interests"] = json.loads(u.get("interests") or "[]")
    return u


def photo(uid):
    r = q("select photo from users where id=?", (uid,), one=True)
    return r["photo"] if r and r["photo"] else None


def set_photo(uid, data):
    ex("update users set photo=? where id=?", (data, uid))


def verify_password(uid, pw):
    u = q("select salt,pin from users where id=?", (uid,), one=True)
    return bool(u) and hmac.compare_digest(_hash(pw, u["salt"]), u["pin"])


def set_password(uid, pw):
    salt = secrets.token_hex(8)
    ex("update users set salt=?, pin=?, fail_count=0, locked_until=null where id=?", (salt, _hash(pw, salt), uid))


def is_suspended(u):
    s = u.get("suspended_until")
    return bool(s) and datetime.fromisoformat(s) > _now()


_GHOST = {}   # failed tries for usernames that don't exist


def _locked_until(u, ident):
    until = u["locked_until"] if u else _GHOST.get(ident, (0, None))[1]
    return until if until and datetime.fromisoformat(until) > _now() else None


def _fail(u, ident):
    """Count a wrong try. Gives ("locked", until) or ("bad", tries_left)."""
    until = iso(_now() + timedelta(minutes=LOCK_MIN))
    n = ((u["fail_count"] or 0) if u else _GHOST.get(ident, (0, None))[0]) + 1
    if n >= MAX_FAILS:
        if u:
            ex("update users set fail_count=0, locked_until=? where id=?", (until, u["id"]))
        else:
            _GHOST[ident] = (0, until)
        return "locked", until
    if u:
        ex("update users set fail_count=? where id=?", (n, u["id"]))
    else:
        _GHOST[ident] = (n, None)
    return "bad", MAX_FAILS - n


def authenticate(ident, pw):
    """Returns (user, None) or (None, (code, info)). code is bad, locked or suspended; for bad, info is tries left."""
    ident = ident.strip().lower()
    u = q("select * from users where username=? or lower(email)=?", (ident, ident), one=True)
    is_admin = bool(u) and u["role"] == "admin"
    if not is_admin:
        until = _locked_until(u, ident)
        if until:
            return None, ("locked", until)
    if not u:
        return None, _fail(None, ident)
    if not hmac.compare_digest(_hash(pw, u["salt"]), u["pin"]):
        if is_admin:
            time.sleep(2)          # slow down admin guesses, admin is never locked
            return None, ("bad", None)
        return None, _fail(u, ident)
    if u["role"] != "admin" and is_suspended(u):
        return None, ("suspended", {"until": u["suspended_until"], "reason": u["suspend_reason"]})
    ex("update users set fail_count=0, locked_until=null, last_login=?, last_seen=?, login_count=coalesce(login_count,0)+1 where id=?",
       (iso(_now()), iso(_now()), u["id"]))
    log(u["id"], None, None, "login", None, 0)
    return public(u["id"]), None


def reset_password(ident, email, dob, new_pw):
    """Reset needs username/email, email and date of birth to match."""
    bad_pw = password_problem(new_pw)
    if bad_pw:
        return bad_pw
    ident = ident.strip().lower()
    u = q("select * from users where (username=? or lower(email)=?) and role='student'", (ident, ident), one=True)
    d = dob.isoformat() if isinstance(dob, date) else str(dob)
    if _locked_until(u, ident):
        return f"Too many attempts. Please wait about {LOCK_MIN} minutes and try again."
    if not u or (u["email"] or "").lower() != email.strip().lower() or u["dob"] != d:
        code, info = _fail(u, ident)
        if code == "locked":
            return f"Too many attempts. Recovery is paused for {LOCK_MIN} minutes."
        return f"Those details don't match any account. You have {info} attempt{'s' if info != 1 else ''} left."
    set_password(u["id"], new_pw)
    drop_all_tokens(u["id"])
    return None


def touch(uid):
    ex("update users set last_seen=? where id=? and (last_seen is null or last_seen<?)",
       (iso(_now()), uid, iso(_now() - timedelta(seconds=60))))


# sessions ("keep me signed in")
def _th(t):
    return hashlib.sha256((t or "").encode()).hexdigest()


def make_token(uid, days=7):
    """Returns the raw token for the browser. Only its hash is stored."""
    t = secrets.token_urlsafe(24)
    ex("insert into sessions(token,user_id,expires) values(?,?,?)", (_th(t), uid, iso(_now() + timedelta(days=days))))
    return t


def user_by_token(t):
    r = q("select user_id from sessions where token=? and expires>?", (_th(t), iso(_now())), one=True)
    u = public(r["user_id"]) if r else None
    return u if u and (u["role"] == "admin" or not is_suspended(u)) else None


def drop_token(t):
    ex("delete from sessions where token=?", (_th(t),))


def drop_all_tokens(uid, keep=None):
    ex("delete from sessions where user_id=? and token is not ?", (uid, _th(keep) if keep else None))


# admin actions
def suspend(uid, days, reason=""):
    until = FOREVER if days is None else iso(_now() + timedelta(days=days))
    ex("update users set suspended_until=?, suspend_reason=? where id=? and role='student'", (until, reason.strip(), uid))
    drop_all_tokens(uid)


def reinstate(uid):
    ex("update users set suspended_until=null, suspend_reason=null where id=?", (uid,))


def delete_user(uid):
    ex("delete from chats where concept_id in (select c.id from concepts c join topics t on t.id=c.topic_id where t.user_id=?)", (uid,))
    ex("delete from concepts where topic_id in (select id from topics where user_id=?)", (uid,))
    for t in ("topics", "events", "cards", "msgs", "sessions", "answers", "mocks"):
        ex(f"delete from {t} where user_id=?", (uid,))
    ex("delete from users where id=? and role='student'", (uid,))


def alog(admin_id, action, target, detail=""):
    ex("insert into admin_log(admin_id,action,target,detail,ts) values(?,?,?,?,?)", (admin_id, action, target, detail, iso(_now())))


def students():
    return q("select id,name,username,email,created,last_login,last_seen,login_count,suspended_until,suspend_reason "
             "from users where role='student' order by id desc")


def usage(uid):
    """Counts only. Never returns chat text, topics, answers or scores."""
    k = {r["kind"]: r["n"] for r in q("select kind,count(*) n from events where user_id=? group by kind", (uid,))}
    return {"Sign-ins": k.get("login", 0), "AI questions": k.get("ask", 0),
            "Topics started": q("select count(*) n from topics where user_id=?", (uid,), one=True)["n"],
            "Diagnoses": k.get("diagnose", 0), "Checks": k.get("check", 0), "Retests": k.get("retest", 0),
            "Reviews": k.get("review", 0), "Mock tests": k.get("mock", 0), "Photo problems": k.get("solve", 0), "Tutor messages": k.get("teach", 0), "Teach-backs": k.get("teachback", 0),
            "XP": xp(uid), "Day streak": streak(uid)}


# learning data
def clock(uid):
    r = q("select offset_h from users where id=?", (uid,), one=True)
    return _now() + timedelta(hours=(r or {}).get("offset_h") or 0)


def shift(uid, hours):
    ex("update users set offset_h=coalesce(offset_h,0)+? where id=?", (hours, uid))


def add_topic(uid, title, material, items):
    tid = ex("insert into topics(user_id,title,material,created) values(?,?,?,?)", (uid, title, material, iso(clock(uid))))
    for it in items:
        ex("insert into concepts(topic_id,name,diag,seen) values(?,?,?,?)",
           (tid, it["name"], json.dumps(it["question"], ensure_ascii=False), json.dumps([it["question"]["q"]], ensure_ascii=False)))
    return tid


def delete_topic(uid, tid):
    ex("delete from chats where concept_id in (select id from concepts where topic_id=?)", (tid,))
    ex("delete from cards where user_id=? and topic_id=?", (uid, tid))
    ex("delete from concepts where topic_id=?", (tid,))
    ex("delete from topics where id=? and user_id=?", (tid, uid))


def concepts(tid):
    rows = q("select * from concepts where topic_id=? order by id", (tid,))
    for r in rows:
        r["diag"], r["seen"] = json.loads(r["diag"]), json.loads(r["seen"])
    return rows


def topics(uid):
    ts = q("select * from topics where user_id=? order by id desc", (uid,))
    for t in ts:
        t["concepts"] = concepts(t["id"])
    return ts


def upd(cid, **kw):
    kw = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in kw.items()}
    ex(f"update concepts set {', '.join(k + '=?' for k in kw)} where id=?", (*kw.values(), cid))


def chat(cid):
    return q("select role, content from chats where concept_id=? order by id", (cid,))


def add_msg(cid, role, content):
    ex("insert into chats(concept_id,role,content,ts) values(?,?,?,?)", (cid, role, content, iso(_now())))


def pop_msg(cid):
    ex("delete from chats where id=(select max(id) from chats where concept_id=?)", (cid,))


def say(uid, scope, role, content):
    ex("insert into msgs(user_id,scope,role,content,ts) values(?,?,?,?,?)", (uid, scope, role, content, iso(_now())))


def history(uid, scope, limit=60):
    return q("select role,content from (select id,role,content from msgs where user_id=? and scope=? order by id desc limit ?) order by id",
             (uid, scope, limit))


def clear_history(uid, scope):
    ex("delete from msgs where user_id=? and scope=?", (uid, scope))


def new_scope(uid):
    """New id for a study chat."""
    return f"study:{int(time.time() * 1000)}"


def chat_list(uid):
    """Saved study chats, newest first. Title is the first question."""
    rows = q("select scope, max(id) last from msgs where user_id=? and (scope='study' or scope like 'study:%') group by scope order by last desc", (uid,))
    out = []
    for r in rows:
        first = q("select content from msgs where user_id=? and scope=? and role='user' order by id limit 1", (uid, r["scope"]), one=True)
        t = " ".join(((first or {"content": ""})["content"] or "").split())
        out.append({"scope": r["scope"], "title": (t[:48] + "…") if len(t) > 48 else (t or "Chat")})
    return out


def pop_last(uid, scope):
    ex("delete from msgs where id=(select max(id) from msgs where user_id=? and scope=?)", (uid, scope))


def log(uid, tid, cid, kind, score, xp_=0):
    ex("insert into events(user_id,topic_id,concept_id,kind,score,xp,ts) values(?,?,?,?,?,?,?)",
       (uid, tid, cid, kind, score, xp_, iso(clock(uid))))


def events(uid):
    return q("select * from events where user_id=? order by id", (uid,))


def xp(uid):
    return q("select coalesce(sum(xp),0) s from events where user_id=?", (uid,), one=True)["s"]


def _days(uid):
    return {e["ts"][:10] for e in events(uid) if e["kind"] != "login"}


def streak_info(uid):
    """Current streak with a STREAK FREEZE: one missed day is forgiven, at most once per 7 days.
    Returns {"streak": n, "frozen": [dates saved by a freeze], "freeze_ready": bool, "longest": n}."""
    days = _days(uid)
    today = clock(uid).date()
    d = today if today.isoformat() in days else today - timedelta(days=1)
    n, frozen = 0, []
    while True:
        if d.isoformat() in days:
            n, d = n + 1, d - timedelta(days=1)
        elif (d - timedelta(days=1)).isoformat() in days and (not frozen or (frozen[-1] - d).days >= 7):
            frozen.append(d)
            d -= timedelta(days=1)
        else:
            break
    ds = sorted(date.fromisoformat(x) for x in days)
    best = run = 0
    prev = None
    for x in ds:
        run = run + 1 if prev and (x - prev).days == 1 else 1
        best, prev = max(best, run), x
    recent = any((today - f).days < 7 for f in frozen)
    return {"streak": n, "frozen": frozen, "freeze_ready": not recent, "longest": max(best, n)}


def streak(uid):
    return streak_info(uid)["streak"]


# exam date, daily goal, points
PTS = {"diagnose": 2, "check": 3, "retest": 3, "teachback": 3, "review": 1, "mock": 5, "solve": 2}


def goal(uid):
    r = q("select exam_name, exam_date, daily_goal from users where id=?", (uid,), one=True) or {}
    d = None
    try:
        d = date.fromisoformat(r.get("exam_date")) if r.get("exam_date") else None
    except ValueError:
        pass
    return {"name": r.get("exam_name") or "", "date": d, "goal": r.get("daily_goal") or 10}


def set_goal(uid, name, d, goal_pts):
    ex("update users set exam_name=?, exam_date=?, daily_goal=? where id=?",
       ((name or "").strip()[:60] or None, d.isoformat() if d else None, int(goal_pts), uid))


def _pts_by_day(uid):
    out = {}
    for e in events(uid):
        out[e["ts"][:10]] = out.get(e["ts"][:10], 0) + PTS.get(e["kind"], 0)
    return out


def points_today(uid):
    return _pts_by_day(uid).get(clock(uid).date().isoformat(), 0)


# confidence answers, mock tests
def save_answers(uid, tid, cid, mode, rows):
    """rows: [(confidence 'Sure'|'Maybe'|'Guess', correct bool)]"""
    for conf, good in rows:
        ex("insert into answers(user_id,topic_id,concept_id,mode,conf,correct,ts) values(?,?,?,?,?,?,?)",
           (uid, tid, cid, mode, conf, int(bool(good)), iso(clock(uid))))


def calibration(uid):
    return q("select a.conf, a.correct, c.name cname from answers a left join concepts c on c.id=a.concept_id where a.user_id=?", (uid,))


def add_mock(uid, tid, score, total, secs, detail):
    ex("insert into mocks(user_id,topic_id,ts,score,total,secs,detail) values(?,?,?,?,?,?,?)",
       (uid, tid, iso(clock(uid)), score, total, secs, json.dumps(detail, ensure_ascii=False)))


def mocks(uid):
    return q("select m.*, t.title from mocks m left join topics t on t.id=m.topic_id where m.user_id=? order by m.id", (uid,))


# weekly summary, badges
def week_stats(uid):
    today = clock(uid).date()
    ev = [e for e in events(uid) if e["kind"] != "login"]

    def window(offset):
        ds = {(today - timedelta(days=offset + i)).isoformat() for i in range(7)}
        es = [e for e in ev if e["ts"][:10] in ds]
        of = lambda k: [e for e in es if e["kind"] == k]
        avg = lambda xs: (sum(xs) / len(xs)) if xs else None
        checks, reviews = of("check"), of("review")
        return {"active_days": len({e["ts"][:10] for e in es}), "xp": sum(e["xp"] or 0 for e in es),
                "checks": len(checks), "passed": sum((e["score"] or 0) >= mastery.PASS for e in checks),
                "avg_check": avg([e["score"] for e in checks if e["score"] is not None]),
                "retained": sum((e["score"] or 0) >= mastery.PASS for e in of("retest")),
                "reviews": len(reviews), "review_acc": avg([e["score"] for e in reviews if e["score"] is not None]),
                "teachbacks": len(of("teachback")), "avg_teachback": avg([e["score"] for e in of("teachback") if e["score"] is not None]),
                "mocks": len(of("mock")), "avg_mock": avg([e["score"] for e in of("mock") if e["score"] is not None]),
                "solves": len(of("solve")), "points": sum(PTS.get(e["kind"], 0) for e in es)}
    return {"this": window(0), "last": window(7)}


def badge_data(uid):
    ev = events(uid)
    of = lambda k: [e for e in ev if e["kind"] == k]
    g = goal(uid)["goal"]
    return {"diagnosed": len(of("diagnose")), "checks_passed": sum((e["score"] or 0) >= mastery.PASS for e in of("check")),
            "retained": sum((e["score"] or 0) >= mastery.PASS for e in of("retest")), "reviews": len(of("review")),
            "best_teachback": max([e["score"] or 0 for e in of("teachback")] or [0]),
            "rated": q("select count(*) n from answers where user_id=?", (uid,), one=True)["n"],
            "best_mock": max([m["score"] or 0 for m in mocks(uid)] or [0]), "solves": len(of("solve")),
            "goal_days": sum(p >= g for p in _pts_by_day(uid).values()), "longest": streak_info(uid)["longest"]}


def best_teachback(uid):
    rows = q("select concept_id c, max(score) s from events where user_id=? and kind='teachback' group by concept_id", (uid,))
    return {r["c"]: r["s"] for r in rows}


def add_card(uid, tid, cid, qd):
    blob = json.dumps(qd, ensure_ascii=False, sort_keys=True)
    if not q("select id from cards where user_id=? and qjson=?", (uid, blob), one=True):
        ex("insert into cards(user_id,topic_id,concept_id,qjson,due) values(?,?,?,?,?)", (uid, tid, cid, blob, iso(clock(uid))))


def due_cards(uid):
    rows = q("select cards.*, concepts.name cname from cards join concepts on concepts.id=cards.concept_id "
             "where cards.user_id=? and cards.due<=? order by cards.due", (uid, iso(clock(uid))))
    for r in rows:
        r["q"] = json.loads(r["qjson"])
    return rows


def card_stats(uid):
    rows = q("select cards.reps, cards.due, concepts.name cname from cards join concepts on concepts.id=cards.concept_id where cards.user_id=?", (uid,))
    nw = iso(clock(uid))
    per = {}
    for r in rows:
        per[r["cname"]] = per.get(r["cname"], 0) + 1
    return {"total": len(rows), "due": sum(r["due"] <= nw for r in rows), "strong": sum(r["reps"] >= 3 for r in rows), "per_concept": per}


def review(card_id, correct, uid):
    c = q("select * from cards where id=?", (card_id,), one=True)
    nw = clock(uid)
    if correct:
        reps = c["reps"] + 1
        due = nw + timedelta(days=STEPS[min(reps - 1, len(STEPS) - 1)])
    else:
        reps, due = 0, nw + timedelta(minutes=10)
    ex("update cards set reps=?, due=? where id=?", (reps, iso(due), card_id))


def export_user(uid):
    return {"profile": public(uid),
            "topics": [{"title": t["title"], "concepts": [{k: c[k] for k in ("name", "pre", "post", "retest")} for c in t["concepts"]]} for t in topics(uid)],
            "activity": events(uid), "confidence_answers": q("select mode,conf,correct,ts from answers where user_id=?", (uid,)),
            "mock_tests": q("select ts,score,total,secs from mocks where user_id=?", (uid,)), "study_chats": [{"title": c["title"], "messages": history(uid, c["scope"], 500)} for c in chat_list(uid)], "quick_questions": history(uid, "quick", 500)}