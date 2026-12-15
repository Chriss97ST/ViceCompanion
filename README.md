# Vice Companion

Inoffizieller GTA-VI-Begleiter. Das statische deutsch/englische Frontend mit Guide und Community läuft auf GitHub Pages; die Flask-API mit Konten, moderierten Funden und SQLite läuft separat auf Debian. Inhalte von Nutzern werden nicht automatisch übersetzt. Die bisherige serverseitige Oberfläche bleibt zusätzlich zur Kompatibilität verfügbar.

Der Guide kennzeichnet seine Quellen und unterscheidet Trainingsfortschritt von kurzzeitigen Boni. Es gibt keine belastbar belegte allgemeingültige schnellste Route zum Maximum; Updates können Angaben ändern. Der Spoilerschutz wird im Frontend für Guide und Community gemeinsam gespeichert. Community-Daten sind nicht offline verfügbar.

## Voraussetzungen

- Ein Debian-Server mit öffentlicher IP, Python 3.10+, Domain und geöffneten Ports 80 und 443.
- Ein GitHub-Repository mit aktivierbarem GitHub Pages und GitHub Actions. Bei privaten Repositories gelten die jeweiligen GitHub-Planbeschränkungen.
- Ein DNS-`A`-Eintrag (ggf. zusätzlich `AAAA`) für z. B. `community.example.com`, der auf den Server zeigt. Die Domain muss vor der Zertifikatsausstellung erreichbar sein.
- Shell-Zugang mit administrativen Rechten. Ersetze in den folgenden Schritten Repository-URL und Domain durch deine eigenen Werte.

## 1. Backend auf Debian einrichten

1. System vorbereiten und Anwendung auschecken:

   ```sh
   sudo apt update
   sudo apt install -y git python3 python3-venv nginx certbot python3-certbot-nginx
   sudo useradd --system --home /var/lib/vice-companion --shell /usr/sbin/nologin vicecompanion
   sudo git clone https://github.com/Chriss97ST/ViceCompanion.git /opt/vice-companion
   cd /opt/vice-companion
   sudo python3 -m venv .venv
   sudo .venv/bin/pip install -r requirements.txt
   ```

   Bei einem privaten Repository einen geeigneten Git-Zugang einrichten; Zugangsdaten nicht in die Repository-URL schreiben.

2. Initiales Admin-Passwort **privat** festlegen:

   ```sh
   sudo touch /etc/vice-companion.env
   sudo chmod 600 /etc/vice-companion.env
   sudo nano /etc/vice-companion.env
   ```

   In die Datei folgende Zeilen eintragen:

   ```text
   GTA_ADMIN_PASSWORD=ZUFALLSPASSWORT_HIER_EINTRAGEN
   GTA_PAGES_ORIGIN=https://DEIN-GITHUB-NAME.github.io
   ```

   Das initiale Admin-Passwort zufällig und lang wählen (mindestens 12 Zeichen; für die systemd-Umgebungsdatei einfache Buchstaben/Ziffern verwenden). Bei `GTA_PAGES_ORIGIN` nur den **Origin** der späteren Pages-URL ohne Repository-Pfad oder abschließenden Schrägstrich eintragen; bei eigener Pages-Domain diese verwenden. Nicht in Git einchecken oder in die Shell-Historie schreiben. Der initiale Admin heißt `CSx`; anschließend unter **Mein Konto** Benutzername und Passwort ändern. Nach einer Änderung der Umgebungsdatei den Dienst neu starten.

3. Dienst installieren und starten:

   ```sh
   sudo cp deploy/vice-companion.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now vice-companion
   sudo systemctl status vice-companion --no-pager
   ```

   Die Datenbank und der automatisch erzeugte Signaturschlüssel liegen in `/var/lib/vice-companion/`. Nach erfolgreichem ersten Start kannst du `GTA_ADMIN_PASSWORD` aus `/etc/vice-companion.env` entfernen; die Datei selbst muss für systemd bestehen bleiben. Bei Problemen: `sudo journalctl -u vice-companion -n 100 --no-pager`. Der Dienst lauscht nur auf `127.0.0.1:8000`.

4. Nginx konfigurieren: Datei `deploy/nginx.conf` nach `/etc/nginx/conf.d/vice-companion.conf` kopieren und dort `community.example.com` ersetzen. Falls der Server kein IPv6 hat, `listen [::]:80;` entfernen. Falls eine andere Website denselben Hostnamen verwendet, diese Konfiguration entsprechend integrieren. Danach:

   ```sh
   sudo nginx -t
   sudo systemctl reload nginx
   sudo certbot --nginx -d community.example.com --redirect
   sudo certbot renew --dry-run
   ```

   Certbot richtet HTTPS und die HTTP-Umleitung ein. Rufe `https://community.example.com` auf und prüfe die Erreichbarkeit; Login und Registrierung im Pages-Frontend werden nach Schritt 2 getestet. Nur HTTPS verwenden: Der Dienst setzt für die alte Oberfläche Secure-Cookies, die API verwendet Bearer-Tokens. Nginx begrenzt Anmelde-/Registrierungsversuche pro IP; das ersetzt keinen umfassenden Schutz gegen verteilte Angriffe. Achte auf Updates, Monitoring, Firewall, Datenschutz/Impressum und ein Backup-Konzept, bevor du den Dienst öffentlich betreibst.

## 2. Frontend auf GitHub Pages veröffentlichen

1. Im Repository `pages/config.json` bearbeiten und den HTTPS-**Origin** des Backends setzen, z. B.:

   ```json
   { "backendUrl": "https://community.example.com" }
   ```

   Keine Zugangsdaten, Pfade oder abschließende Fragmente eintragen. Das ist eine öffentliche Konfiguration, kein Secret. Ohne gültige Adresse zeigt der Guide einen Hinweis statt Community-Links.
2. Änderungen committen und auf den Branch `main` des eigenen GitHub-Repositories pushen. Für einen anderen Veröffentlichungsbranch `.github/workflows/pages.yml` entsprechend ändern.
3. Auf GitHub unter **Settings → Pages → Build and deployment → Source** die Option **GitHub Actions** wählen. Unter **Actions → Deploy Pages** den Lauf prüfen; bei Bedarf manuell auslösen. Die tatsächliche URL steht unter Settings → Pages bzw. im Deployment.
4. Die Pages-URL öffnen, `EN`/`DE`, Spoilerschutz, Registrierung und Community-Funde testen. Die Oberfläche bleibt auf Pages und ruft die API auf der Serverdomain auf; GitHub Pages führt kein Python aus. Ein HTTPS-Zertifikat, ein funktionierender Server und der korrekte `GTA_PAGES_ORIGIN` sind erforderlich.

## 3. PWA installieren und offline nutzen

Die Pages-Seite einmal online und über HTTPS öffnen. In Chrome/Edge das Installationssymbol bzw. „App installieren“ wählen; auf iPhone/iPad in Safari über **Teilen → Zum Home-Bildschirm** hinzufügen. Menübezeichnungen hängen vom Browser ab. Nach dem ersten Laden ist der statische Guide offline verfügbar. Anmelden, Einträge, Bilder, Moderation und externe Quellen benötigen weiterhin den Server bzw. Internet. Sprache, Spoilerschutz und ein bis zu 12 Stunden gültiges Anmelde-Token werden lokal im Browser gespeichert. Abmelden entfernt das lokale Token; ein bereits kopiertes Token bleibt bis zum Ablauf gültig, eine Passwortänderung entwertet es sofort. Auf gemeinsam genutzten Geräten abmelden. Bei einem neuen Release aktualisiert der Browser den Service Worker gegebenenfalls erst beim nächsten Besuch.

## Bedienung

- Registrierte Nutzer können unter **Fund teilen** einen Fund mit optional je einem Karten- und Fundbild einreichen (PNG, JPEG oder WebP; je maximal 4 MB, insgesamt maximal 10 MB).
- Der Admin prüft, veröffentlicht, bearbeitet oder löscht Einträge und kann Prüfhinweise hinterlassen. Nutzer sehen ihre Einreichungen unter **Mein Konto**. Bei Konto-Löschung bleiben zugehörige Einträge anonym erhalten.
- Der Nutzername wird bei veröffentlichten Einträgen nur mit Zustimmung angezeigt. Administratoren sehen den Ersteller unabhängig davon.
- Der gelbe Button schaltet den jeweiligen Spoilerschutz um. Markierte Community-Titel, Beschreibungen und Bilder sind sonst verborgen und müssen einzeln bestätigt werden; bei aktivem Schutz durchsucht die Textsuche nur nicht als Spoiler markierte Einträge. Die Einschätzung liegt bei Einreichenden und Administration.
- Unter **Admin** kann eine konsistente SQLite-Sicherung heruntergeladen werden. Sie enthält Nutzerkonten inklusive Passwort-Hashes, Einträge und Bilder. Die Datei enthält vertrauliche Daten und muss sicher aufbewahrt werden.

## Backup, Wiederherstellung und Updates

Backups regelmäßig außerhalb des Servers verschlüsselt sichern und Wiederherstellungen testen. Der Admin-Download sichert die Datenbank, nicht den Signaturschlüssel. Zur Wiederherstellung Dienst stoppen, das Backup als `/var/lib/vice-companion/companion.sqlite3` ablegen, Eigentümer `vicecompanion:vicecompanion` und restriktive Rechte sicherstellen und den Dienst starten. Alle Änderungen seit dem Backup gehen verloren. Der Schlüssel `secret.key` muss für die Datenwiederherstellung nicht ersetzt werden; sein Verlust meldet bestehende Sitzungen ab.

Für Updates zunächst Backup erstellen, dann in `/opt/vice-companion` den gewünschten geprüften Git-Stand holen, `.venv/bin/pip install -r requirements.txt` ausführen und `sudo systemctl restart vice-companion`. Bei Änderungen an `deploy/` die systemd-/Nginx-Konfiguration erneut installieren bzw. aktualisieren, anschließend `daemon-reload`, `nginx -t` und die betreffenden Dienste neu laden. Pages wird bei einem Push auf `main` separat veröffentlicht.

## Lokale Entwicklung und Tests

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export GTA_ADMIN_PASSWORD='LOKAL_GENERIERTES_PASSWORT'
python app.py
```

Flask: <http://127.0.0.1:5000>. Das Passwort nur bei der ersten Initialisierung setzen. Der eingebaute Server ist nicht für öffentliche Nutzung geeignet. Das Frontend separat mit `python -m http.server 8080 --directory pages` unter <http://localhost:8080> öffnen. Für lokale API-Tests vor dem Flask-Start `GTA_PAGES_ORIGIN=http://localhost:8080` setzen und vorübergehend in `pages/config.json` `{"backendUrl":"http://127.0.0.1:5000"}` eintragen. Im öffentlichen Betrieb ausschließlich HTTPS verwenden und die lokale Konfiguration nicht veröffentlichen.

```sh
python -m unittest discover -s tests -v
```
