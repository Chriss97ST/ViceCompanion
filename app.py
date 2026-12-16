import io
import os
import re
import secrets
import sqlite3
import tempfile
from functools import wraps
from pathlib import Path

from flask import (
    Flask, abort, flash, g, redirect, render_template, request, send_file,
    session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix


BASE = Path(__file__).resolve().parent
app = Flask(__name__, instance_path=os.environ.get("GTA_INSTANCE_PATH"), instance_relative_config=True)
if os.environ.get("GTA_TRUST_PROXY") == "1":
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)
app.config.update(
    DATABASE=os.environ.get("GTA_DATABASE", str(Path(app.instance_path) / "companion.sqlite3")),
    MAX_CONTENT_LENGTH=10 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("GTA_SECURE_COOKIES") == "1",
)
Path(app.instance_path).mkdir(parents=True, exist_ok=True)
secret_path = Path(app.instance_path) / "secret.key"
if not secret_path.exists():
    try:
        with secret_path.open("x", encoding="ascii") as secret_file:
            secret_file.write(secrets.token_hex(32))
        os.chmod(secret_path, 0o600)
    except FileExistsError:
        pass
app.secret_key = os.environ.get("GTA_SECRET_KEY") or secret_path.read_text(encoding="ascii")

CATEGORIES = {"waffe": "Waffen", "fahrzeug": "Fahrzeuge", "event": "NPC-Events"}
STATUSES = {"pending": "In Prüfung", "approved": "Veröffentlicht", "rejected": "Abgelehnt"}


def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    database = db()
    database.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, username TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash TEXT NOT NULL, is_admin INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL,
            location TEXT NOT NULL, description TEXT NOT NULL, spoiler INTEGER NOT NULL DEFAULT 1,
            show_author INTEGER NOT NULL DEFAULT 0, author_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            status TEXT NOT NULL DEFAULT 'pending', review_note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY, entry_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
            kind TEXT NOT NULL, mime TEXT NOT NULL, data BLOB NOT NULL
        );
        CREATE TABLE IF NOT EXISTS auth_attempts (
            client_hash TEXT NOT NULL, attempted_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS auth_attempts_time ON auth_attempts(attempted_at);
        CREATE INDEX IF NOT EXISTS auth_attempts_client ON auth_attempts(client_hash, attempted_at);
    """)
    if not database.execute("SELECT 1 FROM users WHERE is_admin = 1").fetchone():
        password = os.environ.get("GTA_ADMIN_PASSWORD")
        if not password or len(password) < 12:
            raise RuntimeError("GTA_ADMIN_PASSWORD muss beim ersten Start auf mindestens 12 Zeichen gesetzt sein.")
        database.execute(
            "INSERT INTO users (username, password_hash, is_admin) VALUES (?, ?, 1)",
            ("CSx", generate_password_hash(password)),
        )
    database.commit()


@app.before_request
def load_user_and_check_csrf():
    if request.path.startswith("/api/"):
        return
    if request.method == "POST":
        supplied = request.form.get("csrf_token", "")
        if not session.get("csrf_token") or not secrets.compare_digest(session["csrf_token"], supplied):
            abort(400, "Ungültiges Sicherheitstoken. Bitte Seite neu laden.")
    user_id = session.get("user_id")
    g.user = db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone() if user_id else None
    if user_id and g.user is None:
        session.clear()


@app.context_processor
def globals_for_templates():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return dict(csrf_token=session["csrf_token"], categories=CATEGORIES, statuses=STATUSES,
                spoiler_guard=session.get("spoiler_guard", True))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            flash("Bitte melde dich zuerst an.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not g.user["is_admin"]:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def valid_username(name):
    return bool(re.fullmatch(r"[A-Za-z0-9_.-]{3,30}", name))


def save_images(entry_id):
    for kind in ("map", "item"):
        image = request.files.get(kind)
        if not image or not image.filename:
            continue
        data = image.read()
        if len(data) > 4 * 1024 * 1024:
            raise ValueError("Ein Bild darf höchstens 4 MB groß sein.")
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            mime = "image/png"
        elif data.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            mime = "image/webp"
        else:
            raise ValueError("Bitte nur PNG-, JPEG- oder WebP-Bilder hochladen.")
        db().execute("INSERT INTO images (entry_id, kind, mime, data) VALUES (?, ?, ?, ?)",
                     (entry_id, kind, mime, data))


def can_view_entry(entry):
    return (entry["status"] == "approved" or
            (g.user and (g.user["is_admin"] or entry["author_id"] == g.user["id"])))


def is_hidden(entry):
    return (entry["spoiler"] and session.get("spoiler_guard", True)
            and entry["id"] not in session.get("revealed", []))


@app.get("/")
def home():
    database = db()
    count = database.execute("SELECT COUNT(*) FROM entries WHERE status = 'approved'").fetchone()[0]
    latest = database.execute(
        "SELECT e.*, u.username FROM entries e LEFT JOIN users u ON u.id = e.author_id "
        "WHERE e.status = 'approved' ORDER BY e.id DESC LIMIT 3"
    ).fetchall()
    return render_template("home.html", count=count, entries=latest, is_hidden=is_hidden)


@app.get("/entdecken")
def entries():
    category = request.args.get("kategorie", "")
    query = request.args.get("suche", "").strip()[:100]
    clauses, values = ["e.status = 'approved'"], []
    if category in CATEGORIES:
        clauses.append("e.category = ?")
        values.append(category)
    if query:
        if session.get("spoiler_guard", True):
            clauses.append("e.spoiler = 0")
        clauses.append("(e.title LIKE ? OR e.location LIKE ? OR e.description LIKE ?)")
        values.extend([f"%{query}%"] * 3)
    rows = db().execute(
        "SELECT e.*, u.username FROM entries e LEFT JOIN users u ON u.id = e.author_id WHERE "
        + " AND ".join(clauses) + " ORDER BY e.id DESC", values
    ).fetchall()
    return render_template("entries.html", entries=rows, selected=category, query=query, is_hidden=is_hidden)


@app.get("/eintrag/<int:entry_id>")
def entry_detail(entry_id):
    entry = db().execute(
        "SELECT e.*, u.username FROM entries e LEFT JOIN users u ON u.id = e.author_id WHERE e.id = ?",
        (entry_id,),
    ).fetchone()
    if not entry or not can_view_entry(entry):
        abort(404)
    hidden = is_hidden(entry)
    images = [] if hidden else db().execute(
        "SELECT id, kind FROM images WHERE entry_id = ? ORDER BY id", (entry_id,)
    ).fetchall()
    return render_template("detail.html", entry=entry, hidden=hidden, images=images)


@app.post("/eintrag/<int:entry_id>/anzeigen")
def reveal_entry(entry_id):
    entry = db().execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
    if not entry or not can_view_entry(entry):
        abort(404)
    revealed = session.get("revealed", [])
    session["revealed"] = (revealed + [entry_id])[-100:]
    return redirect(url_for("entry_detail", entry_id=entry_id))


@app.get("/bild/<int:image_id>")
def image(image_id):
    row = db().execute(
        "SELECT i.data, i.mime, e.* FROM images i JOIN entries e ON e.id = i.entry_id WHERE i.id = ?",
        (image_id,),
    ).fetchone()
    if not row or not can_view_entry(row) or is_hidden(row):
        abort(404)
    response = send_file(io.BytesIO(row["data"]), mimetype=row["mime"])
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "private, no-store"
    return response


@app.post("/spoiler")
def toggle_spoiler():
    session["spoiler_guard"] = not session.get("spoiler_guard", True)
    session.pop("revealed", None)
    session.pop("guide_revealed", None)
    return redirect(url_for("home"))


@app.get("/spielguide")
def guide():
    hidden = session.get("spoiler_guard", True) and not session.get("guide_revealed", False)
    return render_template("guide.html", hidden=hidden)


@app.post("/spielguide/anzeigen")
def reveal_guide():
    session["guide_revealed"] = True
    return redirect(url_for("guide"))


@app.route("/registrieren", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, password = request.form.get("username", "").strip(), request.form.get("password", "")
        if not valid_username(name) or len(password) < 12:
            flash("Benutzername: 3–30 Zeichen (Buchstaben, Zahlen, . _ -). Passwort: mindestens 12 Zeichen.", "error")
        else:
            try:
                db().execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                             (name, generate_password_hash(password)))
                db().commit()
            except sqlite3.IntegrityError:
                flash("Dieser Benutzername ist bereits vergeben.", "error")
            else:
                flash("Konto erstellt. Du kannst dich jetzt anmelden.", "success")
                return redirect(url_for("login"))
    return render_template("auth.html", mode="register")


@app.route("/anmelden", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = db().execute("SELECT * FROM users WHERE username = ?", (request.form.get("username", "").strip(),)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            spoiler_guard = session.get("spoiler_guard", True)
            session.clear()
            session["user_id"] = user["id"]
            session["spoiler_guard"] = spoiler_guard
            flash("Willkommen zurück!", "success")
            return redirect(url_for("home"))
        flash("Benutzername oder Passwort ist falsch.", "error")
    return render_template("auth.html", mode="login")


@app.post("/abmelden")
def logout():
    spoiler_guard = session.get("spoiler_guard", True)
    session.clear()
    session["spoiler_guard"] = spoiler_guard
    flash("Du bist abgemeldet.", "success")
    return redirect(url_for("home"))


@app.route("/einreichen", methods=["GET", "POST"])
@login_required
def submit():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "")
        location = request.form.get("location", "").strip()
        description = request.form.get("description", "").strip()
        if not (3 <= len(title) <= 120 and category in CATEGORIES and 2 <= len(location) <= 160
                and 10 <= len(description) <= 5000):
            flash("Bitte fülle alle Felder innerhalb der angegebenen Grenzen aus.", "error")
        else:
            try:
                cursor = db().execute(
                    "INSERT INTO entries (title, category, location, description, spoiler, show_author, author_id) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (title, category, location, description, int("spoiler" in request.form),
                     int("show_author" in request.form), g.user["id"]),
                )
                save_images(cursor.lastrowid)
                db().commit()
            except ValueError as error:
                db().rollback()
                flash(str(error), "error")
            else:
                flash("Dein Fund wurde eingereicht und wartet auf Freigabe.", "success")
                return redirect(url_for("account"))
    return render_template("submit.html")


@app.route("/konto", methods=["GET", "POST"])
@login_required
def account():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        current = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        if not check_password_hash(g.user["password_hash"], current):
            flash("Das aktuelle Passwort ist falsch.", "error")
        elif not valid_username(username) or (new_password and len(new_password) < 12):
            flash("Ungültiger Benutzername oder neues Passwort zu kurz (mindestens 12 Zeichen).", "error")
        else:
            try:
                password_hash = generate_password_hash(new_password) if new_password else g.user["password_hash"]
                db().execute("UPDATE users SET username = ?, password_hash = ? WHERE id = ?",
                             (username, password_hash, g.user["id"]))
                db().commit()
            except sqlite3.IntegrityError:
                flash("Dieser Benutzername ist bereits vergeben.", "error")
            else:
                flash("Kontodaten aktualisiert.", "success")
                return redirect(url_for("account"))
    own = db().execute("SELECT * FROM entries WHERE author_id = ? ORDER BY id DESC", (g.user["id"],)).fetchall()
    return render_template("account.html", entries=own, is_hidden=is_hidden)


@app.get("/admin")
@admin_required
def admin():
    rows = db().execute(
        "SELECT e.*, u.username FROM entries e LEFT JOIN users u ON u.id = e.author_id ORDER BY "
        "CASE e.status WHEN 'pending' THEN 0 ELSE 1 END, e.id DESC"
    ).fetchall()
    users = db().execute("SELECT id, username, is_admin, created_at FROM users ORDER BY id").fetchall()
    return render_template("admin.html", entries=rows, users=users, is_hidden=is_hidden)


@app.post("/admin/eintrag/<int:entry_id>")
@admin_required
def moderate(entry_id):
    entry = db().execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
    if not entry:
        abort(404)
    action = request.form.get("action")
    if action == "approved" and is_hidden(entry):
        flash("Bitte bestätige zuerst die Spoilerwarnung und prüfe den Eintrag.", "error")
        return redirect(url_for("entry_detail", entry_id=entry_id))
    if action == "delete":
        db().execute("DELETE FROM entries WHERE id = ?", (entry_id,))
    elif action in STATUSES:
        note = request.form.get("review_note", entry["review_note"]).strip()[:500]
        db().execute("UPDATE entries SET status = ?, review_note = ? WHERE id = ?", (action, note, entry_id))
    else:
        abort(400)
    db().commit()
    flash("Eintrag aktualisiert.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/eintrag/<int:entry_id>/bearbeiten", methods=["GET", "POST"])
@admin_required
def edit_entry(entry_id):
    entry = db().execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
    if not entry:
        abort(404)
    if is_hidden(entry):
        return redirect(url_for("entry_detail", entry_id=entry_id))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "")
        location = request.form.get("location", "").strip()
        description = request.form.get("description", "").strip()
        if not (3 <= len(title) <= 120 and category in CATEGORIES and 2 <= len(location) <= 160
                and 10 <= len(description) <= 5000):
            flash("Bitte fülle alle Felder innerhalb der angegebenen Grenzen aus.", "error")
        else:
            try:
                db().execute(
                    "UPDATE entries SET title = ?, category = ?, location = ?, description = ?, spoiler = ? WHERE id = ?",
                    (title, category, location, description, int("spoiler" in request.form), entry_id),
                )
                for kind in ("map", "item"):
                    if request.form.get(f"remove_{kind}") or (request.files.get(kind) and request.files[kind].filename):
                        db().execute("DELETE FROM images WHERE entry_id = ? AND kind = ?", (entry_id, kind))
                save_images(entry_id)
                db().commit()
            except ValueError as error:
                db().rollback()
                flash(str(error), "error")
            else:
                flash("Eintrag gespeichert.", "success")
                return redirect(url_for("admin"))
    return render_template("submit.html", entry=entry)


@app.post("/admin/nutzer/<int:user_id>/loeschen")
@admin_required
def delete_user(user_id):
    user = db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        abort(404)
    if user["is_admin"]:
        flash("Administratorkonten können hier nicht gelöscht werden.", "error")
    else:
        db().execute("DELETE FROM users WHERE id = ?", (user_id,))
        db().commit()
        flash("Konto gelöscht; bestehende Einträge bleiben anonym erhalten.", "success")
    return redirect(url_for("admin"))


@app.post("/admin/backup")
@admin_required
def backup():
    with tempfile.TemporaryDirectory() as directory:
        target_path = Path(directory) / "backup.sqlite3"
        target = sqlite3.connect(target_path)
        try:
            db().backup(target)
        finally:
            target.close()
        data = target_path.read_bytes()
    return send_file(io.BytesIO(data), as_attachment=True, download_name="vice-companion-backup.sqlite3",
                     mimetype="application/vnd.sqlite3")


@app.errorhandler(413)
def too_large(_error):
    if request.path.startswith("/api/"):
        return {"error": "too_large"}, 413
    return render_template("error.html", message="Die Anfrage ist zu groß. Maximal 10 MB insgesamt."), 413


from api import create_api

app.register_blueprint(create_api(db, save_images, valid_username, backup))


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
