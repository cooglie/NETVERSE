import re, sqlite3
from functools import wraps
from flask import g, current_app, request, session, redirect, url_for, render_template, flash
from werkzeug.security import generate_password_hash, check_password_hash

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
        """)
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
                    db.commit()
                    session["user_id"]=uid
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

    @app.route("/create-site", methods=["GET","POST"])
    @login_required
    def create_site():
        if request.method=="POST":
            name=request.form.get("name","").strip()
            slug=request.form.get("slug","").strip().lower()
            desc=request.form.get("description","").strip()[:240]
            content=request.form.get("content","").strip()[:12000]
            if not name or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,28}[a-z0-9])?",slug):
                flash("Bitte einen Namen und eine gültige Adresse (a-z, 0-9, Bindestrich) angeben.", "error")
            else:
                u=current_user(); db=connect()
                try:
                    if u["balance"]<100:
                        flash("Du benötigst 100 NC für eine Website.", "error")
                    else:
                        db.execute("INSERT INTO sites(owner_id,name,slug,description,content) VALUES(?,?,?,?,?)",(u["id"],name,slug,desc,content))
                        db.execute("UPDATE users SET balance=balance-100 WHERE id=?",(u["id"],))
                        db.execute("INSERT INTO transactions(user_id,amount,reason) VALUES(?,?,?)",(u["id"],-100,"Website: "+slug))
                        db.commit(); flash("Website veröffentlicht! Kosten: 100 NC.", "success")
                        return redirect(url_for("dashboard"))
                except sqlite3.IntegrityError: flash("Diese Adresse ist bereits vergeben.", "error")
                finally: db.close()
        return render_template("create_site.html")

    @app.route("/domain", methods=["POST"])
    @login_required
    def buy_domain():
        name=request.form.get("domain","").strip().lower()
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,28}[a-z0-9])?",name):
            flash("Ungültiger Domainname.", "error"); return redirect(url_for("dashboard"))
        u=current_user(); db=connect()
        try:
            if u["balance"]<50: flash("Du benötigst 50 NC für eine Domain.", "error")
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
