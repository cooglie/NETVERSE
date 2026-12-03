# NETVERSE

**Ein Internet im Internet.** NETVERSE ist eine selbst gehostete LAN/WLAN-Webwelt: Ein Computer startet den Server, alle anderen Geräte öffnen NETVERSE im Browser.

## Start

Voraussetzung: Python 3.10 oder neuer.

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python start.py
```

**Windows (PowerShell)**
```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python start.py
```

Danach zeigt das Terminal die lokale Adresse und die WLAN-Adresse an. Auf anderen Geräten im selben Netzwerk die WLAN-Adresse öffnen. Standard-Port: **7001**.

## Was diese erste Basisversion enthält

- Plattformkonto mit sicher gehashten Passwörtern; das erste Konto wird Administrator.
- Gemeinsame NETCOIN-Währung (NC) und Transaktionsjournal.
- Domainregistrierung mit Gebühren und eindeutigen lokalen NETVERSE-Adressen.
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
- Für den ersten Start einen starken Account-Namen und ein starkes Passwort wählen. Das erste Konto erhält Adminrechte.
- Datenbank und Uploads bleiben lokal. Vor Updates den Ordner `netverse/data/` sichern.
- Benutzer-Websites verwenden in dieser Basisversion sichere Text-/HTML-Vorlagen. Beliebiger Website-Code wird nicht auf dem Server ausgeführt.
- NETVERSE nutzt vorerst eine gemeinsame Plattformidentität. Getrennte Konten pro Website, der vollständige Drag-and-drop-Editor, Marktplatz, Chat, NPC-Simulation und weitere Dienste sind als nächste Ausbaustufen vorgesehen.
- NETCOIN ist ausschließlich virtuelles Spielgeld ohne realen Geldwert.

## Konfiguration

Optional über Umgebungsvariablen:

- `NETVERSE_HOST` – Standard `0.0.0.0`
- `NETVERSE_PORT` – Standard `7001`
- `NETVERSE_OPEN_BROWSER=1` – Browser beim Start öffnen

## Lizenz

Noch nicht festgelegt.
