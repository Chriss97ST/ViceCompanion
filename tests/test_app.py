import importlib
import io
import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path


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
        self.assertIn("Ausweichrolle".encode(), self.post("/spielguide/anzeigen", {}).data)
        self.post("/spoiler", {})
        self.assertIn("Ausweichrolle".encode(), self.client.get("/spielguide").data)
        self.post("/spoiler", {})
        self.assertNotIn("Ausweichrolle".encode(), self.client.get("/spielguide").data)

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


if __name__ == "__main__":
    unittest.main()
