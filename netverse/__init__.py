from pathlib import Path
from flask import Flask
from .core import register_routes, init_db

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.update(
        SECRET_KEY=__import__("os").environ.get("NETVERSE_SECRET", "change-this-local-netverse-secret"),
        DATABASE=str(Path(__file__).resolve().parent / "data" / "netverse.sqlite3"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    init_db(app)
    register_routes(app)
    return app
