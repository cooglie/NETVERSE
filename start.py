#!/usr/bin/env python3
"""NETVERSE cross-platform LAN server entry point."""
from pathlib import Path
import os, socket, sys, webbrowser

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
try:
    from netverse import create_app
except ModuleNotFoundError as exc:
    if exc.name == "flask":
        print("Flask fehlt. Installiere Abhängigkeiten mit: python -m pip install -r requirements.txt")
        raise SystemExit(1)
    raise

def lan_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("192.0.2.1", 80))
        return sock.getsockname()[0]
    except OSError:
        return "IP-ADRESSE-DES-SERVERS"
    finally:
        sock.close()

app = create_app()
host = os.environ.get("NETVERSE_HOST", "0.0.0.0")
port = int(os.environ.get("NETVERSE_PORT", "7001"))
print("\n" + "=" * 58)
print(" NETVERSE – dein Internet im Internet")
print("=" * 58)
print(f" Lokal:  http://127.0.0.1:{port}")
print(f" WLAN:   http://{lan_ip()}:{port}")
print(" Beenden: STRG+C")
print("=" * 58 + "\n")
if os.environ.get("NETVERSE_OPEN_BROWSER") == "1":
    webbrowser.open(f"http://127.0.0.1:{port}")
app.run(host=host, port=port, debug=False, threaded=True)
