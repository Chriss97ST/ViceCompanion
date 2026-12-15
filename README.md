# Vice Companion

Ein inoffizieller, deutschsprachiger GTA-VI-Begleiter mit ausgewählten, quellenbasierten Gameplay-Tipps und Community-Funden für Waffen, Fahrzeuge und NPC-Events. Es sind bewusst keine unbelegten Fundorte vorinstalliert. Offizielle Informationen: [Rockstar Games](https://www.rockstargames.com/VI).


## Lokal starten

Python 3.10 oder neuer wird benötigt:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GTA_ADMIN_PASSWORD='DEIN_GEWUENSCHTES_STARTPASSWORT'
python app.py
```

Beim ersten Start das gewünschte initiale Admin-Passwort als `GTA_ADMIN_PASSWORD` setzen (mindestens 12 Zeichen). Verwende dafür das bei der Beauftragung gewählte Passwort; es ist absichtlich nicht im Quellcode hinterlegt. Der initiale Benutzername lautet `CSx`. Danach sind Benutzername und Passwort unter **Mein Konto** änderbar. Die Variable wird nur für die erstmalige Einrichtung benötigt. Öffne <http://127.0.0.1:5000>.

Die Anwendung ist für den **lokalen Betrieb** ausgelegt. Der eingebaute Server darf nicht ungeschützt im Internet veröffentlicht werden. Für einen öffentlichen Betrieb sind unter anderem HTTPS, ein geeigneter Produktionsserver, sichere Cookie-Konfiguration, Schutz vor automatisierten Anmeldeversuchen, rechtliche Prüfung und ein Betriebskonzept erforderlich. Das Passwort nicht in Shell-Historie, geteilten Dateien oder Versionskontrolle ablegen.

## Verwendung

- Ein Konto registrieren und unter **Fund teilen** einen Fund mit optional je einem Karten- und Fundbild einreichen (PNG, JPEG oder WebP; je maximal 4 MB, insgesamt maximal 10 MB).
- Der Admin sieht alle Einreichungen, kann sie freigeben, ablehnen, zurückstellen, bearbeiten oder löschen und einen Prüfhinweis hinterlassen. Nutzer sehen den Status unter **Mein Konto**. Bei Konto-Löschung bleiben zugehörige Einträge anonym erhalten.
- Der Nutzername wird bei veröffentlichten Einträgen nur mit Zustimmung beim Einreichen angezeigt. Administratoren sehen den Ersteller unabhängig davon.
- Der gelbe Button oben schaltet den Spoilerschutz um. Standardmäßig sind als spoilerhaltig markierte Titel, Beschreibungen und Bilder verborgen und müssen einzeln bestätigt werden. Bei aktivem Schutz durchsucht die Textsuche nur nicht als Spoiler markierte Einträge. Die Einschätzung, ob ein Eintrag Spoiler enthält, liegt bei Einreichenden und Administration.
- Unter **Admin** kann eine konsistente SQLite-Sicherung heruntergeladen werden. Sie enthält Nutzerkonten inklusive Passwort-Hashes, Einträge und Bilder. Die Datei enthält vertrauliche Daten und muss sicher aufbewahrt werden.

## Backup wiederherstellen

Anwendung stoppen, das Backup an einen sicheren Ort kopieren und die Datenbank `instance/companion.sqlite3` durch die Backup-Datei ersetzen. Anschließend die Anwendung erneut starten. Beim Wiederherstellen werden alle seit dem Backup erfolgten Änderungen ersetzt. Der Schlüssel `instance/secret.key` bleibt davon unberührt; ein Backup dieses Schlüssels ist für die Wiederherstellung der Daten nicht nötig.

## Tests

```sh
python -m unittest discover -s tests -v
```
