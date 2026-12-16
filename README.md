# Vice Companion

Inoffizieller GTA-VI-Begleiter. Das statische deutsch/englische Frontend mit Guide und Community läuft auf GitHub Pages; die Flask-API mit Konten, moderierten Funden und SQLite läuft separat auf Debian. Inhalte von Nutzern werden nicht automatisch übersetzt. Die bisherige serverseitige Oberfläche bleibt lokal zur Kompatibilität verfügbar.

Die Community ist die Startseite; beim ersten Besuch ist Englisch voreingestellt. Die Sprachwahl bleibt gespeichert. Der Guide erklärt Stats und Training; Missionsbelohnungen stehen hinter einer Spoilerwarnung. Quellen und Angaben können durch Updates veralten. Der Spoilerschutz wird im Frontend für Guide und Community gemeinsam gespeichert. Community-Daten sind nicht offline verfügbar.

## Voraussetzungen

- Der bestehende Debian-Server mit Python 3.10+ und Caddy für `bemtools.de`. Die vorhandenen Dienste auf Port 8020 und 8021 bleiben unverändert.
- Ein GitHub-Repository mit aktivierbarem GitHub Pages und GitHub Actions. Bei privaten Repositories gelten die jeweiligen GitHub-Planbeschränkungen.
- Ein freier lokaler Port 8022 und ein noch nicht anderweitig verwendeter Caddy-Pfad `/vice-companion/api/`. Diese Annahmen vor der Einrichtung prüfen.
- Shell-Zugang mit administrativen Rechten. Es wird angenommen, dass Caddy direkt aus dem Internet erreichbar ist und TLS für `bemtools.de` bereits funktioniert. Steht ein CDN oder weiterer Proxy davor, siehe Hinweis unten.

## 1. Backend auf Debian einrichten

1. Bestehende Belegung und Caddy-Konfiguration prüfen. Nichts an den Diensten auf 8020/8021 ändern:

   ```sh
   sudo ss -ltnp
   sudo systemctl status caddy --no-pager
   sudo systemctl cat caddy
   ```

   Ist 8022 bereits belegt, einen anderen freien lokalen Port wählen und **sowohl** in `deploy/vice-companion.service` als auch in der späteren Caddy-Route ersetzen. Prüfe in der tatsächlich verwendeten Caddy-Konfiguration, dass `/vice-companion/api/` nicht bereits genutzt wird.

2. Anwendung auschecken und Abhängigkeiten installieren. Caddy, Nginx und Certbot werden dabei nicht installiert oder ersetzt:

   ```sh
   sudo apt update
   sudo apt install -y git python3 python3-venv
   sudo useradd --system --home /var/lib/vice-companion --shell /usr/sbin/nologin vicecompanion
   sudo git clone https://github.com/Chriss97ST/ViceCompanion.git /opt/vice-companion
   cd /opt/vice-companion
   sudo python3 -m venv .venv
   sudo .venv/bin/pip install -r requirements.txt
   ```

   Falls Benutzer oder Verzeichnis bereits existieren, nicht erneut anlegen bzw. klonen: vorhandene Installation prüfen und aktualisieren. Bei einem privaten Repository einen geeigneten Git-Zugang einrichten; Zugangsdaten nicht in die Repository-URL schreiben.

3. Initiales Admin-Passwort **privat** festlegen:

   ```sh
   sudo touch /etc/vice-companion.env
   sudo chmod 600 /etc/vice-companion.env
   sudo nano /etc/vice-companion.env
   ```

   In die Datei folgende Zeilen eintragen:

   ```text
   GTA_ADMIN_PASSWORD=ZUFALLSPASSWORT_HIER_EINTRAGEN
   GTA_PAGES_ORIGIN=https://chriss97st.github.io
   ```


   Das initiale Admin-Passwort zufällig und lang wählen (mindestens 12 Zeichen; für die systemd-Umgebungsdatei einfache Buchstaben/Ziffern verwenden). `GTA_PAGES_ORIGIN` muss genau dem **Origin** der tatsächlichen Pages-URL entsprechen, ohne Repository-Pfad oder abschließenden Schrägstrich; bei eigener Pages-Domain diese verwenden. Das Passwort nicht in Git einchecken oder in die Shell-Historie schreiben. Der initiale Admin heißt `CSx`; anschließend unter **Mein Konto** Benutzername und Passwort ändern. Nach einer Änderung der Umgebungsdatei den Dienst neu starten.

4. Dienst installieren und starten:

   ```sh
   sudo cp deploy/vice-companion.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable vice-companion
   sudo systemctl restart vice-companion
   sudo systemctl status vice-companion --no-pager
   curl -i http://127.0.0.1:8022/api/entries
   ```

   Der `curl`-Aufruf muss JSON mit `entries` liefern. Die Datenbank und der automatisch erzeugte Signaturschlüssel liegen in `/var/lib/vice-companion/`. Nach erfolgreichem ersten Start kannst du `GTA_ADMIN_PASSWORD` aus `/etc/vice-companion.env` entfernen; die Datei selbst muss für systemd bestehen bleiben. Bei Problemen: `sudo journalctl -u vice-companion -n 100 --no-pager`. Der Dienst lauscht nur auf `127.0.0.1:8022`; diesen Port nicht öffentlich freigeben.

5. In den **bereits vorhandenen** Site-Block für `bemtools.de` in der von Caddy verwendeten Konfiguration den Inhalt von `deploy/caddy-vice-companion.conf` ergänzen. Keinen zweiten Site-Block für dieselbe Domain erstellen und vorhandene Routen nicht entfernen:

   ```caddyfile
   handle /vice-companion/api/* {
       uri strip_prefix /vice-companion
       reverse_proxy 127.0.0.1:8022 {
           header_up X-Forwarded-For {remote_host}
       }
   }
   ```

   Die Route gilt nur für die API; andere Pfade auf `bemtools.de` und die Backends auf 8020/8021 bleiben in ihrer bestehenden Konfiguration. Bei bestehenden `handle`-Blöcken muss die neue Route auf derselben Ebene wie die Fallback-Route stehen. Bei einem expliziten `route`-Block oder spezielleren Matchern muss sie vor einer passenden unbedingten Fallback-Route stehen. Vorhandene Rewrite- oder Proxy-Regeln auf Konflikte prüfen; die tatsächliche Konfiguration wurde hier nicht eingesehen.

   Falls `/etc/caddy/Caddyfile` die aktive Datei ist, vor dem Neuladen prüfen:

   ```sh
   sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
   sudo systemctl reload caddy
   curl -i https://bemtools.de/vice-companion/api/entries
   ```

   Nur bei erfolgreicher Validierung neu laden. Verwende sonst den tatsächlichen Konfigurationspfad aus `systemctl cat caddy`. Der letzte Aufruf muss JSON mit `entries` liefern; anschließend auch die bisherigen Websites und Dienste prüfen. Für eine CORS-Prüfung zusätzlich `curl -i -H 'Origin: https://chriss97st.github.io' https://bemtools.de/vice-companion/api/entries` aufrufen: Die Antwort muss `Access-Control-Allow-Origin: https://chriss97st.github.io` enthalten.

   Die API begrenzt Anmeldungen und Registrierungen auf zehn Versuche pro Client-IP und Minute, gemeinsam über beide Gunicorn-Worker. Dafür speichert sie einen mit dem Anwendungsschlüssel erzeugten IP-Hash und den Zeitpunkt in SQLite; abgelaufene Einträge werden beim nächsten Anmelde- oder Registrierungsversuch gelöscht und können bis dahin in Datenbank-Backups enthalten sein. Caddy überschreibt `X-Forwarded-For` mit der direkten Gegenstelle; die API vertraut diesem Header nur in der mitgelieferten, ausschließlich lokal gebundenen systemd-Konfiguration. Steht ein CDN oder weiterer Proxy vor Caddy, ist `{remote_host}` dessen Adresse: In diesem Fall vor Veröffentlichung eine sichere, zur vorhandenen Proxy-Kette passende Client-IP-Konfiguration einrichten, sonst teilen sich Nutzer das Limit. Das Limit ersetzt keinen Schutz gegen verteilte Angriffe. Achte weiterhin auf Updates, Monitoring, Firewall, Datenschutz/Impressum und Backups.

## 2. Frontend auf GitHub Pages veröffentlichen

1. In `pages/config.json` ist der öffentliche Backend-Unterpfad bereits eingetragen:

   ```json
   { "backendUrl": "https://bemtools.de/vice-companion" }
   ```

   Das ist eine öffentliche Konfiguration, kein Secret. Bei Änderung des Caddy-Präfixes hier denselben Präfix eintragen. Keine Zugangsdaten, Query-Parameter oder Fragmente verwenden.
2. Änderungen committen und auf den Branch `main` des eigenen GitHub-Repositories pushen. Für einen anderen Veröffentlichungsbranch `.github/workflows/pages.yml` entsprechend ändern.
3. Auf GitHub unter **Settings → Pages → Build and deployment → Source** die Option **GitHub Actions** wählen. Unter **Actions → Deploy Pages** den Lauf prüfen; bei Bedarf manuell auslösen. Die tatsächliche URL steht unter Settings → Pages bzw. im Deployment.
4. Die Pages-URL öffnen, `EN`/`DE`, Spoilerschutz, Registrierung und Community-Funde testen. Die Oberfläche bleibt auf Pages und ruft die API auf der Serverdomain auf; GitHub Pages führt kein Python aus. Ein HTTPS-Zertifikat, ein funktionierender Server und der korrekte `GTA_PAGES_ORIGIN` sind erforderlich.

### Automatisches Backend-Deployment bei Push auf `main`

Nach der folgenden einmaligen Einrichtung starten zwei unabhängige GitHub-Actions-Workflows bei jedem Push auf `main`: **Deploy Pages** und **Deploy Backend**. Ein Commit allein löst nichts aus. Der Backend-Workflow führt zuerst die Tests aus und übermittelt dann die Commit-ID über SSH. Der Server akzeptiert nur den aktuellen `main`-Stand, installiert die Abhängigkeiten, startet ausschließlich `vice-companion.service` neu und prüft den lokalen API-Endpunkt. Ein manueller Start unter **Actions → Deploy Backend → Run workflow** ist ebenfalls für `main` möglich. Beide Deployments sind unabhängig und können unterschiedlich schnell fertig werden oder einzeln fehlschlagen; es gibt kein gemeinsames Rollback.

1. **Vorbereiten:** Backup erstellen und sicherstellen, dass die bestehende Installation unter `/opt/vice-companion` ein sauberer Git-Checkout mit funktionierendem `origin` ist und Python-Venv, `flock`, `curl` sowie `sudo` vorhanden sind. Der Server muss `origin` selbst lesen können; bei einem privaten Repository einen separaten schreibgeschützten GitHub-Deploy-Key für den Server einrichten. Das Skript erwartet den API-Port **8022**; bei einem abweichenden Port die Healthcheck-Adresse in `deploy/deploy-server.sh` vor der Installation anpassen. Datenbank und Schlüssel müssen wie oben beschrieben außerhalb des Checkouts in `/var/lib/vice-companion` liegen.
2. **Deploy-Benutzer und Rechte:** Der Workflow verwendet denselben SSH-Benutzer wie das bestehende Projekt (`SSH_USERNAME`); alternativ kann ein separater Deploy-Benutzer eingerichtet werden. Den Checkout einschließlich `.git` und `.venv` für diesen Benutzer beschreibbar machen; zuvor prüfen, dass sich darin keine Datenbank, Secrets oder fremden Dienste befinden. Der Dienstbenutzer `vicecompanion` muss den Checkout und die Venv weiterhin lesen und ausführen können. Der bestehende Benutzer und sein Schlüssel behalten ihre bisherigen Berechtigungen; deren Einschränkungen nicht ändern, wenn dadurch das andere Projekt beeinträchtigt würde.
3. **Serverseitiges Skript installieren:** Das geprüfte `deploy/deploy-server.sh` als `/usr/local/sbin/vice-companion-deploy` root-eigen und für den SSH-Benutzer ausführbar installieren. Das Skript und seine übergeordneten Verzeichnisse dürfen für diesen Benutzer nicht beschreibbar sein. Änderungen an dieser Datei im Repository werden aus Sicherheitsgründen nicht automatisch installiert; sie müssen nach Prüfung erneut administrativ übernommen werden.
4. **Dienstneustart erlauben:** Falls noch nicht vorhanden, mit `visudo` eine separate sudoers-Regel für den tatsächlichen Wert von `SSH_USERNAME` anlegen und prüfen; hier beispielhaft `csx`:

   ```text
   csx ALL=(root) NOPASSWD: /bin/systemctl restart vice-companion.service
   ```

   Die übrigen Schritte laufen ohne Root-Rechte. Bestehende weitergehende Berechtigungen werden durch diese Regel weder vorausgesetzt noch verändert.
5. **GitHub konfigurieren:** Unter **Settings → Secrets and variables → Actions** die Secrets `SSH_HOST`, `SSH_USERNAME`, `SSH_PRIVATE_KEY` und bei passwortgeschütztem Schlüssel `SSH_PASSPHRASE` hinterlegen, wie beim bestehenden Deployment. Repository-Secrets sind nicht automatisch zwischen Repositories verfügbar: Werte gegebenenfalls sicher erneut einrichten oder passende Organisations-Secrets freigeben. `SSH_HOST` darf einen optionalen Benutzerpräfix und Port enthalten; ohne Port wird **22097** verwendet. Zusätzlich ist `SSH_KNOWN_HOSTS` erforderlich: die vollständige OpenSSH-known-hosts-Zeile des Servers, bei Port 22097 mit `[hostname]:22097`. Den Host-Key-Fingerabdruck unabhängig über einen vertrauenswürdigen Kanal mit dem echten Server vergleichen; keine ungeprüfte Ausgabe von `ssh-keyscan` übernehmen. Der Host muss vom GitHub-hosted Runner erreichbar sein.
6. Änderungen committen und auf `main` pushen. In **Actions** beide Workflows und anschließend die öffentliche API prüfen. Secrets und Branch-Schutz vor dem ersten Push einrichten. Ein gemeinsam genutzter SSH-Schlüssel hat weiterhin die Rechte des bestehenden Serverkontos; wer das Secret verwenden oder Workflow-Code auf `main` ändern kann, kann diese Rechte potenziell ausüben. Ein separater, eingeschränkter Deploy-Zugang ist sicherer. Fehlschläge sind im jeweiligen Actions-Lauf sichtbar; ein schmutziger Checkout oder zwischenzeitlich überholter Commit wird ausdrücklich abgelehnt. Nach fehlgeschlagener Paketinstallation bleibt der neue Checkout möglicherweise liegen, der Dienst wird aber nicht neu gestartet; den Zustand prüfen und den Workflow nach Behebung erneut starten. Bei Fehler nach dem Neustart Dienst und Logs kontrollieren; es erfolgt kein automatisches Rollback.

Änderungen an systemd- oder Caddy-Dateien werden nicht automatisch installiert oder aktiviert; sie müssen weiterhin geprüft und separat administrativ übernommen werden.

## 3. PWA installieren und offline nutzen

Die Pages-Seite einmal online und über HTTPS öffnen. In Chrome/Edge das Installationssymbol bzw. „App installieren“ wählen; auf iPhone/iPad in Safari über **Teilen → Zum Home-Bildschirm** hinzufügen. Menübezeichnungen hängen vom Browser ab. Nach dem ersten Laden ist der statische Guide offline verfügbar. Anmelden, Einträge, Bilder, Moderation und externe Quellen benötigen weiterhin den Server bzw. Internet. Sprache, Spoilerschutz und ein bis zu 12 Stunden gültiges Anmelde-Token werden lokal im Browser gespeichert. Abmelden entfernt das lokale Token; ein bereits kopiertes Token bleibt bis zum Ablauf gültig, eine Passwortänderung entwertet es sofort. Auf gemeinsam genutzten Geräten abmelden. Bei einem neuen Release aktualisiert der Browser den Service Worker gegebenenfalls erst beim nächsten Besuch.

## Bedienung

- Registrierte Nutzer können unter **Fund teilen** einen Fund mit optional je einem Karten- und Fundbild einreichen (PNG, JPEG oder WebP; je maximal 4 MB, insgesamt maximal 10 MB).
- Suche und Kategorien filtern die Community; die Seitennavigation zeigt jeweils 12 Einträge. Der Editor bietet eine Vorschau, Zeichenzähler und einen automatisch im jeweiligen Browser gespeicherten Textentwurf. Bilder werden nicht gespeichert und müssen nach dem Wiederherstellen erneut ausgewählt werden. Nach erfolgreicher Einreichung wird der Entwurf gelöscht. Auf gemeinsam genutzten Geräten können andere Personen lokale Entwürfe lesen.
- Der Admin prüft, veröffentlicht, bearbeitet oder löscht Einträge und kann Prüfhinweise hinterlassen. Nutzer sehen ihre Einreichungen unter **Mein Konto**. Bei Konto-Löschung bleiben zugehörige Einträge anonym erhalten.
- Der Nutzername wird bei veröffentlichten Einträgen nur mit Zustimmung angezeigt. Administratoren sehen den Ersteller unabhängig davon.
- Der gelbe Button schaltet den jeweiligen Spoilerschutz um. Markierte Community-Titel, Beschreibungen und Bilder sind sonst verborgen und müssen einzeln bestätigt werden; bei aktivem Schutz durchsucht die Textsuche nur nicht als Spoiler markierte Einträge. Die Einschätzung liegt bei Einreichenden und Administration.
- Unter **Admin** kann eine konsistente SQLite-Sicherung heruntergeladen werden. Sie enthält Nutzerkonten inklusive Passwort-Hashes, Einträge und Bilder. Die Datei enthält vertrauliche Daten und muss sicher aufbewahrt werden.

### Optionale Admin-Recherche mit lokaler KI

Für den Recherche-Button sind eine Brave Search API und ein **auf dem Backend-Rechner** lokal erreichbarer Ollama-Dienst mit installiertem Modell nötig. Ohne diese Konfiguration bleiben alle anderen Funktionen nutzbar; der Button meldet die fehlende Einrichtung. In der geschützten systemd-Umgebungsdatei ergänzen und den Backend-Dienst neu starten:

```text
GTA_BRAVE_SEARCH_KEY=DEIN_BRAVE_SEARCH_API_KEY
GTA_OLLAMA_MODEL=NAME_DES_LOKAL_INSTALLIERTEN_MODELLS
GTA_OLLAMA_URL=http://127.0.0.1:11434
```

Den Schlüssel nicht einchecken. Ollama muss unter der konfigurierten Loopback-Adresse erreichbar sein; externe Modellserver werden nicht akzeptiert. Die Websuche übermittelt die Suchbegriffe (ergänzt um „GTA 6“) an Brave und kann Kosten verursachen. Bis zu fünf Suchergebnisse einschließlich Textauszügen werden an das lokale Modell übergeben; es werden keine vollständigen Webseiten heruntergeladen. Modell und Quellen können irren oder manipulative Anweisungen enthalten. Der Admin muss deshalb alle Angaben und Quellen selbst überprüfen, fehlende Felder ergänzen und den Entwurf einreichen. Er wird zunächst wie jeder andere Beitrag als **in Prüfung** gespeichert und erst durch eine separate Freigabe veröffentlicht. Es werden keine Bilder automatisch übernommen.

## Backup, Wiederherstellung und Updates

Backups regelmäßig außerhalb des Servers verschlüsselt sichern und Wiederherstellungen testen. Der Admin-Download sichert die Datenbank, nicht den Signaturschlüssel. Zur Wiederherstellung Dienst stoppen, das Backup als `/var/lib/vice-companion/companion.sqlite3` ablegen, Eigentümer `vicecompanion:vicecompanion` und restriktive Rechte sicherstellen und den Dienst starten. Alle Änderungen seit dem Backup gehen verloren. Der Schlüssel `secret.key` muss für die Datenwiederherstellung nicht ersetzt werden; sein Verlust meldet bestehende Sitzungen ab.

Nach Einrichtung des automatischen Deployments aktualisiert ein Push auf `main` Backend und Pages über separate Workflows. Ohne diese Einrichtung zunächst Backup erstellen, dann in `/opt/vice-companion` den gewünschten geprüften Git-Stand holen, `.venv/bin/pip install -r requirements.txt` ausführen und `sudo systemctl restart vice-companion`. Bei Änderungen an `deploy/` die systemd-/Caddy-Konfiguration kontrolliert aktualisieren, anschließend `daemon-reload` bzw. `caddy validate` ausführen und nur die betroffenen Dienste neu laden.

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
