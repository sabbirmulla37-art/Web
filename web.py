#!/usr/bin/env python3
"""
SiftNodes - all in one website (single file)
=============================================
Run:    pip install flask requests && python sift-v11.py
Open:   http://localhost:8083  and  http://localhost:8084   (first visit opens /setup to create the admin)
        Change ports with:  PORTS="9000,9001" python sift-v11.py

What is inside
  Pages     Home, Plans, FAQ, Infrastructure, Login, Register, Dashboard, Admin panel (plans, orders, users, settings)
  Auth      Members log in / register ONLY with Discord OAuth (and are pulled into your server by guild ID). Admins use /admin/login
  Payments  UPI: Google Pay, PhonePe, Paytm, BHIM (QR + app buttons + UTR). Admin approves each payment
  Database  SQLite (siftnodes.db) is created automatically
  SEO       Meta tags, Open Graph, JSON-LD (Organization, WebSite, FAQ, Offers), sitemap.xml, robots.txt

ANIMATIONS (65)
  1 intro typing "SiftNodes" at 200ms per letter, 2 intro caret blink, 3 intro logo pop and glow, 4 intro fade-out,
  5 aurora blobs drifting, 6 blob scroll parallax, 7 moving background grid, 8 twinkling star field, 9 star mouse parallax,
  10 cursor glow follower, 11 scroll progress bar, 12 nav hides on scroll down, 13 nav glass strengthens on scroll,
  14 burger morph, 15 mobile menu slide and stagger, 16 nav hover pill, 17 hero headline word-by-word rise,
  18 gradient shimmer text, 19 rotating typed phrases, 20 terminal typing loop, 21 floating tech chips, 22 button lift,
  23 button shine sweep, 24 button ripple, 25 magnetic buttons, 26 button gradient shift, 27 scroll reveal with blur,
  28 reveal from left, 29 reveal from right, 30 staggered reveal delays, 31 count-up numbers, 32 marquee row,
  33 reverse marquee row, 34 card 3D tilt with spring physics, 35 card glare following the pointer, 36 press squish,
  37 overshoot bounce on release, 38 click wobble that grows, 39 heat glow near 10 clicks,
  40 card FALLS with gravity, bounce and spin after 10 clicks, 41 dust and confetti bursts on impact,
  42 click a fallen card to spring it back, 43 secret gravity storm, 44 secret party mode, 45 feature icon float,
  46 icon spin on card hover, 47 rotating rainbow border on the popular plan, 48 popular tag pulse, 49 price pop,
  50 smooth FAQ accordion, 51 FAQ plus rotation, 52 step badge pulse ring, 53 toast slide, 54 toast progress bar,
  55 input focus glow, 56 form shake on error, 57 table rows slide in, 58 pending pill pulse, 59 logo idle bob,
  60 logo hover spin, 61 back-to-top bounce, 62 page leave fade, 63 infrastructure scanline, 64 infrastructure image zoom,
  65 footer link underline slide, plus sticky mobile CTA slide-up.

RESPONSIVE FEATURES (58)
  1 viewport-fit=cover, 2 safe-area insets, 3 fluid type (clamp), 4 fluid section spacing, 5 auto-fit card grids,
  6 auto-fit stats, 7 auto-fit plans, 8 hamburger nav, 9 full-width mobile dropdown, 10 44px touch targets,
  11 16px inputs (no iOS zoom), 12 scrollable tables, 13 scrollable admin tabs, 14 hero stacks on tablets,
  15 terminal reorders on phones, 16 stacked payment layout, 17 footer grid collapse, 18 fluid images, 19 svh heights,
  20 reduced-motion support, 21 hover:none handling, 22 pointer:coarse tuning, 23 touch tilt on press,
  24 landscape phone layout, 25 ultra-wide cap, 26 small phone (380px) layout, 27 tablet (1024px) layout,
  28 print stylesheet, 29 text-size-adjust, 30 tap highlight colour, 31 scroll-padding under fixed nav,
  32 sticky mobile CTA bar, 33 container queries on cards, 34 aspect-ratio media, 35 wrapping button rows,
  36 overflow-wrap safety, 37 reduced-transparency fallback, 38 forced-colors fallback, 39 backdrop-filter fallback,
  40 focus-visible rings, 41 skip link, 42 touch-action manipulation, 43 canvas DPR scaling, 44 star density by screen size,
  45 physics adapts to resize, 46 orientation change handling, 47 lazy-loaded images, 48 PWA manifest, 49 theme-color,
  50 apple touch icon and web-app-capable, 51 numeric keypad for UTR, 52 autocomplete attributes, 53 scalable QR code,
  54 UPI deep links open payment apps, 55 overscroll behaviour, 56 custom scrollbar, 57 cursor effects only on fine pointers,
  58 fluid corner radius.

Secrets: there are two hidden easter eggs. Find them :)

Every setting (UPI id, Discord keys, guild id, site url) can be edited in Admin > Settings, or set with environment variables:
DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET, DISCORD_BOT_TOKEN, DISCORD_GUILD_ID, UPI_ID, SITE_URL, SECRET_KEY, PORTS
"""
import os, re, time, json, base64, secrets, sqlite3, urllib.parse
from functools import wraps

import requests
from flask import (Flask, request, session, redirect, url_for, render_template, g,
                   flash, abort, Response, get_flashed_messages)
from jinja2 import DictLoader
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "siftnodes.db")
KEY_FILE = os.path.join(BASE, ".siftnodes_secret")
DISCORD_API = "https://discord.com/api/v10"

app = Flask(__name__)


def _secret():
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    if not os.path.exists(KEY_FILE):
        with open(KEY_FILE, "w") as f:
            f.write(secrets.token_hex(32))
    return open(KEY_FILE).read().strip()


app.secret_key = _secret()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 30)

# --------------------------------------------------------------------------- settings
DEFAULTS = {
    "site_name": "SiftNodes",
    "tagline": "Free VPS and Discord bot hosting that stays online",
    "site_url": "",
    "upi_id": "",
    "upi_name": "SiftNodes",
    "contact_email": "",
    "support_invite": "",
    "announcement": "",
    "discord_client_id": "",
    "discord_client_secret": "",
    "discord_bot_token": "",
    "discord_guild_id": "",
}
SECRET_KEYS = {"discord_client_secret", "discord_bot_token"}

FAQS = [
    ("What is SiftNodes?", "SiftNodes is a hosting service where you can run a Discord bot, a Minecraft server or your own VPS. Start on the free plan and upgrade when you need more power."),
    ("Is the free VPS really free?", "Yes. The Free Spark plan costs nothing. Log in with Discord, join our server and you are ready to go."),
    ("Which languages can I host?", "Python (discord.py), Node.js (discord.js), Java and Lavalink music bots. With Docker you can run almost anything."),
    ("How do I pay?", "Use Google Pay, PhonePe, Paytm or any UPI app. Scan the QR code or tap your app button, then enter the UTR number. An admin verifies it and activates your plan."),
    ("How fast is a paid plan activated?", "Usually within minutes after you submit your UTR. The free plan activates instantly."),
    ("Will my bot stay online?", "Your bot runs around the clock on our nodes. If something looks wrong, tell us in our Discord and we will look into it."),
    ("Where do I get support?", "When you log in with Discord you are added to our community server automatically. Staff help you there."),
]

SEED_PLANS = [
    ("Free Spark", 0, "month", "512 MB", "25%", "2 GB", "1 Discord bot\nCommunity support\nInstant setup with Discord\nPerfect for beginners", 0, 1),
    ("Bot Starter", 49, "month", "1 GB", "50%", "5 GB", "2 Discord bots\nFast storage\nPriority support\nEasy upgrades", 0, 2),
    ("VPS Pro", 149, "month", "4 GB", "2 vCPU", "30 GB", "Full root VPS\nDocker ready\nRun bots, sites and servers\nPriority support", 1, 3),
    ("VPS Elite", 349, "month", "8 GB", "4 vCPU", "80 GB", "Dedicated resources\nMinecraft + bots + web apps\nFree setup help\nVIP support", 0, 4),
]

# --------------------------------------------------------------------------- database
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, email TEXT UNIQUE,
  pw TEXT, discord_id TEXT UNIQUE, discord_name TEXT, discord_avatar TEXT,
  is_admin INTEGER DEFAULT 0, banned INTEGER DEFAULT 0, in_guild INTEGER DEFAULT 0, created INTEGER);
CREATE TABLE IF NOT EXISTS plans(
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, price INTEGER DEFAULT 0, period TEXT DEFAULT 'month',
  ram TEXT, cpu TEXT, disk TEXT, features TEXT, popular INTEGER DEFAULT 0, active INTEGER DEFAULT 1, sort INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS orders(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, plan_id INTEGER, plan_name TEXT, amount INTEGER,
  utr TEXT, status TEXT DEFAULT 'created', created INTEGER, expires INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
"""


def init_db():
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    con.execute("PRAGMA journal_mode=WAL")
    try:
        con.execute("ALTER TABLE orders ADD COLUMN note TEXT")
    except sqlite3.OperationalError:
        pass
    if con.execute("SELECT COUNT(*) FROM plans").fetchone()[0] == 0:
        con.executemany("INSERT INTO plans(name,price,period,ram,cpu,disk,features,popular,sort) VALUES(?,?,?,?,?,?,?,?,?)", SEED_PLANS)
    con.commit()
    con.close()


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def _close(_):
    d = g.pop("db", None)
    if d:
        d.close()


def q(sql, args=(), one=False):
    cur = db().execute(sql, args)
    return cur.fetchone() if one else cur.fetchall()


def ex(sql, args=()):
    cur = db().execute(sql, args)
    db().commit()
    return cur.lastrowid


def S():
    if "st" not in g:
        d = dict(DEFAULTS)
        for k in d:
            ev = os.environ.get(k.upper())
            if ev:
                d[k] = ev
        for r in q("SELECT k,v FROM settings"):
            if r["v"] != "":
                d[r["k"]] = r["v"]
        if not d["site_url"]:
            d["site_url"] = request.host_url.rstrip("/")
        g.st = d
    return g.st


def me():
    if "me" not in g:
        uid = session.get("uid")
        g.me = q("SELECT * FROM users WHERE id=?", (uid,), True) if uid else None
        if g.me and g.me["banned"]:
            session.clear()
            g.me = None
    return g.me


def has_admin():
    return q("SELECT 1 FROM users WHERE is_admin=1 LIMIT 1", one=True) is not None


def safe_next(n):
    return n if n and n.startswith("/") and not n.startswith("//") else url_for("dashboard")


def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if not me():
            return redirect(url_for("login", next=request.path))
        return f(*a, **k)
    return w


def admin_required(f):
    @wraps(f)
    def w(*a, **k):
        u = me()
        if not u or not u["is_admin"]:
            abort(404)
        return f(*a, **k)
    return w


_attempts = {}


def throttled():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "?").split(",")[0].strip()
    now = time.time()
    lst = [t for t in _attempts.get(ip, []) if now - t < 300]
    lst.append(now)
    _attempts[ip] = lst
    return len(lst) > 10


OPEN_ENDPOINTS = ("setup", "robots", "sitemap", "logo", "neofetch", "manifest")


@app.before_request
def _guard():
    if request.endpoint in (None, "static"):
        return
    if request.method == "POST":
        tok = session.get("csrf")
        if not tok or not secrets.compare_digest(tok, request.form.get("_csrf", "")):
            abort(400)
    if not has_admin() and request.endpoint not in OPEN_ENDPOINTS:
        return redirect(url_for("setup"))


@app.context_processor
def _ctx():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return dict(st=S(), user=me(), csrf=session["csrf"], year=time.localtime().tm_year)


@app.template_filter("dt")
def _dt(ts):
    return time.strftime("%d %b %Y, %H:%M", time.localtime(ts)) if ts else "-"


_LABELS = {"created": "awaiting payment", "pending": "pending review", "active": "accepted", "rejected": "declined", "cancelled": "cancelled"}


@app.template_filter("label")
def _label(st):
    return _LABELS.get(st, st)


@app.template_filter("avatar")
def _avatar(u):
    if u and u["discord_id"] and u["discord_avatar"]:
        return f"https://cdn.discordapp.com/avatars/{u['discord_id']}/{u['discord_avatar']}.png?size=96"
    return ""


# --------------------------------------------------------------------------- SEO + static assets
def json_ld():
    s = S()
    url = s["site_url"]
    plans = q("SELECT * FROM plans WHERE active=1 ORDER BY sort")
    data = [
        {"@context": "https://schema.org", "@type": "Organization", "name": s["site_name"], "url": url,
         "description": s["tagline"], "logo": url + "/logo.png"},
        {"@context": "https://schema.org", "@type": "WebSite", "name": s["site_name"], "url": url},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in FAQS]},
        {"@context": "https://schema.org", "@type": "ItemList", "name": "SiftNodes hosting plans",
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {
             "@type": "Product", "name": p["name"], "description": f"{p['ram']} RAM, {p['cpu']}, {p['disk']} storage",
             "brand": {"@type": "Brand", "name": s["site_name"]},
             "offers": {"@type": "Offer", "price": str(p["price"]), "priceCurrency": "INR", "availability": "https://schema.org/InStock", "url": url + "/plans"}}}
             for i, p in enumerate(plans)]},
    ]
    return "\n".join('<script type="application/ld+json">' + json.dumps(d).replace("</", "<\\/") + "</script>" for d in data)


@app.route("/robots.txt")
def robots():
    return Response(f"User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /dashboard\nSitemap: {S()['site_url']}/sitemap.xml\n", mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap():
    u = S()["site_url"]
    now = time.strftime("%Y-%m-%d")
    items = [("/", "1.0"), ("/plans", "0.9"), ("/login", "0.4"), ("/register", "0.6")]
    body = "".join(f"<url><loc>{u}{p}</loc><lastmod>{now}</lastmod><priority>{pr}</priority></url>" for p, pr in items)
    return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + body + "</urlset>", mimetype="application/xml")


_CACHE = {"Cache-Control": "public,max-age=604800"}


@app.route("/logo.png")
def logo():
    return Response(base64.b64decode(LOGO_B64), mimetype="image/png", headers=_CACHE)


@app.route("/neofetch.jpg")
def neofetch():
    return Response(base64.b64decode(NEO_B64), mimetype="image/jpeg", headers=_CACHE)


@app.route("/manifest.webmanifest")
def manifest():
    s = S()
    m = {"name": s["site_name"], "short_name": s["site_name"], "description": s["tagline"], "start_url": "/", "display": "standalone",
         "background_color": "#07060c", "theme_color": "#07060c",
         "icons": [{"src": "/logo.png", "sizes": "256x256", "type": "image/png", "purpose": "any"}]}
    return Response(json.dumps(m), mimetype="application/manifest+json")


# --------------------------------------------------------------------------- public pages
@app.route("/")
def home():
    plans = q("SELECT * FROM plans WHERE active=1 ORDER BY sort")
    stats = dict(users=q("SELECT COUNT(*) c FROM users", one=True)["c"], plans=len(plans))
    return render_template("home", plans=plans, faqs=FAQS, ld=json_ld(), stats=stats, page="home")


@app.route("/plans")
def plans():
    return render_template("plans", plans=q("SELECT * FROM plans WHERE active=1 ORDER BY sort"), faqs=FAQS, ld=json_ld(), page="plans")


# --------------------------------------------------------------------------- auth
@app.route("/setup", methods=["GET", "POST"])
def setup():
    if has_admin():
        return redirect(url_for("home"))
    if request.method == "POST":
        u, e, p = request.form.get("username", "").strip(), request.form.get("email", "").strip().lower(), request.form.get("password", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", u) or len(p) < 8 or "@" not in e:
            flash("Use a 3-20 character username (letters, numbers, _), a valid email and a password of 8+ characters.", "err")
        else:
            uid = ex("INSERT INTO users(username,email,pw,is_admin,created) VALUES(?,?,?,1,?)", (u, e, generate_password_hash(p), int(time.time())))
            session["uid"] = uid
            session.permanent = True
            flash("Admin account created. Add your UPI ID and Discord keys in Settings. You can log in again later at /admin/login.", "ok")
            return redirect(url_for("admin", tab="settings"))
    return render_template("setup", page="setup")


@app.route("/register")
def register():
    if me():
        return redirect(url_for("dashboard"))
    return render_template("auth", mode="register", ready=discord_ready(), page="auth")


@app.route("/login")
def login():
    if me():
        return redirect(url_for("dashboard"))
    return render_template("auth", mode="login", ready=discord_ready(), page="auth")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    u = me()
    if u and u["is_admin"]:
        return redirect(url_for("admin"))
    if request.method == "POST":
        if throttled():
            flash("Too many attempts. Try again in 5 minutes.", "err")
            return render_template("adminlogin", page="auth")
        ident, p = request.form.get("username", "").strip().lower(), request.form.get("password", "")
        row = q("SELECT * FROM users WHERE is_admin=1 AND (lower(username)=? OR email=?)", (ident, ident), True)
        if row and row["pw"] and check_password_hash(row["pw"], p) and not row["banned"]:
            session.clear()
            session["uid"] = row["id"]
            session.permanent = True
            return redirect(url_for("admin"))
        flash("Wrong admin username or password.", "err")
    return render_template("adminlogin", page="auth")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))


# --------------------------------------------------------------------------- discord oauth
def discord_ready():
    s = S()
    return bool(s["discord_client_id"] and s["discord_client_secret"])


def redirect_uri():
    return S()["site_url"] + "/discord/callback"


@app.route("/discord/login")
def discord_login():
    if not discord_ready():
        flash("Discord login is not set up yet. The admin needs to add the keys in Settings.", "err")
        return redirect(url_for("login"))
    state = secrets.token_urlsafe(24)
    session["oauth_state"] = state
    session["next"] = safe_next(request.args.get("next"))
    p = {"client_id": S()["discord_client_id"], "redirect_uri": redirect_uri(), "response_type": "code",
         "scope": "identify email guilds.join", "state": state, "prompt": "none"}
    return redirect("https://discord.com/oauth2/authorize?" + urllib.parse.urlencode(p))


def pull_into_guild(discord_id, access_token):
    s = S()
    if not (s["discord_bot_token"] and s["discord_guild_id"]):
        return False
    try:
        r = requests.put(f"{DISCORD_API}/guilds/{s['discord_guild_id']}/members/{discord_id}",
                         headers={"Authorization": "Bot " + s["discord_bot_token"]},
                         json={"access_token": access_token}, timeout=10)
        return r.status_code in (201, 204)
    except requests.RequestException:
        return False


@app.route("/discord/callback")
def discord_callback():
    if request.args.get("error"):
        flash("Discord authorization was cancelled.", "err")
        return redirect(url_for("login"))
    if not request.args.get("state") or request.args.get("state") != session.pop("oauth_state", None):
        flash("Your session expired. Please try again.", "err")
        return redirect(url_for("login"))
    s = S()
    try:
        tok = requests.post(f"{DISCORD_API}/oauth2/token", data={
            "client_id": s["discord_client_id"], "client_secret": s["discord_client_secret"], "grant_type": "authorization_code",
            "code": request.args.get("code", ""), "redirect_uri": redirect_uri()},
            headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=10).json()
        at = tok.get("access_token")
        info = requests.get(f"{DISCORD_API}/users/@me", headers={"Authorization": "Bearer " + at}, timeout=10).json() if at else {}
    except (requests.RequestException, ValueError):
        at, info = None, {}
    if not at or "id" not in info:
        flash("Discord login failed. Check the redirect URL and keys in Settings.", "err")
        return redirect(url_for("login"))

    did, dname, dav = info["id"], info.get("global_name") or info["username"], info.get("avatar")
    email = (info.get("email") or "").lower() if info.get("verified") else None
    cur = me()
    if cur:
        other = q("SELECT id FROM users WHERE discord_id=? AND id!=?", (did, cur["id"]), True)
        if other:
            flash("That Discord account is linked to another user.", "err")
            return redirect(url_for("dashboard"))
        ex("UPDATE users SET discord_id=?,discord_name=?,discord_avatar=? WHERE id=?", (did, dname, dav, cur["id"]))
        uid = cur["id"]
    else:
        row = q("SELECT * FROM users WHERE discord_id=?", (did,), True)
        if not row and email:
            row = q("SELECT * FROM users WHERE email=?", (email,), True)
        if row and row["banned"]:
            flash("This account is blocked.", "err")
            return redirect(url_for("login"))
        if row:
            uid = row["id"]
            ex("UPDATE users SET discord_id=?,discord_name=?,discord_avatar=? WHERE id=?", (did, dname, dav, uid))
        else:
            base = re.sub(r"[^A-Za-z0-9_]", "", info["username"])[:16] or "user"
            name, n = base, 0
            while q("SELECT 1 FROM users WHERE username=?", (name,), True):
                n += 1
                name = f"{base}{n}"
            uid = ex("INSERT INTO users(username,email,discord_id,discord_name,discord_avatar,created) VALUES(?,?,?,?,?,?)",
                     (name, email, did, dname, dav, int(time.time())))
    nxt = session.get("next")
    session.pop("next", None)
    session.clear()
    session["uid"] = uid
    session.permanent = True
    if pull_into_guild(did, at):
        ex("UPDATE users SET in_guild=1 WHERE id=?", (uid,))
        flash("Discord verified and you have been added to our server.", "ok")
    else:
        flash("Discord verified, but we could not add you to the server. The admin should check the guild ID and bot token.", "err")
    return redirect(safe_next(nxt))


# --------------------------------------------------------------------------- dashboard + orders
@app.route("/dashboard")
@login_required
def dashboard():
    u = me()
    orders = q("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (u["id"],))
    return render_template("dash", orders=orders, page="dash", discord_ready=discord_ready())


@app.route("/checkout/<int:pid>", methods=["POST"])
@login_required
def checkout(pid):
    p = q("SELECT * FROM plans WHERE id=? AND active=1", (pid,), True)
    if not p:
        abort(404)
    u = me()
    now = int(time.time())
    if p["price"] == 0:
        if q("SELECT 1 FROM orders WHERE user_id=? AND plan_id=? AND status='active'", (u["id"], pid), True):
            flash("You already have this free plan.", "ok")
            return redirect(url_for("dashboard"))
        ex("INSERT INTO orders(user_id,plan_id,plan_name,amount,status,created) VALUES(?,?,?,?,?,?)", (u["id"], pid, p["name"], 0, "active", now))
        flash(f"{p['name']} is now active.", "ok")
        return redirect(url_for("dashboard"))
    oid = ex("INSERT INTO orders(user_id,plan_id,plan_name,amount,status,created) VALUES(?,?,?,?,?,?)", (u["id"], pid, p["name"], p["price"], "created", now))
    return redirect(url_for("order", oid=oid))


@app.route("/order/<int:oid>", methods=["GET", "POST"])
@login_required
def order(oid):
    o = q("SELECT * FROM orders WHERE id=? AND user_id=?", (oid, me()["id"]), True)
    if not o:
        abort(404)
    if request.method == "POST" and o["status"] in ("created", "rejected"):
        utr = re.sub(r"\s", "", request.form.get("utr", ""))
        if not re.fullmatch(r"\d{12}", utr):
            flash("A UTR has 12 digits. Look for the UPI transaction ID in your payment app.", "err")
        elif q("SELECT 1 FROM orders WHERE utr=? AND id!=?", (utr, oid), True):
            flash("That UTR was already used.", "err")
        else:
            ex("UPDATE orders SET utr=?,status='pending' WHERE id=?", (utr, oid))
            flash("Payment submitted. Your order is now pending until an admin accepts it.", "ok")
            return redirect(url_for("order", oid=oid))
        o = q("SELECT * FROM orders WHERE id=?", (oid,), True)
    s = S()
    qs = urllib.parse.urlencode({"pa": s["upi_id"], "pn": s["upi_name"], "am": o["amount"], "cu": "INR", "tn": f"SiftNodes-{o['id']}", "tr": f"SN{o['id']}"}, quote_via=urllib.parse.quote)
    return render_template("order", o=o, upi=f"upi://pay?{qs}", qs=qs, page="order")


# --------------------------------------------------------------------------- admin
@app.route("/admin")
@admin_required
def admin():
    tab = request.args.get("tab", "overview")
    ctx = dict(tab=tab, page="admin", pending_n=q("SELECT COUNT(*) c FROM orders WHERE status='pending'", one=True)["c"])
    if tab == "overview":
        ctx["stats"] = dict(
            users=q("SELECT COUNT(*) c FROM users", one=True)["c"],
            in_guild=q("SELECT COUNT(*) c FROM users WHERE in_guild=1", one=True)["c"],
            pending=q("SELECT COUNT(*) c FROM orders WHERE status='pending'", one=True)["c"],
            active=q("SELECT COUNT(*) c FROM orders WHERE status='active'", one=True)["c"],
            revenue=q("SELECT COALESCE(SUM(amount),0) c FROM orders WHERE status='active'", one=True)["c"])
        ctx["recent"] = q("SELECT o.*,u.username FROM orders o LEFT JOIN users u ON u.id=o.user_id ORDER BY o.id DESC LIMIT 8")
    elif tab == "plans":
        ctx["plans"] = q("SELECT * FROM plans ORDER BY sort,id")
    elif tab == "orders":
        ctx["orders"] = q("SELECT o.*,u.username,u.discord_name FROM orders o LEFT JOIN users u ON u.id=o.user_id WHERE o.status!='created' ORDER BY (o.status='pending') DESC, o.id DESC LIMIT 200")
    elif tab == "users":
        ctx["users"] = q("SELECT * FROM users ORDER BY id DESC LIMIT 300")
    elif tab == "settings":
        ctx["keys"] = list(DEFAULTS.keys())
        ctx["secret_keys"] = SECRET_KEYS
        ctx["redirect_uri"] = redirect_uri()
    else:
        abort(404)
    return render_template("admin", **ctx)


@app.route("/admin/plan", methods=["POST"])
@admin_required
def admin_plan():
    f = request.form
    if f.get("action") == "delete" and f.get("id"):
        ex("DELETE FROM plans WHERE id=?", (f["id"],))
        flash("Plan deleted.", "ok")
        return redirect(url_for("admin", tab="plans"))
    try:
        vals = (f.get("name", "").strip()[:40], max(0, int(f.get("price") or 0)), f.get("period", "month")[:12], f.get("ram", "")[:20],
                f.get("cpu", "")[:20], f.get("disk", "")[:20], f.get("features", "")[:800], 1 if f.get("popular") else 0,
                1 if f.get("active") else 0, int(f.get("sort") or 0))
    except ValueError:
        flash("Price and sort must be numbers.", "err")
        return redirect(url_for("admin", tab="plans"))
    if not vals[0]:
        flash("Enter a plan name.", "err")
    elif f.get("id"):
        ex("UPDATE plans SET name=?,price=?,period=?,ram=?,cpu=?,disk=?,features=?,popular=?,active=?,sort=? WHERE id=?", vals + (f["id"],))
        flash("Plan saved.", "ok")
    else:
        ex("INSERT INTO plans(name,price,period,ram,cpu,disk,features,popular,active,sort) VALUES(?,?,?,?,?,?,?,?,?,?)", vals)
        flash("Plan created.", "ok")
    return redirect(url_for("admin", tab="plans"))


@app.route("/admin/order/<int:oid>/<action>", methods=["POST"])
@admin_required
def admin_order(oid, action):
    o = q("SELECT * FROM orders WHERE id=?", (oid,), True)
    if not o:
        abort(404)
    if action == "accept" and o["status"] == "pending":
        ex("UPDATE orders SET status='active',expires=?,note=NULL WHERE id=?", (int(time.time()) + 30 * 86400, oid))
        flash(f"Order #{oid} accepted. The plan is now active.", "ok")
    elif action == "decline" and o["status"] == "pending":
        ex("UPDATE orders SET status='rejected',note=? WHERE id=?", (request.form.get("note", "").strip()[:120] or None, oid))
        flash(f"Order #{oid} declined.", "ok")
    elif action == "cancel" and o["status"] == "active":
        ex("UPDATE orders SET status='cancelled' WHERE id=?", (oid,))
        flash(f"Order #{oid} cancelled.", "ok")
    else:
        flash("That order cannot be changed right now.", "err")
    return redirect(url_for("admin", tab="orders"))


@app.route("/admin/user/<int:uid>/<action>", methods=["POST"])
@admin_required
def admin_user(uid, action):
    if uid == me()["id"]:
        flash("You cannot do this to your own account.", "err")
    elif action == "ban":
        ex("UPDATE users SET banned=1-banned WHERE id=?", (uid,))
        flash("User status updated.", "ok")
    elif action == "admin":
        ex("UPDATE users SET is_admin=1-is_admin WHERE id=?", (uid,))
        flash("Admin access updated.", "ok")
    return redirect(url_for("admin", tab="users"))


@app.route("/admin/settings", methods=["POST"])
@admin_required
def admin_settings():
    for k in DEFAULTS:
        v = request.form.get(k, "").strip()
        if k in SECRET_KEYS and not v:
            continue
        if k == "site_url":
            v = v.rstrip("/")
        ex("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, v))
    flash("Settings saved.", "ok")
    return redirect(url_for("admin", tab="settings"))


@app.errorhandler(404)
def _404(_):
    return render_template("err", code=404, msg="We could not find that page.", page="err"), 404


@app.errorhandler(400)
def _400(_):
    return render_template("err", code=400, msg="Your session expired. Refresh the page and try again.", page="err"), 400


# =========================================================================== FRONT END
CSS = r"""
:root{--bg:#07060c;--ink:#f6f3ff;--mute:#a7a1bd;--line:rgba(255,255,255,.13);--glass:rgba(255,255,255,.065);
--pink:#ff4d8d;--orange:#ff9f1c;--yellow:#fde047;--lime:#a3e635;--mint:#2dd4bf;--blue:#4f8cff;--violet:#a855f7;
--ok:#4ade80;--err:#fb7185;--r:clamp(18px,2.4vw,26px);--ease:cubic-bezier(.2,.8,.2,1);--spring:cubic-bezier(.34,1.56,.64,1)}
@property --ang{syntax:'<angle>';initial-value:0deg;inherits:false}
*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:rgba(255,77,141,.2)}
html{scroll-behavior:smooth;scroll-padding-top:100px;-webkit-text-size-adjust:100%;text-size-adjust:100%;overscroll-behavior-x:none}
body{background:var(--bg);color:var(--ink);font:400 16px/1.65 Figtree,system-ui,-apple-system,"Segoe UI",sans-serif;min-height:100vh;min-height:100dvh;overflow-x:hidden;overflow-wrap:anywhere;
padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left);transition:opacity .26s ease,scale .26s ease}
body.leaving{opacity:0;scale:.985}
body.lock{overflow:hidden}
h1,h2,h3,.brand,.big{font-family:"Bricolage Grotesque",Figtree,sans-serif;letter-spacing:-.025em;line-height:1.08}
a{color:inherit;text-decoration:none;touch-action:manipulation}
button,.btn,summary{touch-action:manipulation}
img,svg,canvas{max-width:100%}
:focus-visible{outline:2px solid var(--mint);outline-offset:3px;border-radius:8px}
.skip{position:fixed;left:12px;top:-60px;z-index:10000;padding:10px 16px;border-radius:12px;background:#fff;color:#000;font-weight:600;transition:top .2s}.skip:focus{top:12px}
::-webkit-scrollbar{width:10px;height:10px}::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:linear-gradient(var(--pink),var(--violet));border-radius:10px;border:2px solid var(--bg)}
.wrap{width:min(1160px,100% - 32px);margin-inline:auto}
section{padding:clamp(56px,9vw,112px) 0}
.sec-h{max-width:640px;margin-bottom:clamp(26px,4vw,42px)}
.sec-h h2{font-size:clamp(1.9rem,4.6vw,3.2rem);margin-bottom:12px}
.sec-h p,.mute{color:var(--mute)}

/* ---------- ambient background ---------- */
.bg{position:fixed;inset:0;z-index:-1;overflow:hidden;background:radial-gradient(1100px 650px at 85% -10%,#2b1146 0,transparent 60%),radial-gradient(900px 600px at 0% 100%,#2a0f24 0,transparent 60%),var(--bg)}
.bg i{position:absolute;border-radius:50%;filter:blur(90px);opacity:.46;animation:drift 24s ease-in-out infinite alternate;translate:0 calc(var(--sy,0)*var(--pf,-.06)*1px)}
.bg i:nth-of-type(1){width:44vmax;height:44vmax;background:var(--violet);left:-14vmax;top:-14vmax}
.bg i:nth-of-type(2){width:34vmax;height:34vmax;background:var(--pink);right:-10vmax;top:22vh;animation-delay:-7s;--pf:-.12;opacity:.34}
.bg i:nth-of-type(3){width:30vmax;height:30vmax;background:var(--mint);left:28vw;bottom:-18vmax;animation-delay:-13s;--pf:-.04;opacity:.28}
.bg i:nth-of-type(4){width:22vmax;height:22vmax;background:var(--orange);left:6vw;top:48vh;animation-delay:-4s;--pf:-.1;opacity:.2}
.bg i:nth-of-type(5){width:20vmax;height:20vmax;background:var(--blue);right:18vw;top:-8vmax;animation-delay:-10s;--pf:-.05;opacity:.28}
@keyframes drift{to{transform:translate3d(6vmax,4vmax,0) scale(1.18)}}
.bg:after{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.04) 1px,transparent 1px);background-size:56px 56px;animation:grid 14s linear infinite;
mask-image:radial-gradient(ellipse at 50% 20%,#000 0,transparent 70%);-webkit-mask-image:radial-gradient(ellipse at 50% 20%,#000 0,transparent 70%)}
@keyframes grid{to{background-position:56px 56px}}
#stars{position:absolute;inset:0;width:100%;height:100%}
#cg{position:fixed;left:0;top:0;width:400px;height:400px;border-radius:50%;pointer-events:none;z-index:2;opacity:0;transition:opacity .4s;mix-blend-mode:screen;
background:radial-gradient(circle,rgba(255,77,141,.16),rgba(168,85,247,.09) 40%,transparent 68%)}
#fx{position:fixed;inset:0;z-index:900;pointer-events:none}
#sp{position:fixed;left:0;top:0;right:0;height:3px;z-index:200;transform-origin:left;transform:scaleX(0);background:linear-gradient(90deg,var(--pink),var(--orange),var(--yellow),var(--lime),var(--mint),var(--blue),var(--violet))}
body.party .bg{animation:hue 3s linear infinite}
body.party .brand img{animation:spin1 1s linear infinite}
@keyframes hue{to{filter:hue-rotate(360deg)}}

/* ---------- glass ---------- */
.glass{position:relative;background:var(--glass);border:1px solid var(--line);border-radius:var(--r);--hot:0;
-webkit-backdrop-filter:blur(26px) saturate(180%);backdrop-filter:blur(26px) saturate(180%);
box-shadow:0 18px 50px rgba(0,0,0,.4),inset 0 1px 0 rgba(255,255,255,.15),inset 0 -1px 0 rgba(255,255,255,.03),0 0 calc(var(--hot)*48px) rgba(255,90,90,calc(var(--hot)*.75))}
.spot:before{content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;opacity:0;transition:opacity .3s;
background:radial-gradient(380px circle at var(--x,50%) var(--y,50%),rgba(255,255,255,.16),transparent 60%)}
.spot:hover:before,.spot.tilting:before{opacity:1}
.tl{will-change:transform;transform-style:preserve-3d}
.hit{animation:wob .38s ease}
@keyframes wob{0%,100%{rotate:0deg}25%{rotate:calc(var(--hits,1)*.4deg)}75%{rotate:calc(var(--hits,1)*-.4deg)}}
.fallen{cursor:pointer;box-shadow:0 30px 60px rgba(0,0,0,.6)}
.ph{visibility:hidden}

/* ---------- intro ---------- */
#intro{position:fixed;inset:0;z-index:9999;display:grid;place-content:center;justify-items:center;gap:18px;background:#040308;transition:opacity .6s ease,visibility .6s}
#intro.done{opacity:0;visibility:hidden}
#intro .il{width:clamp(84px,18vw,120px);height:auto;border-radius:26px;animation:ipop .9s var(--spring) both,glow 1.6s ease-in-out .9s infinite alternate}
@keyframes ipop{from{opacity:0;scale:.3;rotate:-25deg}}
@keyframes glow{from{box-shadow:0 0 30px rgba(255,77,141,.3)}to{box-shadow:0 0 70px rgba(168,85,247,.7)}}
#intro .big{font-size:clamp(2.6rem,11vw,6rem);font-weight:800;min-height:1.1em;background:linear-gradient(100deg,#fff,#ffb3d1 40%,#ffd08a 70%,#8ff0e1);-webkit-background-clip:text;background-clip:text;color:transparent}
#intro .big:after{content:"";display:inline-block;width:.07em;height:.85em;margin-left:.06em;background:var(--pink);vertical-align:-.05em;animation:blink .7s steps(1) infinite}
@keyframes blink{50%{opacity:0}}

/* ---------- nav ---------- */
nav.top{position:fixed;top:calc(12px + env(safe-area-inset-top));left:0;right:0;z-index:150;transition:transform .45s var(--ease)}
nav.top.hide{transform:translateY(-140%)}
nav.top .bar{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:9px 12px 9px 16px;border-radius:999px;width:min(1160px,100% - 24px);margin-inline:auto;transition:background .35s}
nav.top.sc .bar{background:rgba(18,12,30,.74)}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:1.25rem}
.brand img{width:36px;height:36px;border-radius:11px;animation:bob 4s ease-in-out infinite}
.brand:hover img{animation:spin1 .8s var(--spring)}
@keyframes bob{50%{translate:0 -3px}}
@keyframes spin1{to{transform:rotate(360deg) scale(1.08)}}
.links{display:flex;align-items:center;gap:4px}
.links a,.links button.lk{position:relative;padding:10px 16px;min-height:44px;display:inline-flex;align-items:center;border-radius:999px;color:var(--mute);font:500 .95rem Figtree;background:none;border:0;cursor:pointer;transition:color .25s,background .25s,transform .3s var(--spring)}
.links a:hover,.links a.on,.links button.lk:hover{color:#fff;background:rgba(255,255,255,.1);transform:translateY(-1px)}
.burger{display:none;width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:rgba(255,255,255,.08);color:#fff;cursor:pointer;place-items:center}
.burger span,.burger span:before,.burger span:after{display:block;width:18px;height:2px;background:#fff;border-radius:2px;transition:.35s var(--ease);position:relative}
.burger span:before,.burger span:after{content:"";position:absolute;left:0}
.burger span:before{top:-6px}.burger span:after{top:6px}
.burger[aria-expanded=true] span{background:transparent}
.burger[aria-expanded=true] span:before{top:0;transform:rotate(45deg)}
.burger[aria-expanded=true] span:after{top:0;transform:rotate(-45deg)}
.av{width:30px;height:30px;border-radius:50%;object-fit:cover}
body.ready .links>*{animation:li .55s var(--ease) both}
body.ready .links>*:nth-child(2){animation-delay:.05s}body.ready .links>*:nth-child(3){animation-delay:.1s}body.ready .links>*:nth-child(4){animation-delay:.15s}
body.ready .links>*:nth-child(5){animation-delay:.2s}body.ready .links>*:nth-child(6){animation-delay:.25s}body.ready .links>*:nth-child(7){animation-delay:.3s}
@keyframes li{from{opacity:0;translate:0 -10px}}
@media(max-width:820px){
 .burger{display:grid}
 .links{position:absolute;top:calc(100% + 10px);left:0;right:0;width:min(1160px,100% - 24px);margin-inline:auto;flex-direction:column;align-items:stretch;padding:12px;border-radius:26px;
  opacity:0;visibility:hidden;transform:translateY(-12px) scale(.97);transition:.35s var(--ease);background:rgba(16,10,28,.88);-webkit-backdrop-filter:blur(30px);backdrop-filter:blur(30px);border:1px solid var(--line)}
 .links.open{opacity:1;visibility:visible;transform:none}
 .links a,.links button.lk{padding:14px 16px;width:100%;font-size:1.02rem}
 .links.open>*{animation:li .45s var(--ease) both}
}

/* ---------- buttons + forms ---------- */
.btn{position:relative;overflow:hidden;display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:13px 26px;min-height:46px;border-radius:999px;border:0;cursor:pointer;font:600 1rem Figtree;color:#fff;
background:linear-gradient(120deg,var(--pink),var(--violet) 55%,var(--pink));background-size:200% 100%;box-shadow:0 10px 30px rgba(255,77,141,.42),inset 0 1px 0 rgba(255,255,255,.35);
transition:transform .3s var(--spring),box-shadow .3s,background-position .6s,translate .25s var(--ease)}
.btn:before{content:"";position:absolute;top:0;left:-120%;width:55%;height:100%;background:linear-gradient(100deg,transparent,rgba(255,255,255,.5),transparent);transform:skewX(-20deg);transition:left .75s var(--ease)}
.btn:hover{transform:translateY(-3px);background-position:100% 0;box-shadow:0 18px 40px rgba(255,77,141,.55),inset 0 1px 0 rgba(255,255,255,.4)}
.btn:hover:before{left:150%}
.btn:active{transform:scale(.96)}
.btn.ghost{background:rgba(255,255,255,.08);box-shadow:inset 0 0 0 1px var(--line)}
.btn.ghost:hover{box-shadow:inset 0 0 0 1px rgba(255,255,255,.35),0 12px 30px rgba(0,0,0,.35)}
.btn.discord{background:#5865f2;box-shadow:0 10px 30px rgba(88,101,242,.45),inset 0 1px 0 rgba(255,255,255,.3)}
.btn.warm{background:linear-gradient(120deg,var(--orange),var(--pink));box-shadow:0 10px 30px rgba(255,159,28,.4),inset 0 1px 0 rgba(255,255,255,.35)}
.btn.sm{padding:8px 16px;min-height:38px;font-size:.88rem}
.btn.ok{background:linear-gradient(135deg,#16a34a,var(--lime));color:#07210f}
.btn.bad{background:linear-gradient(135deg,#e11d48,var(--orange))}
.btn[disabled]{opacity:.5;cursor:not-allowed}
.rip{position:absolute;border-radius:50%;background:rgba(255,255,255,.55);transform:scale(0);animation:rip .65s ease-out forwards;pointer-events:none}
@keyframes rip{to{transform:scale(4);opacity:0}}
label{display:block;font-size:.88rem;color:var(--mute);margin:14px 0 6px}
input,textarea,select{width:100%;padding:14px 16px;border-radius:16px;border:1px solid var(--line);background:rgba(255,255,255,.07);color:var(--ink);font:inherit;font-size:16px;transition:border-color .25s,background .25s,box-shadow .25s}
input:focus,textarea:focus,select:focus{outline:0;border-color:var(--mint);background:rgba(255,255,255,.1);box-shadow:0 0 0 4px rgba(45,212,191,.18),0 0 24px rgba(45,212,191,.18)}
textarea{min-height:110px;resize:vertical}
.chk{display:flex;align-items:center;gap:8px;margin:0}.chk input{width:auto}
.shake{animation:shake .5s}
@keyframes shake{20%,60%{translate:-8px 0}40%,80%{translate:8px 0}}

/* ---------- hero ---------- */
.hero{min-height:100vh;min-height:100svh;display:flex;align-items:center;padding-top:130px}
.hero .big{font-size:clamp(2.6rem,7vw,5.2rem);font-weight:800;max-width:12ch}
.wd{display:inline-block;overflow:hidden;vertical-align:bottom;padding:0 .04em .12em}
.w{display:inline-block;transform:translateY(115%) rotate(6deg)}
body.ready .w{animation:wup .95s var(--ease) both;animation-delay:calc(var(--i)*.09s + .1s)}
@keyframes wup{to{transform:none}}
.fadeup{opacity:0}
body.ready .fadeup{animation:fup .9s var(--ease) both;animation-delay:var(--fd,.5s)}
@keyframes fup{from{opacity:0;translate:0 24px}to{opacity:1;translate:0 0}}
.hero p.lead{font-size:clamp(1.05rem,2.2vw,1.3rem);color:var(--mute);max-width:46ch;margin:22px 0 22px}
.typed{display:block;min-height:1.7em;font-weight:700;font-size:1.1rem;background:linear-gradient(90deg,var(--pink),var(--orange),var(--yellow),var(--lime),var(--mint),var(--blue),var(--violet),var(--pink));background-size:300% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:shim 6s linear infinite}
.typed:after{content:"";display:inline-block;width:2px;height:1.1em;background:var(--pink);margin-left:3px;vertical-align:-.15em;animation:blink .8s steps(1) infinite}
@keyframes shim{to{background-position:300% 0}}
.cta{display:flex;flex-wrap:wrap;gap:12px}
.hero-grid{display:grid;grid-template-columns:1.1fr .9fr;gap:clamp(24px,4vw,48px);align-items:center}
.stack{position:relative}
.term{padding:0;overflow:hidden;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.88rem}
.tb{display:flex;gap:7px;align-items:center;padding:14px 16px;border-bottom:1px solid var(--line)}
.tb i{width:11px;height:11px;border-radius:50%;background:var(--pink)}.tb i:nth-child(2){background:var(--yellow)}.tb i:nth-child(3){background:var(--lime)}
.tb span{margin-left:10px;color:var(--mute);font-size:.8rem}
.term pre{padding:18px 20px;color:#e4dcff;white-space:pre-wrap;line-height:1.8;min-height:250px}
.term b{color:var(--mint);font-weight:500}.term em{color:var(--lime);font-style:normal}
.chip{position:absolute;padding:8px 16px;border-radius:999px;font-weight:600;font-size:.85rem;background:rgba(20,12,34,.8);border:1px solid var(--line);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);z-index:2;animation:flt 5s ease-in-out infinite}
.chip.c1{top:-18px;right:8%;color:var(--yellow)}.chip.c2{bottom:14%;left:-20px;color:var(--lime);animation-delay:-1.6s}.chip.c3{bottom:-18px;right:14%;color:var(--pink);animation-delay:-3.2s}
@keyframes flt{50%{translate:0 -12px}}
@media(max-width:900px){.hero-grid{grid-template-columns:1fr}.hero{padding-top:110px}}
@media(max-width:560px){.chip{display:none}}

/* ---------- stats / grids ---------- */
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,160px),1fr));gap:14px}
.stat{padding:22px}
.stat b{display:block;font:800 clamp(1.8rem,4vw,2.7rem) "Bricolage Grotesque";letter-spacing:-.02em}
.stat:nth-child(1) b{color:var(--pink)}.stat:nth-child(2) b{color:var(--orange)}.stat:nth-child(3) b{color:var(--lime)}.stat:nth-child(4) b{color:var(--mint)}
.stat span{color:var(--mute);font-size:.9rem}
.grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}
.card{padding:26px;container-type:inline-size}
.card h3{font-size:1.25rem;margin:14px 0 8px}.card p{color:var(--mute);font-size:.96rem}
.ico{width:48px;height:48px;border-radius:15px;display:grid;place-items:center;background:color-mix(in srgb,var(--ic,#a855f7) 22%,transparent);border:1px solid color-mix(in srgb,var(--ic,#a855f7) 55%,transparent);animation:flt 4.5s ease-in-out infinite;transition:transform .5s var(--spring)}
.card:hover .ico{transform:rotate(-10deg) scale(1.15)}
.ico svg{width:23px;height:23px;stroke:var(--ic,#fff);fill:none;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.marq{overflow:hidden;mask-image:linear-gradient(90deg,transparent,#000 12%,#000 88%,transparent);-webkit-mask-image:linear-gradient(90deg,transparent,#000 12%,#000 88%,transparent)}
.marq div{display:flex;gap:46px;width:max-content;animation:mq 32s linear infinite;color:var(--mute);font:600 1.15rem "Bricolage Grotesque"}
.marq.rev div{animation-direction:reverse;animation-duration:38s}
.marq span:nth-child(5n+1){color:var(--pink)}.marq span:nth-child(5n+2){color:var(--orange)}.marq span:nth-child(5n+3){color:var(--lime)}.marq span:nth-child(5n+4){color:var(--mint)}.marq span:nth-child(5n){color:var(--violet)}
@keyframes mq{to{transform:translateX(-50%)}}
.steps{display:grid;gap:14px}
.step{display:flex;gap:18px;padding:22px;align-items:flex-start}
.step:before{counter-increment:s;content:counter(s);flex:none;width:40px;height:40px;border-radius:50%;display:grid;place-items:center;font-weight:700;color:#14061f;background:var(--sc,var(--pink));animation:ring 2.6s ease-out infinite}
.steps{counter-reset:s}
.step:nth-child(1){--sc:var(--pink)}.step:nth-child(2){--sc:var(--orange)}.step:nth-child(3){--sc:var(--lime)}.step:nth-child(4){--sc:var(--mint)}
@keyframes ring{0%{box-shadow:0 0 0 0 color-mix(in srgb,var(--sc) 60%,transparent)}100%{box-shadow:0 0 0 16px transparent}}
.step h3{font-size:1.1rem;margin-bottom:4px}

/* ---------- plans ---------- */
.plans{display:grid;gap:18px;grid-template-columns:repeat(auto-fit,minmax(min(100%,255px),1fr));align-items:stretch}
.plan{--ac:var(--pink);padding:28px;display:flex;flex-direction:column;container-type:inline-size}
.plan.pop:after{content:"";position:absolute;inset:-1px;border-radius:inherit;padding:2px;pointer-events:none;
background:conic-gradient(from var(--ang),var(--pink),var(--orange),var(--yellow),var(--lime),var(--mint),var(--blue),var(--violet),var(--pink));
-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0);mask-composite:exclude;animation:spin 5s linear infinite}
@keyframes spin{to{--ang:360deg}}
.plan .tag{position:absolute;top:-13px;right:22px;padding:4px 14px;border-radius:999px;background:linear-gradient(120deg,var(--pink),var(--orange));font-size:.78rem;font-weight:700;animation:tagp 2s ease-in-out infinite;z-index:2}
@keyframes tagp{50%{scale:1.08}}
.plan h3{font-size:1.3rem}
.price{font:800 2.8rem "Bricolage Grotesque";margin:12px 0 2px;letter-spacing:-.03em;color:var(--ac)}.price small{font:500 .95rem Figtree;color:var(--mute)}
.plan.in .price{animation:pop .8s var(--spring) .25s both}
@keyframes pop{from{opacity:0;scale:.5}}
.spec{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:18px 0;padding:14px 0;border-block:1px solid var(--line);text-align:center}
.spec b{display:block;font-size:1rem;color:var(--ac)}.spec span{font-size:.75rem;color:var(--mute)}
.plan ul{list-style:none;margin-bottom:24px;flex:1}
.plan li{display:flex;gap:10px;padding:5px 0;color:#e4dff5;font-size:.95rem}
.plan li:before{content:"";flex:none;width:18px;height:18px;margin-top:3px;background:var(--ac);
-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='3.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12l5 5 9-10'/%3E%3C/svg%3E") center/16px no-repeat;
mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='3.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12l5 5 9-10'/%3E%3C/svg%3E") center/16px no-repeat}
@container (max-width:250px){.spec{grid-template-columns:1fr}.price{font-size:2.3rem}}

/* ---------- infrastructure ---------- */
.infra{display:grid;grid-template-columns:1.35fr .65fr;gap:16px;align-items:start}
.shot{padding:0;overflow:hidden}
.shot .tb span{font-family:ui-monospace,Menlo,monospace}
.shotimg{position:relative;overflow:hidden;background:#000;aspect-ratio:1100/449}
.shotimg img{display:block;width:100%;height:100%;object-fit:cover;transition:transform .8s var(--ease)}
.shot:hover .shotimg img{transform:scale(1.05)}
.scan{position:absolute;left:0;right:0;height:30%;pointer-events:none;background:linear-gradient(transparent,rgba(45,212,191,.2),transparent);animation:scan 4.5s linear infinite}
@keyframes scan{from{top:-30%}to{top:100%}}
.specs{display:grid;gap:12px}
.mini{padding:18px 20px}.mini h3{margin:10px 0 2px;font-size:1.05rem}.mini p{margin:0}
@media(max-width:900px){.infra{grid-template-columns:1fr}.specs{grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr))}}

/* ---------- faq ---------- */
details{padding:0;margin-bottom:12px;overflow:hidden}
summary{list-style:none;cursor:pointer;padding:20px 24px;min-height:44px;font-weight:600;display:flex;justify-content:space-between;gap:16px;align-items:center}
summary::-webkit-details-marker{display:none}
summary:after{content:"+";font-size:1.6rem;line-height:1;color:var(--pink);transition:transform .35s var(--spring)}
details[open] summary:after{transform:rotate(135deg);color:var(--lime)}
details p{padding:0 24px 22px;color:var(--mute)}

/* ---------- auth + dash ---------- */
.center{min-height:100vh;min-height:100svh;display:grid;place-items:center;padding:120px 0 60px}
.auth{width:min(440px,100%);padding:clamp(24px,5vw,38px)}
.auth h1{font-size:2rem;margin-bottom:6px}
.or{display:flex;align-items:center;gap:12px;color:var(--mute);font-size:.85rem;margin:20px 0}.or:before,.or:after{content:"";flex:1;height:1px;background:var(--line)}
.full{width:100%}
.alt{text-align:center;margin-top:18px;color:var(--mute);font-size:.94rem}.alt a{color:var(--mint);font-weight:600}
.pg{padding-top:120px;min-height:100vh;min-height:100svh}
.pg h1{font-size:clamp(1.9rem,4vw,2.7rem);margin-bottom:6px}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;font-size:.92rem;min-width:560px}
th{text-align:left;color:var(--mute);font-weight:500;padding:12px 16px;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:14px 16px;border-bottom:1px solid rgba(255,255,255,.07);vertical-align:middle}
tbody tr,table tr{animation:rowin .5s var(--ease) both;transition:background .25s}
table tr:nth-child(2){animation-delay:.04s}table tr:nth-child(3){animation-delay:.08s}table tr:nth-child(4){animation-delay:.12s}table tr:nth-child(5){animation-delay:.16s}table tr:nth-child(6){animation-delay:.2s}table tr:nth-child(7){animation-delay:.24s}table tr:nth-child(8){animation-delay:.28s}table tr:nth-child(n+9){animation-delay:.32s}
table tr:hover td{background:rgba(255,255,255,.04)}
@keyframes rowin{from{opacity:0;translate:-16px 0}}
tr:last-child td{border-bottom:0}
.pill{display:inline-block;padding:3px 12px;border-radius:999px;font-size:.78rem;font-weight:600;background:rgba(255,255,255,.1)}
.pill.active{background:rgba(163,230,53,.18);color:var(--lime)}.pill.pending{background:rgba(253,224,71,.18);color:var(--yellow);animation:pp 1.6s ease-in-out infinite}
@keyframes pp{50%{box-shadow:0 0 0 6px rgba(253,224,71,.12)}}
.pill.rejected,.pill.cancelled{background:rgba(251,113,133,.18);color:#fda4af}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.tabs{display:flex;gap:6px;overflow-x:auto;padding:6px;margin:22px 0;border-radius:999px;scrollbar-width:none}
.tabs::-webkit-scrollbar{display:none}
.tabs a{padding:10px 18px;min-height:44px;display:inline-flex;align-items:center;border-radius:999px;color:var(--mute);white-space:nowrap;font-weight:500;transition:.25s}
.tabs a.on{background:linear-gradient(120deg,var(--pink),var(--violet));color:#fff}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:16px}
.pbox{padding:20px;margin-bottom:14px}
.pbox .g{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:0 12px}
.pay{display:grid;grid-template-columns:auto 1fr;gap:28px;padding:28px;align-items:center}
.qr{background:#fff;padding:14px;border-radius:20px;width:max-content;max-width:100%}.qr canvas,.qr img{display:block;max-width:100%;height:auto!important}
.apps{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:16px 0}
@media(max-width:700px){.pay{grid-template-columns:1fr;justify-items:center;text-align:center}.apps{width:100%}}
code.cp{background:rgba(255,255,255,.1);padding:4px 10px;border-radius:10px;cursor:pointer;user-select:all}

/* ---------- order tracker + badge ---------- */
.trk{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;padding:18px 14px;margin:20px 0 0}
.ts{display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center;font-size:.8rem;color:var(--mute);position:relative}
.ts i{width:22px;height:22px;border-radius:50%;border:2px solid var(--line);background:rgba(255,255,255,.05);display:block;z-index:1}
.ts:not(:last-child):after{content:"";position:absolute;top:10px;left:calc(50% + 16px);right:calc(-50% + 16px);height:2px;background:var(--line)}
.ts.done i{background:var(--lime);border-color:var(--lime)}.ts.done:not(:last-child):after{background:var(--lime)}
.ts.done{color:#e8e4f5}
.ts.now i{border-color:var(--yellow);animation:pp 1.6s ease-in-out infinite;background:rgba(253,224,71,.25)}.ts.now{color:var(--yellow)}
.ts.bad i{border-color:var(--err);background:rgba(251,113,133,.3);animation:none}.ts.bad{color:var(--err)}
.badge{display:inline-grid;place-items:center;min-width:20px;height:20px;padding:0 6px;margin-left:8px;border-radius:999px;background:var(--pink);color:#fff;font-size:.75rem;font-weight:700;animation:tagp 1.8s ease-in-out infinite}
a.stat{display:block}

/* ---------- toast, misc ---------- */
.toasts{position:fixed;top:calc(84px + env(safe-area-inset-top));left:50%;transform:translateX(-50%);z-index:300;display:grid;gap:10px;width:min(460px,100% - 28px)}
.toast{position:relative;overflow:hidden;padding:14px 18px;border-radius:18px;font-weight:500;font-size:.95rem;background:rgba(18,10,30,.88);-webkit-backdrop-filter:blur(24px);backdrop-filter:blur(24px);border:1px solid var(--line);
box-shadow:0 14px 40px rgba(0,0,0,.45);animation:tin .55s var(--spring)}
.toast:after{content:"";position:absolute;left:0;bottom:0;height:3px;width:100%;background:linear-gradient(90deg,var(--pink),var(--orange));transform-origin:left;animation:tbar 4.8s linear forwards}
.toast.ok{border-color:rgba(163,230,53,.6)}.toast.ok:after{background:var(--lime)}
.toast.err{border-color:rgba(251,113,133,.65)}.toast.err:after{background:var(--err)}
.toast.out{opacity:0;transform:translateY(-12px);transition:.4s}
@keyframes tin{from{opacity:0;transform:translateY(-22px) scale(.92)}}
@keyframes tbar{to{transform:scaleX(0)}}
.ann{text-align:center;padding:10px 16px;font-size:.9rem;background:linear-gradient(90deg,rgba(255,77,141,.35),rgba(168,85,247,.3),rgba(45,212,191,.28));border-bottom:1px solid var(--line)}
#btt{position:fixed;right:max(16px,env(safe-area-inset-right));bottom:max(16px,env(safe-area-inset-bottom));z-index:120;width:48px;height:48px;border-radius:50%;border:1px solid var(--line);cursor:pointer;color:#fff;display:grid;place-items:center;
background:rgba(30,16,46,.8);-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px);scale:0;opacity:0;transition:scale .5s var(--spring),opacity .3s}
#btt.show{scale:1;opacity:1}#btt:hover{background:linear-gradient(135deg,var(--pink),var(--violet))}
#btt svg{width:20px;height:20px;stroke:#fff;fill:none;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
.mcta{display:none}

/* ---------- footer ---------- */
footer{border-top:1px solid var(--line);padding:46px 0 34px;margin-top:40px;color:var(--mute);font-size:.92rem}
.fgrid{display:grid;grid-template-columns:2fr 1fr 1fr;gap:30px}
.fgrid a:not(.brand){display:block;width:max-content;padding:4px 0;position:relative}
.fgrid a:not(.brand):after{content:"";position:absolute;left:0;bottom:2px;height:2px;width:100%;background:linear-gradient(90deg,var(--pink),var(--orange));transform:scaleX(0);transform-origin:left;transition:transform .35s var(--ease)}
.fgrid a:not(.brand):hover{color:#fff}.fgrid a:not(.brand):hover:after{transform:scaleX(1)}

/* ---------- scroll reveal (uses individual transform props so tilt can own `transform`) ---------- */
.rv{opacity:0;translate:0 40px;scale:.96;filter:blur(7px);transition:opacity .9s var(--ease),translate .9s var(--ease),scale .9s var(--ease),filter .9s var(--ease);transition-delay:var(--d,0s)}
.rv.l{translate:-56px 0}.rv.r{translate:56px 0}
.rv.in{opacity:1;translate:0 0;scale:1;filter:none}

/* ---------- responsive tuning ---------- */
@media(min-width:1500px){.wrap{width:min(1280px,100% - 64px)}nav.top .bar,.links{max-width:1280px}}
@media(max-width:1024px){.fgrid{gap:22px}.hero .big{max-width:13ch}}
@media(max-width:700px){
 .fgrid{grid-template-columns:1fr 1fr}.fgrid>div:first-child{grid-column:1/-1}
 .mcta{display:flex;position:fixed;left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom));z-index:140;gap:10px;padding:10px;border-radius:999px;translate:0 160%;transition:translate .5s var(--spring)}
 .mcta.show{translate:0 0}.mcta .btn{flex:1}
 #btt{bottom:calc(84px + env(safe-area-inset-bottom))}
 .toasts{top:calc(78px + env(safe-area-inset-top))}
}
@media(max-width:380px){body{font-size:15px}.btn{padding:12px 18px}.wrap{width:calc(100% - 24px)}.spec{grid-template-columns:1fr 1fr 1fr;font-size:.9rem}.card,.plan{padding:20px}}
@media(max-height:520px) and (orientation:landscape){.hero{min-height:auto;padding-top:96px;padding-bottom:30px}.center{padding:90px 0 30px}.pg{padding-top:96px}}
@media(hover:none){.btn:hover{transform:none}.spot:before{display:none}#cg{display:none}}
@media(pointer:coarse){.btn.sm{min-height:44px}.links a,.links button.lk{min-height:48px}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;scroll-behavior:auto!important}
 .rv{opacity:1;translate:none;scale:1;filter:none}.w{transform:none}.fadeup{opacity:1}}
@media(prefers-reduced-transparency:reduce){.glass,.chip,.toast,.links{-webkit-backdrop-filter:none;backdrop-filter:none;background:rgba(24,14,38,.96)}}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){.glass,.chip,.toast,#btt{background:rgba(24,14,38,.92)}}
@media(forced-colors:active){.glass,.btn,input,.toast{border:1px solid CanvasText}.btn{forced-color-adjust:none}}
@media print{.bg,#cg,#fx,#sp,nav.top,#btt,.mcta,#intro,footer,.toasts{display:none!important}body{background:#fff;color:#000}.glass{box-shadow:none;border:1px solid #999;background:none;backdrop-filter:none}.rv,.w,.fadeup{opacity:1!important;translate:none!important;transform:none!important;filter:none!important}}
"""

JS = r"""
(function(){
 'use strict';
 var $=function(s,c){return(c||document).querySelector(s)},$$=function(s,c){return[].slice.call((c||document).querySelectorAll(s))};
 var fine=matchMedia('(hover:hover) and (pointer:fine)').matches;
 var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
 var PAL=['#ff4d8d','#ff9f1c','#fde047','#a3e635','#2dd4bf','#4f8cff','#a855f7'];
 var TILT='.card,.plan,.stat,.step,.term,.auth,.pay,.shot';

 /* ---------- toasts ---------- */
 function toast(msg,cls){var box=$('.toasts');var t=document.createElement('div');t.className='toast '+(cls||'ok');t.textContent=msg;box.appendChild(t);
  setTimeout(function(){t.classList.add('out');setTimeout(function(){t.remove()},420)},4800)}
 $$('.toast').forEach(function(t,i){setTimeout(function(){t.classList.add('out');setTimeout(function(){t.remove()},420)},4800+i*400)});
 if($('.toast.err')){$$('.auth,form.card').forEach(function(f){f.classList.add('shake')})}

 /* ---------- intro: "SiftNodes" typed at 200ms per letter on every load ---------- */
 var intro=$('#intro'),started=false;
 function ready(){document.body.classList.add('ready');start()}
 $$('.split').forEach(function(el){el.innerHTML=el.textContent.trim().split(/\s+/).map(function(w,i){return'<span class="wd"><span class="w" style="--i:'+i+'">'+w+'</span></span>'}).join(' ')});
 if(intro){var t=$('#introText'),word='SiftNodes',i=0;document.body.classList.add('lock');
  var iv=setInterval(function(){t.textContent=word.slice(0,++i);
   if(i>=word.length){clearInterval(iv);setTimeout(function(){intro.classList.add('done');document.body.classList.remove('lock');setTimeout(function(){intro.remove();ready()},500)},550)}},200);
 }else ready();

 function start(){
  if(started)return;started=true;
  var ty=$('.typed');
  if(ty){var ph=JSON.parse(ty.dataset.p),pi=0,ci=0,del=false;
   (function tick(){var s=ph[pi];ci+=del?-1:1;ty.textContent=s.slice(0,ci);var d=del?32:70;
    if(!del&&ci===s.length){del=true;d=1700}else if(del&&ci===0){del=false;pi=(pi+1)%ph.length;d=350}setTimeout(tick,d)})()}
  var tp=$('#termOut');
  if(tp){var lines=JSON.parse(tp.dataset.l),li=0,out='';
   (function nx(){if(li>=lines.length){setTimeout(function(){li=0;out='';tp.innerHTML='';nx()},4200);return}
    out+=lines[li++]+'\n';tp.innerHTML=out;setTimeout(nx,li===1?500:760)})()}
 }

 /* ---------- counters ---------- */
 $$('[data-count]').forEach(function(el){var n=+el.dataset.count,suf=el.dataset.suf||'',sh=false;
  new IntersectionObserver(function(e,o){if(e[0].isIntersecting&&!sh){sh=true;var t0=performance.now();
   (function f(t){var p=Math.min((t-t0)/1500,1);el.textContent=Math.round(n*(1-Math.pow(1-p,3)))+suf;if(p<1)requestAnimationFrame(f)})(t0);o.disconnect()}},{threshold:.6}).observe(el)});

 /* ---------- reveal on scroll ---------- */
 var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.1,rootMargin:'0px 0px -5% 0px'});
 $$('.rv').forEach(function(el){io.observe(el)});

 /* ---------- nav ---------- */
 var bg=$('.burger'),ln=$('.links');
 if(bg)bg.addEventListener('click',function(){var o=ln.classList.toggle('open');bg.setAttribute('aria-expanded',o)});
 $$('.links a').forEach(function(a){a.addEventListener('click',function(){ln.classList.remove('open');if(bg)bg.setAttribute('aria-expanded',false)})});

 /* ---------- scroll effects ---------- */
 var sp=$('#sp'),nav=$('nav.top'),btt=$('#btt'),cta=$('#mcta'),bgel=$('.bg'),lastY=0,tick=false;
 function onScroll(){var y=window.scrollY,h=document.documentElement.scrollHeight-innerHeight;
  sp.style.transform='scaleX('+(h>0?y/h:0)+')';nav.classList.toggle('sc',y>20);
  if(y>lastY+4&&y>260&&!$('.links.open'))nav.classList.add('hide');else if(y<lastY-4)nav.classList.remove('hide');
  lastY=y;btt.classList.toggle('show',y>700);if(cta)cta.classList.toggle('show',y>500);bgel.style.setProperty('--sy',y);tick=false}
 addEventListener('scroll',function(){if(!tick){tick=true;requestAnimationFrame(onScroll)}},{passive:true});onScroll();
 btt.addEventListener('click',function(){scrollTo({top:0,behavior:'smooth'})});

 /* ---------- star field ---------- */
 var cv=$('#stars'),cx2=cv.getContext('2d'),W,H,dpr,stars=[],mx=0,my=0;
 function size(){dpr=Math.min(window.devicePixelRatio||1,2);W=cv.width=innerWidth*dpr;H=cv.height=innerHeight*dpr;
  var n=Math.round(innerWidth*innerHeight/15000);stars=[];
  for(var k=0;k<n;k++)stars.push({x:Math.random()*W,y:Math.random()*H,r:(Math.random()*1.5+.3)*dpr,s:Math.random()*.3+.05,t:Math.random()*6.28,c:PAL[Math.random()*PAL.length|0],z:Math.random()})}
 function drawStars(t){cx2.clearRect(0,0,W,H);
  for(var k=0;k<stars.length;k++){var s=stars[k];if(!reduce){s.y-=s.s*dpr*.3;if(s.y<-5)s.y=H+5}
   cx2.globalAlpha=(.3+.7*Math.abs(Math.sin(t/900+s.t)))*.85;cx2.fillStyle=s.c;cx2.beginPath();cx2.arc(s.x+mx*s.z*34*dpr,s.y+my*s.z*34*dpr,s.r,0,6.283);cx2.fill()}
  if(!reduce)requestAnimationFrame(drawStars)}
 size();requestAnimationFrame(drawStars);
 addEventListener('pointermove',function(e){mx=e.clientX/innerWidth-.5;my=e.clientY/innerHeight-.5},{passive:true});

 /* ---------- cursor glow ---------- */
 if(fine&&!reduce){var cg=$('#cg'),gx=0,gy=0,tx=0,ty=0;
  addEventListener('pointermove',function(e){tx=e.clientX;ty=e.clientY;cg.style.opacity=1},{passive:true});
  document.addEventListener('pointerleave',function(){cg.style.opacity=0});
  (function l(){gx+=(tx-gx)*.12;gy+=(ty-gy)*.12;cg.style.transform='translate3d('+(gx-200)+'px,'+(gy-200)+'px,0)';requestAnimationFrame(l)})()}

 /* ---------- confetti / dust ---------- */
 var fx=$('#fx'),fc=fx.getContext('2d'),parts=[],fxRun=false;
 function fxSize(){fx.width=innerWidth;fx.height=innerHeight}fxSize();
 function burst(x,y,n,pw,g){for(var k=0;k<n;k++){var a=Math.random()*6.283,s=(Math.random()*.6+.4)*pw;
   parts.push({x:x,y:y,vx:Math.cos(a)*s,vy:Math.sin(a)*s-pw*.45,r:Math.random()*5+2,c:PAL[Math.random()*PAL.length|0],rot:Math.random()*6,vr:(Math.random()-.5)*.4,life:1,g:g||.35})}
  if(!fxRun){fxRun=true;requestAnimationFrame(fxLoop)}}
 function fxLoop(){fc.clearRect(0,0,fx.width,fx.height);
  parts=parts.filter(function(p){return p.life>0&&p.y<fx.height+30});
  parts.forEach(function(p){p.vy+=p.g;p.x+=p.vx;p.y+=p.vy;p.vx*=.99;p.rot+=p.vr;p.life-=.0075;
   fc.save();fc.globalAlpha=Math.max(p.life,0);fc.translate(p.x,p.y);fc.rotate(p.rot);fc.fillStyle=p.c;fc.fillRect(-p.r,-p.r/2,p.r*2,p.r);fc.restore()});
  if(parts.length)requestAnimationFrame(fxLoop);else{fxRun=false;fc.clearRect(0,0,fx.width,fx.height)}}

 /* ---------- card falling physics ---------- */
 var fallen=[];
 function fall(el){
  if(el._fallen)return;el._fallen=1;el.style.transform='';el.style.rotate='';
  var r=el.getBoundingClientRect(),ph=document.createElement('div');
  ph.className='ph';ph.style.cssText='height:'+r.height+'px;width:'+r.width+'px;';
  var cs=getComputedStyle(el);ph.style.gridColumn=cs.gridColumn;ph.style.gridRow=cs.gridRow;
  el.parentNode.insertBefore(ph,el);el._ph=ph;document.body.appendChild(el);el.classList.add('fallen');fallen.push(el);
  var st=el.style;st.position='fixed';st.left='0';st.top='0';st.width=r.width+'px';st.height=r.height+'px';st.margin='0';st.zIndex=500;st.transition='none';st.opacity='1';st.translate='none';st.scale='1';st.filter='none';
  var w=r.width,h=r.height,x=r.left+w/2,y=r.top+h/2,vx=(Math.random()-.5)*9,vy=-7,a=0,va=(Math.random()-.5)*7,last=performance.now(),still=0;
  function frame(t){
   var dt=Math.min((t-last)/16.67,2.5);last=t;
   vy+=.9*dt;x+=vx*dt;y+=vy*dt;a+=va*dt;
   var rad=a*Math.PI/180,c=Math.abs(Math.cos(rad)),s=Math.abs(Math.sin(rad)),hw=(w*c+h*s)/2,hh=(w*s+h*c)/2,floor=innerHeight;
   if(y+hh>floor){y=floor-hh;if(Math.abs(vy)>3.5)burst(x,floor,10,5,.45);vy=-vy*.5;vx*=.88;va=va*.6+vx*.35;if(Math.abs(vy)<2.4)vy=0}
   if(x-hw<0){x=hw;vx=-vx*.6;va*=-.7}
   if(x+hw>innerWidth){x=innerWidth-hw;vx=-vx*.6;va*=-.7}
   if(vy===0&&y+hh>=floor-.5){vx*=.9;va*=.88;var tg=Math.round(a/180)*180;a+=(tg-a)*.12*dt;
    if(Math.abs(vx)<.05&&Math.abs(va)<.05&&Math.abs(tg-a)<.3)still++}
   el.style.transform='translate3d('+(x-w/2)+'px,'+(y-h/2)+'px,0) rotate('+a+'deg)';
   if(still>20){el._rest=true;return}
   requestAnimationFrame(frame)}
  el._wake=function(){if(el._rest){el._rest=false;still=0;vy=0;requestAnimationFrame(function(t){last=t;frame(t)})}};
  requestAnimationFrame(function(t){last=t;frame(t)});
  toast('Whoa, it fell! Click it to put it back.','ok');
 }
 function restore(el){
  var ph=el._ph;if(!ph)return;ph.scrollIntoView({block:'center',behavior:'instant'});
  var r=ph.getBoundingClientRect();
  el.style.transition='transform .85s cubic-bezier(.34,1.56,.64,1)';
  el.style.transform='translate3d('+r.left+'px,'+r.top+'px,0) rotate(0deg)';
  setTimeout(function(){
   ['position','left','top','width','height','margin','zIndex','transition','transform','translate','scale','filter','opacity'].forEach(function(p){el.style[p]=''});
   el.classList.remove('fallen');ph.parentNode.insertBefore(el,ph);ph.remove();el._fallen=0;el._ph=null;el._rest=false;
   fallen=fallen.filter(function(f){return f!==el});burst(r.left+r.width/2,r.top+r.height/2,22,6)},880)}

 /* ---------- card tilt (spring physics = weight) ---------- */
 function initTilt(el){
  if(el._t)return;el._t=1;el.classList.add('tl');
  var S={rx:0,ry:0,z:0,s:1,vx:0,vy:0,vz:0,vs:0,tx:0,ty:0,tz:0,ts:1},raf=0,active=false,down=false,hits=0,hitT=0,hitTimer=0;
  function loop(){
   if(el._fallen){raf=0;return}
   var k=.085,d=.8;
   S.vx=(S.vx+(S.tx-S.rx)*k)*d;S.rx+=S.vx;S.vy=(S.vy+(S.ty-S.ry)*k)*d;S.ry+=S.vy;
   S.vz=(S.vz+(S.tz-S.z)*k)*d;S.z+=S.vz;S.vs=(S.vs+(S.ts-S.s)*k)*d;S.s+=S.vs;
   el.style.transform='perspective(1000px) rotateX('+S.rx.toFixed(2)+'deg) rotateY('+S.ry.toFixed(2)+'deg) translateZ('+S.z.toFixed(1)+'px) scale('+S.s.toFixed(4)+')';
   var rest=Math.abs(S.vx)+Math.abs(S.vy)+Math.abs(S.vz)+Math.abs(S.vs*50)<.01&&Math.abs(S.tx-S.rx)+Math.abs(S.ty-S.ry)+Math.abs(S.tz-S.z)<.02;
   if(rest&&!active){el.style.transform='';raf=0;return}
   raf=requestAnimationFrame(loop)}
  function go(){if(!raf)raf=requestAnimationFrame(loop)}
  function aim(e){
   if(el._fallen)return;
   var typing=document.activeElement&&el.contains(document.activeElement)&&/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
   var r=el.getBoundingClientRect(),px=(e.clientX-r.left)/r.width-.5,py=(e.clientY-r.top)/r.height-.5;
   var m=Math.max(5,Math.min(15,1000/Math.max(r.width,r.height)));if(typing)m=2;
   S.ty=px*m*2;S.tx=-py*m*2;S.tz=down?-28:-6;S.ts=down?.972:1;
   el.style.setProperty('--x',(e.clientX-r.left)+'px');el.style.setProperty('--y',(e.clientY-r.top)+'px');
   active=true;el.classList.add('tilting');go()}
  function release(){active=false;down=false;S.tx=S.ty=S.tz=0;S.ts=1;el.classList.remove('tilting');go()}
  el.addEventListener('pointermove',function(e){if(e.pointerType==='touch'&&!down)return;aim(e)});
  el.addEventListener('pointerdown',function(e){if(el._fallen)return;down=true;aim(e)});
  el.addEventListener('pointerup',function(e){down=false;if(e.pointerType==='touch')release();else aim(e)});
  el.addEventListener('pointerleave',release);
  el.addEventListener('pointercancel',release);
  el.addEventListener('click',function(e){
   if(el._fallen){if(el._rest&&!e.target.closest('a,button,input,select,textarea,summary,label'))restore(el);return}
   if(e.target.closest('a,button,input,select,textarea,summary,label'))return;
   var now=Date.now();if(now-hitT>4000)hits=0;hitT=now;hits++;
   el.style.setProperty('--hits',hits);el.style.setProperty('--hot',hits/10);
   el.classList.remove('hit');void el.offsetWidth;el.classList.add('hit');
   burst(e.clientX,e.clientY,5+hits,3+hits*.4,.3);
   clearTimeout(hitTimer);hitTimer=setTimeout(function(){hits=0;el.style.setProperty('--hot',0)},4000);
   if(hits===6)toast('This card is starting to wobble...','ok');
   if(hits>=10){hits=0;el.style.setProperty('--hot',0);fall(el)}
  });
 }
 $$(TILT).forEach(function(el){if(!el.hasAttribute('data-notilt'))initTilt(el)});
 addEventListener('resize',function(){fxSize();size();fallen.forEach(function(f){f._wake&&f._wake()})});
 addEventListener('orientationchange',function(){setTimeout(function(){fxSize();size();fallen.forEach(function(f){f._wake&&f._wake()})},300)});

 /* ---------- secrets ---------- */
 function inView(el){var r=el.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight}
 function storm(){var els=$$(TILT).filter(function(el){return !el._fallen&&inView(el)});
  toast('Secret unlocked: gravity storm!','ok');els.forEach(function(el,i){setTimeout(function(){fall(el)},i*150)})}
 function party(){document.body.classList.add('party');toast('Secret unlocked: party mode!','ok');
  for(var k=0;k<6;k++)setTimeout(function(){burst(Math.random()*innerWidth,innerHeight*.3,60,9,.25)},k*350);
  setTimeout(function(){document.body.classList.remove('party')},12000)}
 var kk=[38,38,40,40,37,39,37,39,66,65],kp=0;
 addEventListener('keydown',function(e){kp=(e.keyCode===kk[kp])?kp+1:(e.keyCode===kk[0]?1:0);if(kp===kk.length){kp=0;party()}});
 var brand=$('nav .brand'),bc=0,bt=0;
 if(brand)brand.addEventListener('click',function(e){
  if(location.pathname!=='/')return;
  e.preventDefault();scrollTo({top:0,behavior:'smooth'});
  var n=Date.now();if(n-bt>2000)bc=0;bt=n;bc++;if(bc>=7){bc=0;storm()}});
 try{console.log('%cSiftNodes','font:800 28px sans-serif;color:#ff4d8d','\nLooking for secrets? Try the Konami code, or click the logo 7 times on the home page.')}catch(x){}

 /* ---------- buttons: ripple + magnetic ---------- */
 $$('.btn').forEach(function(b){
  b.addEventListener('pointerdown',function(e){var r=b.getBoundingClientRect(),s=Math.max(r.width,r.height),d=document.createElement('span');
   d.className='rip';d.style.cssText='width:'+s+'px;height:'+s+'px;left:'+(e.clientX-r.left-s/2)+'px;top:'+(e.clientY-r.top-s/2)+'px';b.appendChild(d);setTimeout(function(){d.remove()},700)});
  if(fine&&!reduce){
   b.addEventListener('pointermove',function(e){var r=b.getBoundingClientRect();b.style.translate=((e.clientX-r.left-r.width/2)*.2)+'px '+((e.clientY-r.top-r.height/2)*.3)+'px'});
   b.addEventListener('pointerleave',function(){b.style.translate=''})}
 });

 /* ---------- smooth FAQ accordion ---------- */
 $$('details').forEach(function(d){var s=d.querySelector('summary');
  s.addEventListener('click',function(e){e.preventDefault();if(reduce){d.open=!d.open;return}
   if(d.open){var a=d.animate({height:[d.offsetHeight+'px',s.offsetHeight+'px']},{duration:300,easing:'ease'});a.onfinish=function(){d.open=false}}
   else{var h0=s.offsetHeight;d.open=true;var h1=d.scrollHeight+2;d.animate({height:[h0+'px',h1+'px']},{duration:380,easing:'cubic-bezier(.2,.8,.2,1)'})}})});

 /* ---------- misc ---------- */
 $$('.cp').forEach(function(c){c.addEventListener('click',function(){if(navigator.clipboard)navigator.clipboard.writeText(c.textContent.trim());var o=c.textContent;c.textContent='Copied';setTimeout(function(){c.textContent=o},1100)})});
 $$('form[data-confirm]').forEach(function(f){f.addEventListener('submit',function(e){if(!confirm(f.dataset.confirm))e.preventDefault()})});
 addEventListener('load',function(){var qr=$('#qr');if(qr&&window.QRCode){new QRCode(qr,{text:qr.dataset.u,width:200,height:200,correctLevel:QRCode.CorrectLevel.M})}});

 /* ---------- page leave animation ---------- */
 document.addEventListener('click',function(e){
  var a=e.target.closest('a[href]');
  if(!a||e.defaultPrevented||e.metaKey||e.ctrlKey||e.shiftKey||a.target||a.hasAttribute('download'))return;
  var u;try{u=new URL(a.href,location.href)}catch(x){return}
  if(u.origin!==location.origin||(u.pathname===location.pathname&&u.search===location.search&&u.hash))return;
  e.preventDefault();document.body.classList.add('leaving');setTimeout(function(){location.href=a.href},260)});
 addEventListener('pageshow',function(e){if(e.persisted)document.body.classList.remove('leaving')});
})();
"""

ICONS = {
    "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
    "bot": '<rect x="4" y="8" width="16" height="11" rx="3"/><path d="M12 8V4M9 13h.01M15 13h.01"/>',
    "server": '<rect x="3" y="4" width="18" height="7" rx="2"/><rect x="3" y="13" width="18" height="7" rx="2"/><path d="M7 7.5h.01M7 16.5h.01"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "pay": '<rect x="3" y="6" width="18" height="13" rx="3"/><path d="M3 10h18M7 15h3"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4z"/>',
    "box": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/>',
    "cpu": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "ram": '<rect x="2" y="7" width="20" height="9" rx="2"/><path d="M6 16v3M10 16v3M14 16v3M18 16v3M6 11h.01M10 11h.01M14 11h.01M18 11h.01"/>',
    "os": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "kernel": '<path d="M8 6l-5 6 5 6M16 6l5 6-5 6M14 4l-4 16"/>',
}
app.jinja_env.globals["icon"] = lambda n, c="#ffffff": f'<span class="ico" style="--ic:{c}"><svg viewBox="0 0 24 24">{ICONS[n]}</svg></span>'

# =========================================================================== TEMPLATES
T = {}

T["base"] = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#07060c">
<meta name="color-scheme" content="dark">
<meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="apple-mobile-web-app-title" content="{{ st.site_name }}">
<title>{% block title %}{{ st.site_name }} - Free VPS & Free Discord Bot Hosting | Fast 24/7 Hosting{% endblock %}</title>
<meta name="description" content="{% block desc %}{{ st.site_name }} offers free VPS hosting, free Discord bot hosting and fast game server hosting. Pay with Google Pay, PhonePe or Paytm. Always on, instant setup.{% endblock %}">
<meta name="keywords" content="SiftNodes, SiftNodes hosting, free VPS, free VPS hosting, free Discord bot hosting, Discord bot hosting, cheap VPS India, Minecraft hosting, Python bot hosting, 24/7 bot hosting, UPI hosting">
<meta name="robots" content="{% block robots %}index,follow,max-image-preview:large{% endblock %}">
<link rel="canonical" href="{{ st.site_url }}{{ request.path }}">
<link rel="icon" href="/logo.png" type="image/png"><link rel="apple-touch-icon" href="/logo.png"><link rel="manifest" href="/manifest.webmanifest">
<meta property="og:type" content="website"><meta property="og:site_name" content="{{ st.site_name }}">
<meta property="og:title" content="{{ st.site_name }} - Free VPS & Discord Bot Hosting"><meta property="og:description" content="{{ st.tagline }}">
<meta property="og:url" content="{{ st.site_url }}{{ request.path }}"><meta property="og:image" content="{{ st.site_url }}/logo.png">
<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{{ st.site_name }} - Free VPS & Discord Bot Hosting">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>{{ css|safe }}</style>
<noscript><style>.rv,.fadeup{opacity:1!important;translate:none!important;filter:none!important;scale:1!important}.w{transform:none!important}#intro{display:none!important}</style></noscript>
{% if ld %}{{ ld|safe }}{% endif %}
</head><body>
<a class="skip" href="#main">Skip to content</a>
<div id="sp" aria-hidden="true"></div>
<div id="intro" aria-hidden="true"><img class="il" src="/logo.png" alt="" width="120" height="120"><div class="big" id="introText"></div></div>
<div class="bg" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><canvas id="stars"></canvas></div>
<div id="cg" aria-hidden="true"></div><canvas id="fx" aria-hidden="true"></canvas>

<nav class="top"><div class="bar glass">
 <a class="brand" href="/" aria-label="{{ st.site_name }} home"><img src="/logo.png" alt="" width="36" height="36">{{ st.site_name }}</a>
 <button class="burger" aria-label="Open menu" aria-expanded="false"><span></span></button>
 <div class="links">
  <a href="/" class="{{ 'on' if page=='home' }}">Home</a>
  <a href="/plans" class="{{ 'on' if page=='plans' }}">Plans</a>
  <a href="/#infra">Infrastructure</a>
  <a href="/#faq">FAQ</a>
  {% if st.support_invite %}<a href="{{ st.support_invite }}" target="_blank" rel="noopener">Discord</a>{% endif %}
  {% if user %}
   {% if user['is_admin'] %}<a href="/admin" class="{{ 'on' if page=='admin' }}">Admin</a>{% endif %}
   <a href="/dashboard" class="{{ 'on' if page=='dash' }}" style="gap:8px">{% if user|avatar %}<img class="av" src="{{ user|avatar }}" alt="">{% endif %}{{ user['username'] }}</a>
   <form method="post" action="/logout"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="lk">Log out</button></form>
  {% else %}
   <a href="/login">Log in</a><a class="btn sm" href="/register">Get started</a>
  {% endif %}
 </div></div></nav>

<div class="toasts" role="status" aria-live="polite">{% for c,m in get_flashed_messages(with_categories=true) %}<div class="toast {{ c }}">{{ m }}</div>{% endfor %}</div>
<main id="main">{% block body %}{% endblock %}</main>

<footer><div class="wrap fgrid">
 <div><a class="brand" href="/" style="padding:0"><img src="/logo.png" alt="" width="36" height="36">{{ st.site_name }}</a>
  <p style="margin-top:12px;max-width:36ch">{{ st.tagline }}. Python, Node.js, Java and Docker all run here.</p></div>
 <div><b style="color:#fff">Product</b><a href="/plans">Plans</a><a href="/#features">Features</a><a href="/#infra">Infrastructure</a><a href="/#faq">FAQ</a></div>
 <div><b style="color:#fff">Account</b><a href="/login">Log in</a><a href="/register">Register</a>{% if st.support_invite %}<a href="{{ st.support_invite }}" target="_blank" rel="noopener">Join our Discord</a>{% endif %}{% if st.contact_email %}<a href="mailto:{{ st.contact_email }}">{{ st.contact_email }}</a>{% endif %}</div>
</div><div class="wrap" style="margin-top:28px">&copy; {{ year }} {{ st.site_name }}. All rights reserved.</div></footer>

<button id="btt" aria-label="Back to top"><svg viewBox="0 0 24 24"><path d="M12 19V5M5 12l7-7 7 7"/></svg></button>
{% if not user and page in ('home','plans') %}<div id="mcta" class="mcta glass"><a class="btn" href="/register">Start free</a><a class="btn ghost" href="/plans">Plans</a></div>{% endif %}

<script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js" defer></script>
<script>{{ js|safe }}</script>
</body></html>"""

T["plancards"] = r"""{% set cols=['#ff4d8d','#ff9f1c','#a3e635','#a855f7','#2dd4bf','#4f8cff'] %}
<div class="plans">
{% for p in plans %}
<article class="plan glass spot rv {{ 'pop' if p['popular'] }}" style="--d:{{ loop.index0*0.08 }}s;--ac:{{ cols[loop.index0 % 6] }}">
 {% if p['popular'] %}<span class="tag">Most picked</span>{% endif %}
 <h3>{{ p['name'] }}</h3>
 <div class="price">{% if p['price']==0 %}Free{% else %}&#8377;{{ p['price'] }}<small>/{{ p['period'] }}</small>{% endif %}</div>
 <div class="spec"><div><b>{{ p['ram'] }}</b><span>RAM</span></div><div><b>{{ p['cpu'] }}</b><span>CPU</span></div><div><b>{{ p['disk'] }}</b><span>Disk</span></div></div>
 <ul>{% for f in p['features'].splitlines() if f.strip() %}<li>{{ f }}</li>{% endfor %}</ul>
 {% if user %}<form method="post" action="/checkout/{{ p['id'] }}"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="btn full {{ '' if p['popular'] else 'ghost' }}">{{ 'Start free' if p['price']==0 else 'Buy ' ~ p['name'] }}</button></form>
 {% else %}<a class="btn full {{ '' if p['popular'] else 'ghost' }}" href="/register">{{ 'Start free' if p['price']==0 else 'Create account to buy' }}</a>{% endif %}
</article>{% endfor %}</div>"""

T["faq"] = r"""{% for a,b in faqs %}<details class="glass rv" style="--d:{{ loop.index0*0.05 }}s"><summary>{{ a }}</summary><p>{{ b }}</p></details>{% endfor %}"""

T["home"] = r"""{% extends 'base' %}
{% block body %}
{% if st.announcement %}<div class="ann" style="position:relative;z-index:1">{{ st.announcement }}</div>{% endif %}
<header class="hero"><div class="wrap hero-grid">
 <div>
  <h1 class="big split">Hosting that never sleeps.</h1>
  <p class="lead fadeup" style="--fd:.9s">Run your Discord bot, Minecraft server or a full VPS on {{ st.site_name }}. Start free, upgrade with UPI.</p>
  <span class="typed fadeup" style="--fd:1.05s" data-p='["Free VPS hosting","Free Discord bot hosting","Always on, never asleep","Google Pay, PhonePe and Paytm accepted"]'></span>
  <div class="cta fadeup" style="margin-top:26px;--fd:1.2s">
   <a class="btn" href="/register">Start free</a>
   <a class="btn warm" href="/plans">See plans</a>
   {% if st.discord_client_id %}<a class="btn discord" href="/discord/login">Continue with Discord</a>{% endif %}
  </div>
 </div>
 <div class="stack fadeup" style="--fd:.8s">
  <span class="chip c1">Python</span><span class="chip c2">Node.js</span><span class="chip c3">Docker</span>
  <div class="term glass rv r" style="--d:.2s"><div class="tb"><i></i><i></i><i></i><span>siftnodes ~ deploy</span></div>
   <pre id="termOut" data-l='["<b>$</b> siftnodes deploy bot.py","Building container...","<em>ok</em> image ready","<b>$</b> siftnodes start","<em>ok</em> bot is online","<b>$</b> siftnodes status","state: running  ram 212/512 MB"]'></pre>
  </div>
 </div>
</div></header>

<section style="padding-top:0"><div class="wrap">
 <div class="stats">
  <div class="stat glass rv"><b data-count="{{ stats.users }}" data-suf="+">0</b><span>Registered users</span></div>
  <div class="stat glass rv" style="--d:.08s"><b data-count="{{ stats.plans }}">0</b><span>Plans, from free to elite</span></div>
  <div class="stat glass rv" style="--d:.16s"><b data-count="128" data-suf=" GB">0</b><span>RAM on our node</span></div>
  <div class="stat glass rv" style="--d:.24s"><b data-count="24" data-suf="/7">0</b><span>Always-on hosting</span></div>
 </div>
 <div class="marq" style="margin-top:46px"><div>{% for i in range(2) %}<span>Python</span><span>Node.js</span><span>discord.py</span><span>discord.js</span><span>Lavalink</span><span>Minecraft</span><span>Docker</span><span>Java</span><span>Flask</span><span>Express</span>{% endfor %}</div></div>
 <div class="marq rev" style="margin-top:14px"><div>{% for i in range(2) %}<span>Free VPS</span><span>Bot hosting</span><span>UPI payments</span><span>Google Pay</span><span>PhonePe</span><span>Paytm</span><span>Instant setup</span><span>Root access</span><span>Community support</span><span>Free plan</span>{% endfor %}</div></div>
</div></section>

<section id="features"><div class="wrap">
 <div class="sec-h rv"><h2>Everything you need in one place</h2><p>From running a first bot to hosting a full server, without the hassle.</p></div>
 {% set cols=['#ff4d8d','#ff9f1c','#fde047','#a3e635','#2dd4bf','#4f8cff','#a855f7','#fb7185'] %}
 <div class="grid">
  {% set fs=[('bot','Discord bot hosting','discord.py, discord.js and Lavalink. Upload your code and keep your bot online around the clock.'),
   ('server','Full VPS','Root access and Docker-based servers. Install whatever you want.'),
   ('cpu','Modern hardware','Our nodes run on AMD Ryzen 9 with 128 GB of RAM. See the real output below.'),
   ('chat','Discord login','One click to log in. Once verified, you are added to our community server.'),
   ('pay','UPI payments','Google Pay, PhonePe, Paytm and BHIM. Scan the QR code or tap your app.'),
   ('box','Free plan','Your first bot is free. Upgrade only when you need more power.'),
   ('clock','Always on','Your project keeps running after you close the tab.'),
   ('shield','Real support','Staff help you directly inside our Discord server.')] %}
  {% for ic,t,d in fs %}<div class="card glass spot rv" style="--d:{{ (loop.index0%4)*0.08 }}s">{{ icon(ic, cols[loop.index0])|safe }}<h3>{{ t }}</h3><p>{{ d }}</p></div>{% endfor %}
 </div>
</div></section>

<section id="infra"><div class="wrap">
 <div class="sec-h rv"><h2>Our infrastructure</h2><p>Your projects run on modern hardware. This is real neofetch output from one of our nodes.</p></div>
 <div class="infra">
  <figure class="shot glass spot rv l">
   <div class="tb"><i></i><i></i><i></i><span>root@siftnodes ~ # neofetch</span></div>
   <div class="shotimg"><img src="/neofetch.jpg" alt="Neofetch output of a SiftNodes node: Ubuntu 24.04.5 LTS, AMD Ryzen 9 9970, 128 GB RAM" width="{{ NEO_W }}" height="{{ NEO_H }}" loading="lazy" decoding="async"><span class="scan"></span></div>
  </figure>
  <div class="specs">
   <div class="card mini glass spot rv r">{{ icon('cpu','#ff4d8d')|safe }}<h3>AMD Ryzen 9 9970</h3><p>Processor</p></div>
   <div class="card mini glass spot rv r" style="--d:.08s">{{ icon('ram','#a3e635')|safe }}<h3>128 GB RAM</h3><p>131,072 MiB total memory</p></div>
   <div class="card mini glass spot rv r" style="--d:.16s">{{ icon('os','#ff9f1c')|safe }}<h3>Ubuntu 24.04.5 LTS</h3><p>Operating system</p></div>
   <div class="card mini glass spot rv r" style="--d:.24s">{{ icon('kernel','#2dd4bf')|safe }}<h3>Linux 6.8.0-147</h3><p>Kernel</p></div>
  </div>
 </div>
</div></section>

<section><div class="wrap">
 <div class="sec-h rv"><h2>Getting started is easy</h2></div>
 <div class="steps" style="max-width:720px">
  <div class="step glass spot rv l"><div><h3>Log in with Discord</h3><p class="mute">Once verified, you are added to our server.</p></div></div>
  <div class="step glass spot rv l" style="--d:.1s"><div><h3>Pick a plan</h3><p class="mute">Start with Free Spark or go straight to VPS Pro.</p></div></div>
  <div class="step glass spot rv l" style="--d:.2s"><div><h3>Pay with UPI</h3><p class="mute">Scan the QR code and enter your UTR. Your plan activates after verification.</p></div></div>
  <div class="step glass spot rv l" style="--d:.3s"><div><h3>Deploy your bot</h3><p class="mute">Run your code and follow its status from the dashboard.</p></div></div>
 </div>
</div></section>

<section id="plans"><div class="wrap">
 <div class="sec-h rv"><h2>Simple pricing in rupees</h2><p>No hidden charges. Upgrade whenever you like.</p></div>
 {% include 'plancards' %}
</div></section>

<section id="faq"><div class="wrap" style="max-width:820px">
 <div class="sec-h rv"><h2>Frequently asked questions</h2></div>
 {% include 'faq' %}
</div></section>

<section><div class="wrap"><div class="glass rv" style="padding:clamp(30px,6vw,64px);text-align:center">
 <h2 style="font-size:clamp(1.8rem,4.4vw,3rem)">Get your bot online today</h2>
 <p class="mute" style="margin:14px auto 26px;max-width:46ch">Create a free account, connect Discord and you are ready in a minute.</p>
 <div class="cta" style="justify-content:center"><a class="btn" href="/register">Create free account</a>{% if st.support_invite %}<a class="btn ghost" href="{{ st.support_invite }}" target="_blank" rel="noopener">Join our Discord</a>{% endif %}</div>
</div></div></section>
{% endblock %}"""

T["plans"] = r"""{% extends 'base' %}
{% block title %}{{ st.site_name }} Plans - Free VPS and Discord Bot Hosting from Rs 0{% endblock %}
{% block desc %}Compare {{ st.site_name }} hosting plans: free VPS and free Discord bot hosting, paid VPS from Rs 49/month. Pay with Google Pay, PhonePe or Paytm.{% endblock %}
{% block body %}
<div class="wrap pg">
 <div class="sec-h rv in"><h1>Plans</h1><p>Start free. Upgrade with UPI, no card needed.</p></div>
 {% include 'plancards' %}
 <div style="max-width:820px;margin:80px auto 0"><div class="sec-h rv"><h2>About payments</h2></div>{% include 'faq' %}</div>
</div>{% endblock %}"""

T["auth"] = r"""{% extends 'base' %}
{% block title %}{{ 'Create account' if mode=='register' else 'Log in' }} with Discord - {{ st.site_name }}{% endblock %}
{% block robots %}noindex,follow{% endblock %}
{% block body %}
<div class="center"><div class="wrap" style="display:grid;place-items:center">
<div class="auth glass spot rv in" style="text-align:center">
 <img src="/logo.png" alt="" width="72" height="72" style="border-radius:20px;margin-bottom:16px">
 <h1>{{ 'Join ' ~ st.site_name if mode=='register' else 'Welcome back' }}</h1>
 <p class="mute" style="margin-top:6px">{{ 'Create your account with one click. No password needed.' if mode=='register' else 'Log in with your Discord account. No password needed.' }}</p>
 {% if ready %}
  <a class="btn discord full" style="margin-top:26px;min-height:52px;font-size:1.05rem" href="/discord/login{{ '?next=' ~ request.args.get('next')|urlencode if request.args.get('next') }}">
   <svg width="22" height="22" viewBox="0 0 24 24" fill="#fff" aria-hidden="true"><path d="M20.3 4.4A19.8 19.8 0 0 0 15.4 3l-.2.5a18 18 0 0 0-6.4 0L8.6 3A19.8 19.8 0 0 0 3.7 4.4C.6 9 -.2 13.5.2 17.9a20 20 0 0 0 6 3l1.3-2.1c-.7-.3-1.4-.6-2-1l.5-.4a14.2 14.2 0 0 0 12.1 0l.5.4c-.6.4-1.300.7-2 1l1.300 2.100a20 20 0 0 0 6-3c.5-5.100-.8-9.600-3.600-13.500zM8.500 15.200c-1.200 0-2.100-1.100-2.100-2.400s.9-2.400 2.100-2.400 2.100 1.100 2.100 2.400-.9 2.400-2.100 2.400zm7 0c-1.200 0-2.100-1.100-2.100-2.400s.9-2.400 2.100-2.400 2.100 1.100 2.100 2.400-.9 2.400-2.100 2.400z"/></svg>
   Continue with Discord</a>
  <p class="mute" style="font-size:.85rem;margin-top:16px">We only use your Discord ID, name, avatar and email to create your account and add you to our community server.</p>
 {% else %}
  <div class="glass card" data-notilt style="margin-top:24px;padding:18px"><p class="mute">Discord login is being set up. Please check back soon.</p></div>
 {% endif %}
 <p class="alt">{% if mode=='register' %}Already a member? <a href="/login">Log in</a>{% else %}New here? <a href="/register">Create an account</a>{% endif %}</p>
</div></div></div>{% endblock %}"""

T["adminlogin"] = r"""{% extends 'base' %}
{% block title %}Admin login - {{ st.site_name }}{% endblock %}
{% block robots %}noindex,nofollow{% endblock %}
{% block body %}
<div class="center"><div class="wrap" style="display:grid;place-items:center"><div class="auth glass spot">
 <h1>Admin login</h1><p class="mute">Staff only. Regular members log in with Discord.</p>
 <form method="post"><input type="hidden" name="_csrf" value="{{ csrf }}">
  <label for="u">Admin username or email</label><input id="u" name="username" required autocomplete="username">
  <label for="p">Password</label><input id="p" name="password" type="password" required autocomplete="current-password">
  <button class="btn full" style="margin-top:22px">Log in</button>
 </form></div></div></div>{% endblock %}"""

T["setup"] = r"""{% extends 'base' %}
{% block title %}Setup - {{ st.site_name }}{% endblock %}
{% block robots %}noindex,nofollow{% endblock %}
{% block body %}
<div class="center"><div class="wrap" style="display:grid;place-items:center"><div class="auth glass spot">
 <h1>Admin setup</h1><p class="mute">This only happens once. Create the admin account that manages plans, orders and settings. You will sign in later at /admin/login.</p>
 <form method="post"><input type="hidden" name="_csrf" value="{{ csrf }}">
  <label for="u">Admin username</label><input id="u" name="username" required minlength="3" maxlength="20" pattern="[A-Za-z0-9_]+" autocomplete="username">
  <label for="e">Email</label><input id="e" name="email" type="email" required autocomplete="email">
  <label for="p">Password (8+ characters)</label><input id="p" name="password" type="password" required minlength="8" autocomplete="new-password">
  <button class="btn full" style="margin-top:22px">Create admin</button>
 </form></div></div></div>{% endblock %}"""

T["dash"] = r"""{% extends 'base' %}
{% block title %}Dashboard - {{ st.site_name }}{% endblock %}
{% block robots %}noindex,nofollow{% endblock %}
{% block body %}
<div class="wrap pg">
 <h1>Hi, {{ user['discord_name'] or user['username'] }}</h1><p class="mute">Your account and plans live here.</p>
 <div class="two" style="margin-top:28px">
  <div class="glass card spot rv in"><h3 style="margin-top:0">Discord</h3>
   {% if user['discord_id'] %}
    <p>Connected as <b>{{ user['discord_name'] }}</b>.</p>
    <p class="mute" style="margin:6px 0 16px">{{ 'You are in our server.' if user['in_guild'] else 'You are not in our server yet. Reconnect to try again.' }}</p>
    <div class="row">{% if not user['in_guild'] and discord_ready %}<a class="btn sm discord" href="/discord/login">Join our server</a>{% endif %}
    {% if st.support_invite %}<a class="btn sm ghost" href="{{ st.support_invite }}" target="_blank" rel="noopener">Open Discord</a>{% endif %}</div>
   {% else %}
    <p class="mute" style="margin-bottom:16px">Connect Discord to join our community server and get support.</p>
    {% if discord_ready %}<a class="btn discord" href="/discord/login">Connect Discord</a>{% else %}<span class="pill">Discord login is not set up yet</span>{% endif %}
   {% endif %}
  </div>
  <div class="glass card spot rv in" style="--d:.1s"><h3 style="margin-top:0">Account</h3>
   <p>{{ user['username'] }}</p><p class="mute">{{ user['email'] or 'No email (Discord login)' }}</p>
   <p class="mute" style="margin-top:6px">Joined {{ user['created']|dt }}</p>
   <div style="margin-top:16px"><a class="btn sm warm" href="/plans">Buy a plan</a></div></div>
 </div>
 <div class="glass rv" style="margin-top:20px"><div class="tw"><table>
  <tr><th>#</th><th>Plan</th><th>Amount</th><th>Status</th><th>Created</th><th></th></tr>
  {% for o in orders %}<tr><td>{{ o['id'] }}</td><td>{{ o['plan_name'] }}</td><td>{{ 'Free' if o['amount']==0 else '&#8377;'|safe ~ o['amount'] }}</td>
   <td><span class="pill {{ o['status'] }}">{{ o['status']|label }}</span></td><td>{{ o['created']|dt }}</td>
   <td>{% if o['status'] in ('created','rejected') %}<a class="btn sm" href="/order/{{ o['id'] }}">Pay now</a>{% elif o['status']=='pending' %}<a class="btn sm ghost" href="/order/{{ o['id'] }}">View</a>{% endif %}</td></tr>
  {% else %}<tr><td colspan="6" class="mute" style="padding:34px;text-align:center">No plans yet. <a href="/plans" style="color:var(--mint)">Browse plans</a></td></tr>{% endfor %}
 </table></div></div>
</div>{% endblock %}"""

T["order"] = r"""{% extends 'base' %}
{% block title %}Order #{{ o['id'] }} - {{ st.site_name }}{% endblock %}
{% block robots %}noindex,nofollow{% endblock %}
{% block body %}
<div class="wrap pg" style="max-width:860px">
 <h1>Order #{{ o['id'] }}</h1>
 <p class="mute">{{ o['plan_name'] }} &middot; &#8377;{{ o['amount'] }} &middot; <span class="pill {{ o['status'] }}">{{ o['status']|label }}</span></p>
 {% set cur={'created':1,'pending':2,'rejected':2,'active':4,'cancelled':4}[o['status']] %}
 <div class="trk glass">{% for sp in ['Order placed','Payment submitted','Admin review','Plan active'] %}<div class="ts {{ 'done' if loop.index0<cur }} {{ 'now' if loop.index0==cur }} {{ 'bad' if o['status']=='rejected' and loop.index0==2 }}"><i></i><span>{{ 'Declined' if o['status']=='rejected' and loop.index0==2 else sp }}</span></div>{% endfor %}</div>
 {% if o['status'] in ('created','rejected') %}
  {% if not st.upi_id %}
   <div class="glass card" data-notilt style="margin-top:26px"><h3 style="margin-top:0">Payments are not available yet</h3><p>The admin has not set a UPI ID. Please try again later.</p></div>
  {% else %}
  {% if o['status']=='rejected' %}<div class="glass card" data-notilt style="margin-top:20px;border-color:rgba(251,113,133,.5)"><p>Your last payment was declined{% if o['note'] %}: <b>{{ o['note'] }}</b>{% else %}.{% endif %} You can pay again and submit the correct UTR.</p></div>{% endif %}
  <div class="glass pay spot rv in" style="margin-top:26px">
   <div class="qr"><div id="qr" data-u="{{ upi }}"></div></div>
   <div>
    <h3 style="font-size:1.4rem">Pay &#8377;{{ o['amount'] }}</h3>
    <p class="mute" style="margin-top:6px">Scan the QR code with any UPI app, or tap an app button on your phone.</p>
    <div class="apps">
     <a class="btn sm ghost" href="tez://upi/pay?{{ qs }}">Google Pay</a>
     <a class="btn sm ghost" href="phonepe://pay?{{ qs }}">PhonePe</a>
     <a class="btn sm ghost" href="paytmmp://pay?{{ qs }}">Paytm</a>
     <a class="btn sm ghost" href="{{ upi }}">Other UPI app</a>
    </div>
    <p class="mute" style="font-size:.9rem">UPI ID: <code class="cp">{{ st.upi_id }}</code></p>
   </div>
  </div>
  <form method="post" class="glass card" data-notilt style="margin-top:16px">
   <input type="hidden" name="_csrf" value="{{ csrf }}">
   <h3 style="margin-top:0">Enter your UTR after paying</h3>
   <p class="mute">Open the transaction in your payment app and copy the 12-digit UPI reference (UTR) number.</p>
   <label for="utr">UTR number</label><input id="utr" name="utr" inputmode="numeric" pattern="[0-9 ]{12,14}" maxlength="14" placeholder="123456789012" autocomplete="off" required>
   <button class="btn" style="margin-top:18px">Submit payment</button>
  </form>
  {% endif %}
 {% elif o['status']=='pending' %}
  <div class="glass card spot" style="margin-top:26px"><h3 style="margin-top:0">Verification in progress</h3><p class="mute">Your payment (UTR <code class="cp">{{ o['utr'] }}</code>) is waiting for an admin to accept it. Your plan activates as soon as it is accepted. You can safely close this page.</p><a class="btn sm" style="margin-top:16px" href="/dashboard">Back to dashboard</a></div>
 {% elif o['status']=='active' %}
  <div class="glass card spot" style="margin-top:26px"><h3 style="margin-top:0">Order accepted, your plan is active</h3>{% if o['expires'] %}<p class="mute">Valid until {{ o['expires']|dt }}</p>{% endif %}<a class="btn sm" style="margin-top:16px" href="/dashboard">Dashboard</a></div>
 {% endif %}
</div>{% endblock %}"""

T["err"] = r"""{% extends 'base' %}
{% block robots %}noindex{% endblock %}
{% block body %}<div class="center"><div class="auth glass spot" style="text-align:center"><h1 class="big" style="font-size:4rem">{{ code }}</h1><p class="mute" style="margin:10px 0 22px">{{ msg }}</p><a class="btn" href="/">Back home</a></div></div>{% endblock %}"""

T["admin"] = r"""{% extends 'base' %}
{% block title %}Admin - {{ st.site_name }}{% endblock %}
{% block robots %}noindex,nofollow{% endblock %}
{% block body %}
<div class="wrap pg">
 <h1>Admin</h1>
 <div class="tabs glass">{% for t in ['overview','plans','orders','users','settings'] %}<a class="{{ 'on' if tab==t }}" href="/admin?tab={{ t }}">{{ t|capitalize }}{% if t=='orders' and pending_n %}<b class="badge">{{ pending_n }}</b>{% endif %}</a>{% endfor %}</div>

 {% if tab=='overview' %}
  <div class="stats">
   <div class="stat glass spot"><b>{{ stats.users }}</b><span>Users</span></div>
   <div class="stat glass spot"><b>{{ stats.in_guild }}</b><span>In Discord server</span></div>
   <a class="stat glass spot" href="/admin?tab=orders"><b>{{ stats.pending }}</b><span>Pending payments, tap to review</span></a>
   <div class="stat glass spot"><b>{{ stats.active }}</b><span>Active plans</span></div>
   <div class="stat glass spot"><b>&#8377;{{ stats.revenue }}</b><span>Revenue</span></div>
  </div>
  <div class="glass" style="margin-top:20px"><div class="tw"><table><tr><th>#</th><th>User</th><th>Plan</th><th>Amount</th><th>Status</th><th>Date</th></tr>
  {% for o in recent %}<tr><td>{{ o['id'] }}</td><td>{{ o['username'] }}</td><td>{{ o['plan_name'] }}</td><td>&#8377;{{ o['amount'] }}</td><td><span class="pill {{ o['status'] }}">{{ o['status']|label }}</span></td><td>{{ o['created']|dt }}</td></tr>
  {% else %}<tr><td colspan="6" class="mute" style="text-align:center;padding:30px">No orders yet</td></tr>{% endfor %}</table></div></div>

 {% elif tab=='plans' %}
  {% for p in plans %}
  <form method="post" action="/admin/plan" class="glass pbox"><input type="hidden" name="_csrf" value="{{ csrf }}"><input type="hidden" name="id" value="{{ p['id'] }}">
   {% include 'planform' %}
   <div class="row" style="margin-top:16px"><button class="btn sm" name="action" value="save">Save</button>
   <button class="btn sm bad" name="action" value="delete" formnovalidate onclick="return confirm('Delete this plan?')">Delete</button></div>
  </form>{% endfor %}
  <form method="post" action="/admin/plan" class="glass pbox"><input type="hidden" name="_csrf" value="{{ csrf }}"><h3 style="margin-bottom:4px">New plan</h3>
   {% set p={'name':'','price':0,'period':'month','ram':'','cpu':'','disk':'','features':'','popular':0,'active':1,'sort':99} %}
   {% include 'planform' %}<button class="btn sm" name="action" value="save" style="margin-top:16px">Add plan</button></form>

 {% elif tab=='orders' %}
  <div class="glass"><div class="tw"><table><tr><th>#</th><th>User</th><th>Plan</th><th>Amount</th><th>UTR</th><th>Status</th><th>Date</th><th></th></tr>
  {% for o in orders %}<tr><td>{{ o['id'] }}</td><td>{{ o['username'] }}{% if o['discord_name'] %}<br><span class="mute">{{ o['discord_name'] }}</span>{% endif %}</td><td>{{ o['plan_name'] }}</td><td>&#8377;{{ o['amount'] }}</td>
   <td><code class="cp">{{ o['utr'] or '-' }}</code></td><td><span class="pill {{ o['status'] }}">{{ o['status']|label }}</span></td><td>{{ o['created']|dt }}</td>
   <td><div class="row">
    {% if o['status']=='pending' %}
     <form method="post" action="/admin/order/{{ o['id'] }}/accept"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="btn sm ok">Accept</button></form>
     <form method="post" action="/admin/order/{{ o['id'] }}/decline" class="row" style="gap:6px"><input type="hidden" name="_csrf" value="{{ csrf }}"><input name="note" maxlength="120" placeholder="Reason (optional)" aria-label="Decline reason" style="width:150px;padding:8px 12px;font-size:.85rem"><button class="btn sm bad">Decline</button></form>
    {% elif o['status']=='active' and o['amount']>0 %}
     <form method="post" action="/admin/order/{{ o['id'] }}/cancel" data-confirm="Cancel this plan?"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="btn sm ghost">Cancel</button></form>
    {% endif %}</div></td></tr>
  {% else %}<tr><td colspan="8" class="mute" style="text-align:center;padding:30px">No payments submitted yet</td></tr>{% endfor %}</table></div></div>
  <p class="mute" style="margin-top:12px;font-size:.9rem">Before accepting, match the UTR and amount in your own UPI app. Declined users can resubmit with the right UTR.</p>

 {% elif tab=='users' %}
  <div class="glass"><div class="tw"><table><tr><th>#</th><th>User</th><th>Email</th><th>Discord</th><th>In server</th><th>Role</th><th></th></tr>
  {% for u in users %}<tr><td>{{ u['id'] }}</td><td>{{ u['username'] }}</td><td>{{ u['email'] or '-' }}</td><td>{{ u['discord_name'] or '-' }}</td>
   <td>{{ 'Yes' if u['in_guild'] else '-' }}</td><td>{{ 'Admin' if u['is_admin'] else ('Banned' if u['banned'] else 'User') }}</td>
   <td><div class="row">
    <form method="post" action="/admin/user/{{ u['id'] }}/ban"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="btn sm ghost">{{ 'Unban' if u['banned'] else 'Ban' }}</button></form>
    <form method="post" action="/admin/user/{{ u['id'] }}/admin" data-confirm="Change admin access for this user?"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="btn sm ghost">{{ 'Remove admin' if u['is_admin'] else 'Make admin' }}</button></form>
   </div></td></tr>{% endfor %}</table></div></div>

 {% elif tab=='settings' %}
  <form method="post" action="/admin/settings" class="glass card" data-notilt><input type="hidden" name="_csrf" value="{{ csrf }}">
   <p class="mute">In the Discord Developer Portal, add this OAuth2 redirect URL: <code class="cp">{{ redirect_uri }}</code><br>Add your bot to your server with the "Create Instant Invite" permission and paste its token here. Members can only be pulled into the server when both are set.</p>
   <div class="two">
   {% for k in keys %}<div><label for="s_{{ k }}">{{ k.replace('_',' ')|capitalize }}</label>
    {% if k=='announcement' %}<textarea id="s_{{ k }}" name="{{ k }}" style="min-height:70px">{{ st[k] }}</textarea>
    {% else %}<input id="s_{{ k }}" name="{{ k }}" type="{{ 'password' if k in secret_keys else 'text' }}" value="{{ '' if k in secret_keys else st[k] }}" placeholder="{{ 'Already set. Enter a new value to change it' if (k in secret_keys and st[k]) else '' }}" autocomplete="off">{% endif %}</div>{% endfor %}
   </div><button class="btn" style="margin-top:22px">Save settings</button>
  </form>
 {% endif %}
</div>{% endblock %}"""

T["planform"] = r"""<div class="g">
 <div><label>Name</label><input name="name" value="{{ p['name'] }}" required></div>
 <div><label>Price (&#8377;)</label><input name="price" type="number" min="0" value="{{ p['price'] }}"></div>
 <div><label>Period</label><input name="period" value="{{ p['period'] }}"></div>
 <div><label>RAM</label><input name="ram" value="{{ p['ram'] }}"></div>
 <div><label>CPU</label><input name="cpu" value="{{ p['cpu'] }}"></div>
 <div><label>Disk</label><input name="disk" value="{{ p['disk'] }}"></div>
 <div><label>Sort</label><input name="sort" type="number" value="{{ p['sort'] }}"></div>
</div>
<label>Features (one per line)</label><textarea name="features">{{ p['features'] }}</textarea>
<div class="row" style="margin-top:12px;gap:22px"><label class="chk"><input type="checkbox" name="popular" {{ 'checked' if p['popular'] }}> Most picked</label>
<label class="chk"><input type="checkbox" name="active" {{ 'checked' if p['active'] }}> Visible</label></div>"""

app.jinja_loader = DictLoader(T)
LOGO_B64 = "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"
NEO_B64 = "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"
app.jinja_env.globals.update(css=CSS, js=JS, NEO_W=1100, NEO_H=449)

init_db()

if __name__ == "__main__":
    # The site runs on ports 8083 and 8084 at the same time (change with PORTS="9000,9001")
    import threading
    from werkzeug.serving import make_server
    ports = [int(x) for x in os.environ.get("PORTS", "8083,8084").split(",") if x.strip()]
    servers = [make_server("0.0.0.0", pt, app, threaded=True) for pt in ports]
    for pt in ports:
        print(f"SiftNodes running on http://0.0.0.0:{pt}")
    for sv in servers[1:]:
        threading.Thread(target=sv.serve_forever, daemon=True).start()
    try:
        servers[0].serve_forever()
    except KeyboardInterrupt:
        pass
