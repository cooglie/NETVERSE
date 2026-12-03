import re, sqlite3
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import urlparse
import bleach
from flask import current_app, request, session, redirect, url_for, render_template, flash
from markupsafe import Markup
from werkzeug.security import generate_password_hash, check_password_hash

ALLOWED_TAGS = set(bleach.sanitizer.ALLOWED_TAGS) | {
    "p", "h1", "h2", "h3", "br", "hr", "div", "span", "img",
    "ul", "ol", "li", "blockquote", "pre", "code", "strong", "em",
    "u", "s", "a"
}
ALLOWED_ATTRIBUTES = {
    **bleach.sanitizer.ALLOWED_ATTRIBUTES,
    "a": ["href", "title", "target", "rel"],
    "img": ["src", "alt", "title", "width"],
    "p": [], "h1": [], "h2": [], "h3": [], "div": [], "span": []
}
ALLOWED_PROTOCOLS = {"http", "https", "mailto"}

def clean_html(value):
    return bleach.clean(value or "", tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES,
                        protocols=ALLOWED_PROTOCOLS, strip=True)

def connect():
    db = sqlite3.connect(current_app.config["DATABASE"])
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init_db(app):
    with app.app_context():
        db = connect()
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
          password_hash TEXT NOT NULL, balance INTEGER NOT NULL DEFAULT 1000,
          role TEXT NOT NULL DEFAULT 'member', created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sites(
          id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id),
          name TEXT NOT NULL, slug TEXT UNIQUE NOT NULL, description TEXT DEFAULT '',
          content TEXT DEFAULT '', visibility TEXT NOT NULL DEFAULT 'public',
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS domains(
          id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id),
          name TEXT UNIQUE NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS transactions(
          id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
          amount INTEGER NOT NULL, reason TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS work_claims(
          id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
          task_key TEXT NOT NULL, reward INTEGER NOT NULL,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(user_id, task_key)
        );
        """)
        columns = {r["name"] for r in db.execute("PRAGMA table_info(sites)")}
        if "hero_image" not in columns:
            db.execute("ALTER TABLE sites ADD COLUMN hero_image TEXT DEFAULT ''")
        try:
            db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS sites_fts USING fts5(name, description, content, slug UNINDEXED)")
            db.execute("INSERT INTO sites_fts(name,description,content,slug) SELECT s.name,s.description,s.content,s.slug FROM sites s WHERE NOT EXISTS (SELECT 1 FROM sites_fts f WHERE f.slug=s.slug)")
        except sqlite3.OperationalError:
            pass
        db.commit()
        db.close()

def current_user():
    if "user_id" not in session:
        return None
    db=connect()
    user=db.execute("SELECT id,username,balance,role FROM users WHERE id=?", (session["user_id"],)).fetchone()
    db.close()
    return user

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Bitte melde dich zuerst an.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def index_site(db, site):
    try:
        db.execute("DELETE FROM sites_fts WHERE slug=?", (site["slug"],))
        db.execute("INSERT INTO sites_fts(name,description,content,slug) VALUES(?,?,?,?)",
                   (site["name"], site["description"], site["content"], site["slug"]))
    except sqlite3.OperationalError:
        pass

def save_site(db, owner_id, name, slug, desc, content, hero_image, site_id=None):
    if site_id:
        db.execute("UPDATE sites SET name=?,slug=?,description=?,content=?,hero_image=? WHERE id=? AND owner_id=?",
                   (name,slug,desc,content,hero_image,site_id,owner_id))
    else:
        db.execute("INSERT INTO sites(owner_id,name,slug,description,content,hero_image) VALUES(?,?,?,?,?,?)",
                   (owner_id,name,slug,desc,content,hero_image))
    row=db.execute("SELECT * FROM sites WHERE slug=?", (slug,)).fetchone()
    index_site(db,row)

def register_routes(app):
    @app.context_processor
    def inject_user():
        return {"user": current_user()}

    @app.get("/")
    def index():
        db=connect()
        sites=db.execute("SELECT s.*,u.username FROM sites s JOIN users u ON u.id=s.owner_id WHERE s.visibility='public' ORDER BY s.id DESC LIMIT 12").fetchall()
        members=db.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        db.close()
        return render_template("index.html", sites=sites, members=members)

    @app.route("/search", methods=["GET"])
    def search():
        q=request.args.get("q","").strip()[:100]
        results=[]
        if q:
            db=connect()
            terms=re.findall(r"[A-Za-z0-9_-]+",q)
            try:
                match=" AND ".join('"'+t.replace('"','')+'"' for t in terms)
                if match:
                    results=db.execute("""SELECT s.*,u.username,bm25(sites_fts) rank
                      FROM sites_fts JOIN sites s ON s.slug=sites_fts.slug
                      JOIN users u ON u.id=s.owner_id
                      WHERE sites_fts MATCH ? AND s.visibility='public'
                      ORDER BY rank LIMIT 50""",(match,)).fetchall()
            except sqlite3.OperationalError:
                pass
            if not results:
                like="%"+q.replace("%","")+"%"
                results=db.execute("""SELECT s.*,u.username FROM sites s JOIN users u ON u.id=s.owner_id
                  WHERE s.visibility='public' AND (s.name LIKE ? OR s.description LIKE ? OR s.content LIKE ? OR s.slug LIKE ?)
                  ORDER BY s.id DESC LIMIT 50""",(like,like,like,like)).fetchall()
            db.close()
        return render_template("search.html",q=q,results=results)

    @app.route("/register", methods=["GET","POST"])
    def register():
        if request.method=="POST":
            username=request.form.get("username","").strip()
            password=request.form.get("password","")
            if not re.fullmatch(r"[A-Za-z0-9_-]{3,20}", username):
                flash("Benutzername: 3–20 Zeichen, nur Buchstaben, Zahlen, _ und -.", "error")
            elif len(password)<10:
                flash("Das Passwort muss mindestens 10 Zeichen lang sein.", "error")
            else:
                db=connect()
                try:
                    role="admin" if db.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]==0 else "member"
                    cur=db.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",(username,generate_password_hash(password),role))
                    uid=cur.lastrowid
                    db.execute("INSERT INTO transactions(user_id,amount,reason) VALUES(?,?,?)",(uid,1000,"Startguthaben"))
                    session["user_id"]=uid
                    db.commit()
                    flash("Willkommen in NETVERSE! Du startest mit 1.000 NC.", "success")
                    return redirect(url_for("dashboard"))
                except sqlite3.IntegrityError:
                    flash("Dieser Benutzername ist bereits vergeben.", "error")
                finally: db.close()
        return render_template("auth.html", mode="register")

    @app.route("/login", methods=["GET","POST"])
    def login():
        if request.method=="POST":
            db=connect()
            row=db.execute("SELECT * FROM users WHERE username=?",(request.form.get("username","").strip(),)).fetchone()
            db.close()
            if row and check_password_hash(row["password_hash"],request.form.get("password","")):
                session.clear(); session["user_id"]=row["id"]
                return redirect(url_for("dashboard"))
            flash("Anmeldedaten stimmen nicht.", "error")
        return render_template("auth.html", mode="login")

    @app.get("/logout")
    def logout():
        session.clear()
        return redirect(url_for("index"))

    @app.get("/dashboard")
    @login_required
    def dashboard():
        u=current_user(); db=connect()
        sites=db.execute("SELECT * FROM sites WHERE owner_id=? ORDER BY id DESC",(u["id"],)).fetchall()
        domains=db.execute("SELECT * FROM domains WHERE owner_id=? ORDER BY id DESC",(u["id"],)).fetchall()
        tx=db.execute("SELECT * FROM transactions WHERE user_id=? ORDER BY id DESC LIMIT 8",(u["id"],)).fetchall()
        db.close()
        return render_template("dashboard.html",sites=sites,domains=domains,transactions=tx)

    @app.get("/work")
    @login_required
    def work():
        db=connect()
        claims={r["task_key"] for r in db.execute("SELECT task_key FROM work_claims WHERE user_id=?",(current_user()["id"],))}
        sites_ready=bool(db.execute("SELECT 1 FROM sites WHERE owner_id=?",(current_user()["id"],)).fetchone())
        db.close()
        tasks=[
          {"key":"profile","title":"Dein NETVERSE-Profil","desc":"Richte dein Konto ein und werde Teil des Netzwerks.","reward":75},
          {"key":"first_site","title":"Baue deine erste Website","desc":"Veröffentliche eine eigene Website im NETVERSE.","reward":150},
          {"key":"domain","title":"Eigene Internetadresse","desc":"Registriere deine erste .netverse-Domain.","reward":100},
          {"key":"explorer","title":"Digitaler Entdecker","desc":"Finde über die Suche eine Website und stöbere im Netz.","reward":50},
        ]
        return render_template("work.html",tasks=tasks,claims=claims,sites_ready=sites_ready)

    @app.post("/work/claim/<task_key>")
    @login_required
    def claim_work(task_key):
        allowed={"profile":(75,"NETVERSE-Profil eingerichtet"),"first_site":(150,"Erste Website veröffentlicht"),
                 "domain":(100,"Erste Domain registriert"),"explorer":(50,"NETVERSE erkundet")}
        if task_key not in allowed:
            return "Unbekannter Auftrag",404
        reward,reason=allowed[task_key]
        db=connect(); uid=current_user()["id"]
        if task_key=="first_site" and not db.execute("SELECT 1 FROM sites WHERE owner_id=?",(uid,)).fetchone():
            flash("Veröffentliche zuerst eine Website.", "error")
        elif task_key=="domain" and not db.execute("SELECT 1 FROM domains WHERE owner_id=?",(uid,)).fetchone():
            flash("Registriere zuerst eine Domain.", "error")
        else:
            try:
                db.execute("INSERT INTO work_claims(user_id,task_key,reward) VALUES(?,?,?)",(uid,task_key,reward))
                db.execute("UPDATE users SET balance=balance+? WHERE id=?",(reward,uid))
                db.execute("INSERT INTO transactions(user_id,amount,reason) VALUES(?,?,?)",(uid,reward,"Auftrag: "+reason))
                db.commit(); flash(f"Auftrag erledigt! +{reward} NC.", "success")
            except sqlite3.IntegrityError:
                flash("Diesen Auftrag hast du bereits eingelöst.", "warning")
        db.close()
        return redirect(url_for("work"))

    def edit_site(slug=None):
        db=connect(); u=current_user()
        site=db.execute("SELECT * FROM sites WHERE slug=? AND owner_id=?",(slug,u["id"])).fetchone() if slug else None
        if slug and not site:
            db.close(); return render_template("not_found.html"),404
        if request.method=="POST":
            name=request.form.get("name","").strip()
            new_slug=request.form.get("slug","").strip().lower()
            desc=request.form.get("description","").strip()[:240]
            content=clean_html(request.form.get("content","")[:50000])
            hero=request.form.get("hero_image","").strip()[:1000]
            parsed=urlparse(hero) if hero else None
            if not name or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,28}[a-z0-9])?",new_slug):
                flash("Bitte Namen und gültige Adresse eingeben.", "error")
            elif hero and (parsed.scheme not in ("http","https") or not parsed.netloc):
                flash("Das Titelbild benötigt eine gültige https://- oder http://-Bildadresse.", "error")
            else:
                try:
                    save_site(db,u["id"],name,new_slug,desc,content,hero,site["id"] if site else None)
                    db.commit(); db.close()
                    flash("Website gespeichert und veröffentlicht!", "success")
                    return redirect(url_for("view_site",slug=new_slug))
                except sqlite3.IntegrityError:
                    flash("Diese Adresse ist bereits vergeben.", "error")
        db.close()
        return render_template("create_site.html",site=site,editing=bool(site))

    @app.route("/create-site", methods=["GET","POST"])
    @login_required
    def create_site():
        if request.method=="POST":
            u=current_user()
            if u["balance"]<100:
                flash("Du benötigst 100 NC. Verdiene Geld im NETVERSE Job-Center.", "error")
                return redirect(url_for("work"))
            # Charge only after successful validation and save.
            db=connect()
            name=request.form.get("name","").strip()
            slug=request.form.get("slug","").strip().lower()
            desc=request.form.get("description","").strip()[:240]
            content=clean_html(request.form.get("content","")[:50000])
            hero=request.form.get("hero_image","").strip()[:1000]
            parsed=urlparse(hero) if hero else None
            if not name or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,28}[a-z0-9])?",slug) or (hero and (parsed.scheme not in ("http","https") or not parsed.netloc)):
                flash("Bitte Name, gültige Adresse und eine gültige Bild-URL eingeben.", "error")
            else:
                try:
                    save_site(db,u["id"],name,slug,desc,content,hero)
                    db.execute("UPDATE users SET balance=balance-100 WHERE id=?",(u["id"],))
                    db.execute("INSERT INTO transactions(user_id,amount,reason) VALUES(?,?,?)",(u["id"],-100,"Website: "+slug))
                    db.commit(); db.close()
                    flash("Website veröffentlicht! Kosten: 100 NC.", "success")
                    return redirect(url_for("dashboard"))
                except sqlite3.IntegrityError:
                    flash("Diese Adresse ist bereits vergeben.", "error")
            db.close()
            return render_template("create_site.html",site=None,editing=False)
        return render_template("create_site.html",site=None,editing=False)

    @app.route("/site/<slug>/edit", methods=["GET","POST"])
    @login_required
    def edit_site_route(slug):
        return edit_site(slug)

    @app.route("/domain", methods=["POST"])
    @login_required
    def buy_domain():
        name=request.form.get("domain","").strip().lower()
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,28}[a-z0-9])?",name):
            flash("Ungültiger Domainname.", "error"); return redirect(url_for("dashboard"))
        u=current_user(); db=connect()
        try:
            if u["balance"]<50: flash("Du benötigst 50 NC für eine Domain. Verdiene NC im Job-Center.", "error")
            else:
                db.execute("INSERT INTO domains(owner_id,name) VALUES(?,?)",(u["id"],name))
                db.execute("UPDATE users SET balance=balance-50 WHERE id=?",(u["id"],))
                db.execute("INSERT INTO transactions(user_id,amount,reason) VALUES(?,?,?)",(u["id"],-50,"Domain: "+name+".netverse"))
                db.commit(); flash("Domain registriert: "+name+".netverse", "success")
        except sqlite3.IntegrityError: flash("Diese Domain ist bereits vergeben.", "error")
        finally: db.close()
        return redirect(url_for("dashboard"))

    @app.get("/site/<slug>")
    def view_site(slug):
        db=connect()
        site=db.execute("SELECT s.*,u.username FROM sites s JOIN users u ON u.id=s.owner_id WHERE s.slug=?",(slug,)).fetchone()
        db.close()
        if not site: return render_template("not_found.html"),404
        if site["visibility"]!="public" and (not current_user() or current_user()["id"]!=site["owner_id"]):
            return render_template("not_found.html"),404
        return render_template("site.html",site=site)
