import importlib
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from werkzeug.middleware.proxy_fix import ProxyFix


TEMP = tempfile.TemporaryDirectory()
os.environ["GTA_DATABASE"] = str(Path(TEMP.name) / "test.sqlite3")
os.environ["GTA_ADMIN_PASSWORD"] = "test-password-only-123"
module = importlib.import_module("app")
app = module.app
app.config.update(TESTING=True)


class CompanionTests(unittest.TestCase):
    def setUp(self):
        with app.app_context():
            db = module.db()
            db.execute("DELETE FROM entries")
            db.execute("DELETE FROM users WHERE is_admin = 0")
            db.execute("DELETE FROM auth_attempts")
            db.commit()
        self.client = app.test_client()

    def token(self, path="/"):
        page = self.client.get(path)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def post(self, path, data, token_path="/"):
        return self.client.post(path, data={"csrf_token": self.token(token_path), **data}, follow_redirects=True)

    def login(self, username, password):
        return self.post("/anmelden", {"username": username, "password": password}, "/anmelden")

    def register(self):
        self.post("/registrieren", {"username": "Spieler", "password": "test-player-password"}, "/registrieren")
        self.login("Spieler", "test-player-password")

    def submit(self, **overrides):
        data = {"title": "Geheimer Wagen", "category": "fahrzeug", "location": "Versteckter Ort",
                "description": "Eine geheime Beschreibung.", "spoiler": "on", "show_author": "on"}
        data.update(overrides)
        return self.post("/einreichen", {key: value for key, value in data.items() if value is not None}, "/einreichen")

    def admin(self):
        self.login("CSx", "test-password-only-123")

    def test_submission_moderation_spoiler_and_backup(self):
        self.assertEqual(self.client.get("/einreichen").status_code, 302)
        self.register()
        self.submit(map=(io.BytesIO(b"\x89PNG\r\n\x1a\nexample"), "map.png"))
        with app.app_context():
            entry_id = module.db().execute("SELECT id FROM entries").fetchone()[0]
            image_id = module.db().execute("SELECT id FROM images").fetchone()[0]
        anonymous = app.test_client()
        self.assertEqual(anonymous.get(f"/eintrag/{entry_id}").status_code, 404)
        self.assertEqual(anonymous.get(f"/bild/{image_id}").status_code, 404)
        self.admin()
        blocked = self.post(f"/admin/eintrag/{entry_id}", {"action": "approved"})
        self.assertIn("Spoilerwarnung".encode(), blocked.data)
        with app.app_context():
            self.assertEqual(module.db().execute("SELECT status FROM entries WHERE id = ?", (entry_id,)).fetchone()[0], "pending")
        self.post(f"/eintrag/{entry_id}/anzeigen", {})
        self.post(f"/admin/eintrag/{entry_id}", {"action": "approved"})
        self.post("/abmelden", {})
        listing = self.client.get("/entdecken")
        self.assertNotIn(b"Geheimer Wagen", listing.data)
        self.assertNotIn(b"Geheimer Wagen", self.client.get(f"/eintrag/{entry_id}").data)
        self.assertEqual(self.client.get(f"/bild/{image_id}").status_code, 404)
        self.assertNotIn(b"Geheimer Wagen", self.client.get("/entdecken?suche=Geheimer").data)
        revealed = self.post(f"/eintrag/{entry_id}/anzeigen", {})
        self.assertIn(b"Geheimer Wagen", revealed.data)
        self.assertIn(b"Spieler", revealed.data)
        self.assertEqual(self.client.get(f"/bild/{image_id}").status_code, 200)
        self.post("/spoiler", {})
        self.assertIn(b"Geheimer Wagen", self.client.get("/entdecken?suche=Geheimer").data)
        self.admin()
        backup = self.post("/admin/backup", {})
        self.assertEqual(backup.status_code, 200)
        backup_path = Path(TEMP.name) / "backup.sqlite3"
        backup_path.write_bytes(backup.data)
        with sqlite3.connect(backup_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 2)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM images").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT status FROM entries").fetchone()[0], "approved")

    def test_permissions_csrf_and_invalid_upload(self):
        self.register()
        self.assertEqual(self.client.get("/admin").status_code, 403)
        self.assertEqual(self.client.post("/einreichen", data={}).status_code, 400)
        response = self.submit(item=(io.BytesIO(b"not an image"), "bad.png"))
        self.assertIn("nur PNG".encode(), response.data)
        with app.app_context():
            self.assertEqual(module.db().execute("SELECT COUNT(*) FROM entries").fetchone()[0], 0)

    def test_guide_protection_and_toggle(self):
        self.assertNotIn("Ausweichrolle".encode(), self.client.get("/spielguide").data)
        guide = self.post("/spielguide/anzeigen", {})
        self.assertIn("Ausweichrolle".encode(), guide.data)
        self.assertIn(b"STAMINA / AUSDAUER", guide.data)
        self.assertIn(b"FOCUS / FOKUS", guide.data)
        self.assertIn(b"HEALTH / GESUNDHEIT", guide.data)
        self.post("/spoiler", {})
        self.assertIn("Ausweichrolle".encode(), self.client.get("/spielguide").data)
        self.post("/spoiler", {})
        self.assertNotIn("Ausweichrolle".encode(), self.client.get("/spielguide").data)

    def test_secure_cookie_configuration(self):
        previous = app.config["SESSION_COOKIE_SECURE"]
        try:
            app.config["SESSION_COOKIE_SECURE"] = True
            response = app.test_client().get("/")
            self.assertIn("Secure", response.headers["Set-Cookie"])
        finally:
            app.config["SESSION_COOKIE_SECURE"] = previous

    def test_production_instance_environment(self):
        instance = Path(TEMP.name) / "production-instance"
        environment = os.environ.copy()
        environment.pop("GTA_DATABASE", None)
        environment.update(GTA_INSTANCE_PATH=str(instance), GTA_SECURE_COOKIES="1")
        subprocess.run(
            [sys.executable, "-c",
             "import app; assert app.app.config['SESSION_COOKIE_SECURE']; "
             "assert app.app.instance_path == __import__('os').environ['GTA_INSTANCE_PATH']"],
            env=environment, check=True, capture_output=True, text=True,
        )
        self.assertTrue((instance / "companion.sqlite3").is_file())
        self.assertTrue((instance / "secret.key").is_file())

    def test_api_cors_and_complete_moderation_flow(self):
        os.environ["GTA_PAGES_ORIGIN"] = "https://player.github.io"
        self.addCleanup(os.environ.pop, "GTA_PAGES_ORIGIN", None)
        origin = {"Origin": "https://player.github.io"}
        preflight = self.client.options("/api/login", headers={
            **origin, "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        })
        self.assertEqual(preflight.status_code, 204)
        self.assertEqual(preflight.headers["Access-Control-Allow-Origin"], origin["Origin"])
        self.assertEqual(self.client.get("/api/entries", headers={"Origin": "https://evil.example"}).status_code, 403)
        self.assertEqual(self.client.post("/api/register", json={
            "username": "Player", "password": "test-player-password",
        }, headers=origin).status_code, 201)
        login = self.client.post("/api/login", json={
            "username": "Player", "password": "test-player-password",
        }, headers=origin).get_json()
        player = {**origin, "Authorization": "Bearer " + login["token"]}
        self.assertEqual(self.client.post("/api/entries", data={
            "title": "Secret car", "category": "fahrzeug", "location": "Secret location",
            "description": "A secret description.", "spoiler": "on", "show_author": "on",
            "map": (io.BytesIO(b"\x89PNG\r\n\x1a\nexample"), "map.png"),
        }, headers=player).status_code, 201)
        with app.app_context():
            entry_id = module.db().execute("SELECT id FROM entries").fetchone()[0]
            image_id = module.db().execute("SELECT id FROM images").fetchone()[0]
        self.assertEqual(self.client.get(f"/api/entries/{entry_id}", headers=origin).status_code, 404)
        self.assertEqual(self.client.get("/api/admin/users", headers=player).status_code, 403)
        admin_login = self.client.post("/api/login", json={
            "username": "CSx", "password": "test-password-only-123",
        }, headers=origin).get_json()
        admin = {**origin, "Authorization": "Bearer " + admin_login["token"]}
        moderation = f"/api/admin/entries/{entry_id}"
        self.assertEqual(self.client.post(moderation, json={"action": "approved"}, headers=admin).status_code, 400)
        self.assertEqual(self.client.post(moderation, json={"action": "approved", "confirmed": True},
                                          headers=admin).status_code, 200)
        edit_data = {"title": "Changed secret", "category": "event", "location": "Another place",
                     "description": "A changed description.", "spoiler": "on"}
        self.assertEqual(self.client.post(f"{moderation}/edit", data=edit_data, headers=admin).status_code, 400)
        self.assertEqual(self.client.post(f"{moderation}/edit", data={**edit_data, "confirmed": "1"},
                                          headers=admin).status_code, 200)
        hidden = self.client.get(f"/api/entries/{entry_id}", headers=origin).get_json()["entry"]
        self.assertTrue(hidden["hidden"])
        self.assertNotIn("title", hidden)
        self.assertEqual(self.client.get(f"/api/images/{image_id}", headers=origin).status_code, 404)
        revealed = self.client.get(f"/api/entries/{entry_id}?reveal=1", headers=origin).get_json()["entry"]
        self.assertEqual(revealed["title"], "Changed secret")
        self.assertEqual(revealed["username"], "Player")
        self.assertEqual(self.client.get(f"/api/images/{image_id}?reveal=1", headers=origin).status_code, 200)
        self.assertEqual(self.client.post("/api/admin/backup", headers=admin).status_code, 200)
        self.assertEqual(self.client.post("/api/me", json={
            "username": "Player", "current_password": "test-player-password",
            "new_password": "new-player-password",
        }, headers=player).status_code, 200)
        self.assertEqual(self.client.get("/api/me", headers=player).status_code, 401)

    def test_api_large_request_reports_error_with_cors(self):
        os.environ["GTA_PAGES_ORIGIN"] = "https://player.github.io"
        self.addCleanup(os.environ.pop, "GTA_PAGES_ORIGIN", None)
        previous = app.config["MAX_CONTENT_LENGTH"]
        self.addCleanup(app.config.__setitem__, "MAX_CONTENT_LENGTH", previous)
        app.config["MAX_CONTENT_LENGTH"] = 20
        response = self.client.post("/api/login", data="x" * 50,
                                    content_type="application/json",
                                    headers={"Origin": "https://player.github.io"})
        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.get_json()["error"], "too_large")
        self.assertEqual(response.headers["Access-Control-Allow-Origin"], "https://player.github.io")

    def test_api_auth_rate_limit_is_per_client_and_expires(self):
        os.environ["GTA_PAGES_ORIGIN"] = "https://player.github.io"
        self.addCleanup(os.environ.pop, "GTA_PAGES_ORIGIN", None)
        origin = {"Origin": "https://player.github.io"}
        invalid = {"username": "CSx", "password": "wrong"}
        with patch("api.time.time", return_value=1000):
            for _ in range(10):
                response = self.client.post("/api/login", json=invalid, headers=origin)
                self.assertEqual(response.status_code, 401)
            limited = self.client.post("/api/register", json=invalid, headers=origin)
            self.assertEqual(limited.status_code, 429)
            self.assertEqual(limited.get_json()["error"], "rate_limited")
            self.assertEqual(limited.headers["Retry-After"], "60")
            self.assertEqual(limited.headers["Access-Control-Allow-Origin"], origin["Origin"])
            other_client = app.test_client()
            other_client.environ_base["REMOTE_ADDR"] = "192.0.2.2"
            self.assertEqual(other_client.post("/api/login", json=invalid, headers=origin).status_code, 401)
        with patch("api.time.time", return_value=1060):
            self.assertEqual(self.client.post("/api/login", json=invalid, headers=origin).status_code, 401)

    def test_existing_database_is_upgraded_without_losing_entries(self):
        with app.app_context():
            connection = module.db()
            connection.execute(
                "INSERT INTO entries (title, category, location, description) VALUES (?, ?, ?, ?)",
                ("Existing", "waffe", "Place", "Existing description"),
            )
            connection.execute("DROP TABLE auth_attempts")
            connection.commit()
            module.init_db()
            self.assertEqual(connection.execute("SELECT title FROM entries").fetchone()[0], "Existing")
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM auth_attempts").fetchone()[0], 0)

    def test_proxy_client_ip_with_trusted_caddy(self):
        original = app.wsgi_app
        self.addCleanup(setattr, app, "wsgi_app", original)
        app.wsgi_app = ProxyFix(original, x_for=1)
        invalid = {"username": "CSx", "password": "wrong"}
        for _ in range(10):
            self.assertEqual(self.client.post("/api/login", json=invalid,
                                             headers={"X-Forwarded-For": "192.0.2.1"}).status_code, 401)
        self.assertEqual(self.client.post("/api/login", json=invalid,
                                         headers={"X-Forwarded-For": "192.0.2.1"}).status_code, 429)
        self.assertEqual(self.client.post("/api/login", json=invalid,
                                         headers={"X-Forwarded-For": "192.0.2.2"}).status_code, 401)

    def test_anonymous_author_and_admin_edit(self):
        self.register()
        self.submit(spoiler=None, show_author=None)
        with app.app_context():
            entry_id = module.db().execute("SELECT id FROM entries").fetchone()[0]
        self.admin()
        self.post(f"/admin/eintrag/{entry_id}/bearbeiten", {
            "title": "Neuer Titel", "category": "event", "location": "Ein neuer Ort",
            "description": "Eine aktualisierte Beschreibung.",
        }, f"/admin/eintrag/{entry_id}/bearbeiten")
        self.post(f"/admin/eintrag/{entry_id}", {"action": "approved"})
        self.post("/abmelden", {})
        detail = self.client.get(f"/eintrag/{entry_id}")
        self.assertIn(b"Neuer Titel", detail.data)
        self.assertNotIn(b"Spieler", detail.data)

    def test_api_pagination_keeps_spoilers_hidden_and_reaches_later_entries(self):
        with app.app_context():
            connection = module.db()
            connection.executemany(
                "INSERT INTO entries (title, category, location, description, spoiler, status) VALUES (?, 'waffe', 'Place', 'Description here', ?, 'approved')",
                [(f"Entry {i}", i == 0) for i in range(205)],
            )
            connection.commit()
        first = self.client.get("/api/entries?page=1").get_json()
        self.assertEqual((first["total"], len(first["entries"]), first["page_size"]), (205, 12, 12))
        last = self.client.get("/api/entries?page=18").get_json()
        self.assertEqual(len(last["entries"]), 1)
        self.assertTrue(last["entries"][0]["hidden"])
        self.assertNotIn("title", last["entries"][0])
        self.assertEqual(self.client.get("/api/entries?page=0").status_code, 400)
        self.assertEqual(self.client.get("/api/entries?page=1&q=Entry%200").get_json()["total"], 0)
        self.assertEqual(self.client.get("/api/entries?page=1&q=Entry%200&reveal=1").get_json()["total"], 1)

    def test_admin_research_is_review_only_and_uses_configured_services(self):
        payload = {"query": "hidden vehicle", "language": "en"}
        self.assertEqual(self.client.post("/api/admin/research", json=payload).status_code, 401)
        self.client.post("/api/register", json={"username": "Player", "password": "test-player-password"})
        player_token = self.client.post("/api/login", json={"username": "Player", "password": "test-player-password"}).get_json()["token"]
        self.assertEqual(self.client.post("/api/admin/research", json=payload,
                                         headers={"Authorization": "Bearer " + player_token}).status_code, 403)
        admin_token = self.client.post("/api/login", json={"username": "CSx", "password": "test-password-only-123"}).get_json()["token"]
        headers = {"Authorization": "Bearer " + admin_token}
        self.assertEqual(self.client.post("/api/admin/research",
                                         json={"query": "vehicle", "language": []}, headers=headers).status_code, 400)
        search = {"web": {"results": [
            {"title": "Source", "url": "https://example.org/guide", "description": "A vehicle at the harbor."},
            {"title": "Bad", "url": "http://127.0.0.1/private", "description": "Not a public source."},
        ]}}
        draft = {"title": "Harbor vehicle", "category": "fahrzeug", "location": "Harbor", "description": "A vehicle can be found at the harbor."}
        responses = [io.BytesIO(json.dumps(search).encode()), io.BytesIO(json.dumps({"response": json.dumps(draft)}).encode())]
        with patch.dict(os.environ, {"GTA_BRAVE_SEARCH_KEY": "test-key", "GTA_OLLAMA_MODEL": "test-model",
                                     "GTA_OLLAMA_URL": "http://127.0.0.1:11434"}), \
             patch("api.urllib.request.build_opener") as build:
            build.return_value.open.side_effect = responses
            response = self.client.post("/api/admin/research", json=payload, headers=headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["draft"], draft)
            self.assertEqual(len(response.get_json()["sources"]), 1)
            requests = build.return_value.open.call_args_list
            self.assertEqual(requests[0].args[0].full_url.split("?")[0], "https://api.search.brave.com/res/v1/web/search")
            self.assertEqual(requests[1].args[0].full_url, "http://127.0.0.1:11434/api/generate")
            with app.app_context():
                self.assertEqual(module.db().execute("SELECT COUNT(*) FROM entries").fetchone()[0], 0)
        with patch.dict(os.environ, {"GTA_BRAVE_SEARCH_KEY": "key", "GTA_OLLAMA_MODEL": "model",
                                     "GTA_OLLAMA_URL": "http://example.org"}):
            self.assertEqual(self.client.post("/api/admin/research", json=payload, headers=headers).status_code, 503)


if __name__ == "__main__":
    unittest.main()
