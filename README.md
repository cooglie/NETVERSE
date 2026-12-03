# NETVERSE

**Ein Internet im Internet.** NETVERSE ist eine selbst gehostete LAN/WLAN-Webwelt: Ein Computer startet den Server, alle anderen Geräte öffnen NETVERSE im Browser.

## Komplettinstallation

Voraussetzung: **Python 3.10 oder neuer** und **Git**.

### macOS

Diesen kompletten Block im Terminal ausführen:

```bash
git clone https://github.com/cooglie/NETVERSE.git && cd NETVERSE && python3 -m venv .venv && .venv/bin/python -m pip install --upgrade pip && .venv/bin/python -m pip install -r requirements.txt && .venv/bin/python start.py
```

### Windows (PowerShell)

Diesen kompletten Block in PowerShell ausführen:

```powershell
git clone https://github.com/cooglie/NETVERSE.git; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; Set-Location NETVERSE; py -3 -m venv .venv; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; .\.venv\Scripts\python.exe -m pip install --upgrade pip; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; .\.venv\Scripts\python.exe -m pip install -r requirements.txt; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; .\.venv\Scripts\python.exe start.py
```

Die Befehle laden das Projekt herunter, erstellen eine isolierte Python-Umgebung, installieren alle benötigten Pakete und starten NETVERSE. Eine manuelle Aktivierung der virtuellen Umgebung ist nicht nötig.

## NETVERSE öffnen

Nach dem Start zeigt das Terminal zwei Adressen an:

- **Auf dem Server:** `http://127.0.0.1:7001`
- **Auf anderen Geräten im selben WLAN/LAN:** die im Terminal angezeigte WLAN-Adresse, zum Beispiel `http://192.168.1.25:7001`

Die Beispiel-IP ist nur ein Beispiel. Verwende die tatsächlich angezeigte Adresse deines Servers. Falls Windows oder macOS beim ersten Start nach Netzwerkzugriff fragt, erlaube den Zugriff für private Netzwerke. NETVERSE wird dadurch nicht automatisch aus dem Internet erreichbar.

Beenden: Im Terminal `STRG+C` drücken (macOS: `Ctrl+C`).

## Später erneut starten

Nach der Installation musst du NETVERSE nicht erneut herunterladen oder installieren.

**macOS:**
```bash
cd NETVERSE && .venv/bin/python start.py
```

**Windows (PowerShell):**
```powershell
cd NETVERSE
.\.venv\Scripts\python.exe start.py
```

## Bestehende NETVERSE-Installation aktualisieren

Mit diesen Befehlen aktualisierst du eine bereits installierte Instanz auf die neueste GitHub-Version. **Beende zuerst den laufenden Server** mit `STRG+C`. Führe die Befehle im NETVERSE-Projektordner aus. Deine lokale Datenbank und deine Konten bleiben dabei erhalten. Vor größeren Updates empfiehlt sich trotzdem eine Sicherung von `netverse/data/`.

**macOS:**
```bash
cd "/PFAD/ZU/NETVERSE"
git pull
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python start.py
```

Ersetze den Beispielpfad durch deinen tatsächlichen Installationsordner. Wenn du bereits im NETVERSE-Ordner bist, kannst du die erste Zeile weglassen.

**Windows (PowerShell):**
```powershell
cd "C:\PFAD\ZU\NETVERSE"
git pull
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

Ersetze den Beispielpfad durch deinen tatsächlichen Installationsordner. Wenn du bereits im NETVERSE-Ordner bist, kannst du die erste Zeile weglassen.

**Wichtig:** Falls du lokale Änderungen an Projektdateien vorgenommen hast, kann `git pull` wegen Konflikten abbrechen. Sichere solche Änderungen zuerst. Lösche niemals den Ordner `netverse/data/`, wenn du deine Konten und Spielstände behalten möchtest.

## Was diese erste Basisversion enthält

- Plattformkonto mit sicher gehashten Passwörtern; das erste Konto wird Administrator.
- Gemeinsame NETCOIN-Währung (NC) und Transaktionsjournal.
- Domainregistrierung mit Gebühren und eindeutigen lokalen NETVERSE-Adressen.
- Websites mit visuellem Rich-Text-Editor, Headerbild, Bildern, Überschriften, Links und Listen erstellen und bearbeiten.
- NETVERSE Search mit indizierter Volltextsuche über öffentliche Websites.
- Job-Center mit einmalig einlösbaren Aufträgen und NC-Belohnungen.
- Websites anlegen, veröffentlichen und über den internen Browser aufrufen.
- SQLite-Datenbank und Nutzerdaten lokal im Ordner `netverse/data/`.
- Keine externen APIs, CDNs oder Cloud-Dienste zur Laufzeit erforderlich.

## Projektstruktur

```
NETVERSE/
├── start.py
├── requirements.txt
├── README.md
└── netverse/
    ├── __init__.py
    ├── core.py
    ├── templates/
    ├── static/
    └── data/
```

## Wichtige Hinweise

- NETVERSE ist für ein vertrauenswürdiges privates LAN gedacht. Der Server bindet standardmäßig an alle Netzwerkschnittstellen, veröffentlicht ihn aber nicht automatisch im Internet.
- Für den ersten Start einen starken Benutzernamen und ein starkes Passwort wählen. Das erste Konto erhält Adminrechte.
- Datenbank und Nutzerdaten bleiben lokal. Vor Updates den Ordner `netverse/data/` sichern.
- Benutzer-Websites erlauben formatierte Inhalte und Bilder. Eingebettetes HTML wird serverseitig bereinigt; beliebiger JavaScript-Code wird nicht ausgeführt.
- NETVERSE nutzt vorerst eine gemeinsame Plattformidentität. Getrennte Konten pro Website, der vollständige Drag-and-drop-Editor, Marktplatz, Chat, NPC-Simulation und weitere Dienste sind als nächste Ausbaustufen vorgesehen.
- NETCOIN ist ausschließlich virtuelles Spielgeld ohne realen Geldwert.

## Konfiguration

Optional über Umgebungsvariablen:

- `NETVERSE_HOST` – Standard `0.0.0.0`
- `NETVERSE_PORT` – Standard `7001`
- `NETVERSE_OPEN_BROWSER=1` – Browser beim Start öffnen

## Lizenz

Noch nicht festgelegt.
