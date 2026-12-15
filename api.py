import hashlib
import hmac
import io
import os
import sqlite3
import time
from functools import wraps

from flask import Blueprint, current_app, g, request, send_file
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash


def create_api(db, save_images, valid_username, backup):
    api = Blueprint("api", __name__, url_prefix="/api")
    categories = {"waffe", "fahrzeug", "event"}
    statuses = {"pending", "approved", "rejected"}

    def serializer():
        return URLSafeTimedSerializer(current_app.secret_key, salt="vice-api-v1")

    def password_fingerprint(user):
        return hashlib.sha256(user["password_hash"].encode()).hexdigest()

    def token_for(user):
        return serializer().dumps({"id": user["id"], "password": password_fingerprint(user)})

    def limit_authentication():
        secret = current_app.secret_key
        key = secret.encode() if isinstance(secret, str) else secret
        client = hmac.new(key, (request.remote_addr or "").encode(), hashlib.sha256).hexdigest()
        now = int(time.time())
        database = db()
        database.execute("BEGIN IMMEDIATE")
        database.execute("DELETE FROM auth_attempts WHERE attempted_at <= ?", (now - 60,))
        count, oldest = database.execute(
            "SELECT COUNT(*), MIN(attempted_at) FROM auth_attempts WHERE client_hash = ?", (client,)
        ).fetchone()
        if count >= 10:
            database.commit()
            return max(1, oldest + 60 - now)
        database.execute("INSERT INTO auth_attempts (client_hash, attempted_at) VALUES (?, ?)", (client, now))
        database.commit()
        return None

    @api.before_request
    def authenticate():
        origin = request.headers.get("Origin")
        allowed = os.environ.get("GTA_PAGES_ORIGIN", "").rstrip("/")
        if origin and origin != allowed:
            return {"error": "origin_not_allowed"}, 403
        if request.method == "OPTIONS":
            return "", 204
        if request.method == "POST" and request.path in {"/api/login", "/api/register"}:
            retry_after = limit_authentication()
            if retry_after is not None:
                return {"error": "rate_limited"}, 429, {"Retry-After": str(retry_after)}
        g.user = None
        authorization = request.headers.get("Authorization", "")
        if authorization.startswith("Bearer "):
            try:
                token = serializer().loads(authorization[7:], max_age=12 * 60 * 60)
                user = db().execute("SELECT * FROM users WHERE id = ?", (token["id"],)).fetchone()
                if user and token["password"] == password_fingerprint(user):
                    g.user = user
            except (BadSignature, SignatureExpired, KeyError, TypeError):
                pass

    @api.after_request
    def cors(response):
        origin = request.headers.get("Origin")
        if origin and origin == os.environ.get("GTA_PAGES_ORIGIN", "").rstrip("/"):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            response.headers.add("Vary", "Origin")
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @api.errorhandler(HTTPException)
    def api_error(error):
        code = "too_large" if error.code == 413 else "request_failed"
        return {"error": code, "status": error.code}, error.code

    def require_user(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not g.user:
                return {"error": "login_required"}, 401
            return view(*args, **kwargs)
        return wrapped

    def require_admin(view):
        @wraps(view)
        @require_user
        def wrapped(*args, **kwargs):
            if not g.user["is_admin"]:
                return {"error": "forbidden"}, 403
            return view(*args, **kwargs)
        return wrapped

    def user_data(user):
        return {"id": user["id"], "username": user["username"], "is_admin": bool(user["is_admin"])}

    def entry_row(entry_id):
        return db().execute(
            "SELECT e.*, u.username FROM entries e LEFT JOIN users u ON u.id = e.author_id WHERE e.id = ?",
            (entry_id,),
        ).fetchone()

    def can_view(entry):
        return entry["status"] == "approved" or bool(
            g.user and (g.user["is_admin"] or g.user["id"] == entry["author_id"])
        )

    def entry_data(entry, reveal=False):
        hidden = bool(entry["spoiler"] and not reveal)
        data = {key: entry[key] for key in ("id", "category", "status", "spoiler", "created_at")}
        data["hidden"] = hidden
        if not hidden:
            data.update({key: entry[key] for key in ("title", "location", "description", "show_author")})
            data["username"] = entry["username"] if entry["show_author"] or (
                g.user and (g.user["is_admin"] or g.user["id"] == entry["author_id"])
            ) else None
            if g.user and (g.user["is_admin"] or g.user["id"] == entry["author_id"]):
                data["review_note"] = entry["review_note"]
        return data

    def revealed():
        return request.args.get("reveal") == "1"

    def valid_entry(form):
        title = form.get("title", "").strip()
        category = form.get("category", "")
        location = form.get("location", "").strip()
        description = form.get("description", "").strip()
        if not (3 <= len(title) <= 120 and category in categories and 2 <= len(location) <= 160
                and 10 <= len(description) <= 5000):
            return None
        return title, category, location, description

    @api.post("/register")
    def register():
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict):
            return {"error": "invalid_input"}, 400
        name, password = data.get("username"), data.get("password")
        if not isinstance(name, str) or not isinstance(password, str):
            return {"error": "invalid_input"}, 400
        name = name.strip()
        if not valid_username(name) or not 12 <= len(password) <= 256:
            return {"error": "invalid_credentials"}, 400
        try:
            db().execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                         (name, generate_password_hash(password)))
            db().commit()
        except sqlite3.IntegrityError:
            db().rollback()
            return {"error": "username_taken"}, 409
        return {"ok": True}, 201

    @api.post("/login")
    def login():
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict):
            return {"error": "invalid_input"}, 400
        name, password = data.get("username"), data.get("password")
        if not isinstance(name, str) or not isinstance(password, str) or len(password) > 256:
            return {"error": "invalid_login"}, 401
        user = db().execute("SELECT * FROM users WHERE username = ?", (name.strip(),)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            return {"error": "invalid_login"}, 401
        return {"token": token_for(user), "user": user_data(user)}

    @api.get("/me")
    @require_user
    def me():
        return {"user": user_data(g.user)}

    @api.post("/me")
    @require_user
    def update_me():
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict):
            return {"error": "invalid_input"}, 400
        name, current, new = data.get("username"), data.get("current_password"), data.get("new_password", "")
        if not all(isinstance(value, str) for value in (name, current, new)):
            return {"error": "invalid_input"}, 400
        name = name.strip()
        if len(current) > 256 or not check_password_hash(g.user["password_hash"], current):
            return {"error": "invalid_login"}, 400
        if not valid_username(name) or (new and not 12 <= len(new) <= 256):
            return {"error": "invalid_credentials"}, 400
        try:
            password_hash = generate_password_hash(new) if new else g.user["password_hash"]
            db().execute("UPDATE users SET username = ?, password_hash = ? WHERE id = ?",
                         (name, password_hash, g.user["id"]))
            db().commit()
        except sqlite3.IntegrityError:
            db().rollback()
            return {"error": "username_taken"}, 409
        user = db().execute("SELECT * FROM users WHERE id = ?", (g.user["id"],)).fetchone()
        return {"token": token_for(user), "user": user_data(user)}

    @api.get("/entries")
    def entries():
        scope = request.args.get("scope", "public")
        if scope not in {"public", "own", "all"}:
            return {"error": "invalid_input"}, 400
        if scope != "public" and not g.user:
            return {"error": "login_required"}, 401
        if scope == "all" and not g.user["is_admin"]:
            return {"error": "forbidden"}, 403
        clauses, values = [], []
        if scope == "public":
            clauses.append("e.status = 'approved'")
        elif scope == "own":
            clauses.append("e.author_id = ?")
            values.append(g.user["id"])
        category = request.args.get("category", "")
        if category:
            if category not in categories:
                return {"error": "invalid_input"}, 400
            clauses.append("e.category = ?")
            values.append(category)
        query = request.args.get("q", "").strip()[:100]
        if query:
            if not revealed():
                clauses.append("e.spoiler = 0")
            clauses.append("(e.title LIKE ? OR e.location LIKE ? OR e.description LIKE ?)")
            values.extend([f"%{query}%"] * 3)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        rows = db().execute(
            "SELECT e.*, u.username FROM entries e LEFT JOIN users u ON u.id = e.author_id"
            + where + " ORDER BY e.id DESC LIMIT 200", values,
        ).fetchall()
        return {"entries": [entry_data(row, revealed()) for row in rows]}

    @api.get("/entries/<int:entry_id>")
    def detail(entry_id):
        entry = entry_row(entry_id)
        if not entry or not can_view(entry):
            return {"error": "not_found"}, 404
        data = entry_data(entry, revealed())
        if not data["hidden"]:
            data["images"] = [dict(row) for row in db().execute(
                "SELECT id, kind FROM images WHERE entry_id = ? ORDER BY id", (entry_id,)
            ).fetchall()]
        return {"entry": data}

    @api.get("/images/<int:image_id>")
    def image(image_id):
        row = db().execute("SELECT entry_id, mime, data FROM images WHERE id = ?", (image_id,)).fetchone()
        if not row:
            return {"error": "not_found"}, 404
        entry = entry_row(row["entry_id"])
        if not entry or not can_view(entry) or (entry["spoiler"] and not revealed()):
            return {"error": "not_found"}, 404
        return send_file(io.BytesIO(row["data"]), mimetype=row["mime"])

    @api.post("/entries")
    @require_user
    def submit():
        values = valid_entry(request.form)
        if not values:
            return {"error": "invalid_entry"}, 400
        try:
            cursor = db().execute(
                "INSERT INTO entries (title, category, location, description, spoiler, show_author, author_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (*values, int("spoiler" in request.form), int("show_author" in request.form), g.user["id"]),
            )
            save_images(cursor.lastrowid)
            db().commit()
        except ValueError:
            db().rollback()
            return {"error": "invalid_image"}, 400
        return {"ok": True}, 201

    @api.post("/admin/entries/<int:entry_id>")
    @require_admin
    def moderate(entry_id):
        entry = entry_row(entry_id)
        if not entry:
            return {"error": "not_found"}, 404
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict):
            return {"error": "invalid_input"}, 400
        action, note = data.get("action"), data.get("review_note", "")
        if not isinstance(action, str) or not isinstance(note, str):
            return {"error": "invalid_input"}, 400
        if action == "approved" and entry["spoiler"] and data.get("confirmed") is not True:
            return {"error": "confirmation_required"}, 400
        if action == "delete":
            db().execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        elif action in statuses:
            db().execute("UPDATE entries SET status = ?, review_note = ? WHERE id = ?",
                         (action, note.strip()[:500], entry_id))
        else:
            return {"error": "invalid_input"}, 400
        db().commit()
        return {"ok": True}

    @api.post("/admin/entries/<int:entry_id>/edit")
    @require_admin
    def edit(entry_id):
        entry = entry_row(entry_id)
        if not entry:
            return {"error": "not_found"}, 404
        if entry["spoiler"] and request.form.get("confirmed") != "1":
            return {"error": "confirmation_required"}, 400
        values = valid_entry(request.form)
        if not values:
            return {"error": "invalid_entry"}, 400
        try:
            db().execute("UPDATE entries SET title = ?, category = ?, location = ?, description = ?, spoiler = ? WHERE id = ?",
                         (*values, int("spoiler" in request.form), entry_id))
            for kind in ("map", "item"):
                if request.form.get(f"remove_{kind}") or (request.files.get(kind) and request.files[kind].filename):
                    db().execute("DELETE FROM images WHERE entry_id = ? AND kind = ?", (entry_id, kind))
            save_images(entry_id)
            db().commit()
        except ValueError:
            db().rollback()
            return {"error": "invalid_image"}, 400
        return {"ok": True}

    @api.get("/admin/users")
    @require_admin
    def users():
        rows = db().execute("SELECT id, username, is_admin, created_at FROM users ORDER BY id").fetchall()
        return {"users": [dict(row) for row in rows]}

    @api.post("/admin/users/<int:user_id>/delete")
    @require_admin
    def delete_user(user_id):
        user = db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            return {"error": "not_found"}, 404
        if user["is_admin"]:
            return {"error": "forbidden"}, 403
        db().execute("DELETE FROM users WHERE id = ?", (user_id,))
        db().commit()
        return {"ok": True}

    @api.post("/admin/backup")
    @require_admin
    def download_backup():
        return backup()

    return api
