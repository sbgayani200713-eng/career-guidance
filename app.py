"""CareerPath Flask application entry point."""

import argparse
import logging

from flask import Flask, jsonify, render_template

from config import Config
from database.db import init_db
from routes.api import api_bp
from routes.pages import pages_bp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app() -> Flask:
    """Create and configure the CareerPath Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    @app.cli.command("init-db")
    def init_db_command() -> None:
        """Initialize MySQL schema and seed verified Indian/Telangana data."""
        init_db()
        print("CareerPath MySQL database initialized and seeded successfully.")

    @app.errorhandler(404)
    def not_found(error):
        if "/api/" in getattr(error, "description", "") or request_wants_json():
            return jsonify({"success": False, "error": "Resource not found."}), 404
        return render_template("index.html", active_page="home"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        if request_wants_json():
            return jsonify({"success": False, "error": "An unexpected server error occurred."}), 500
        return render_template("index.html", active_page="home"), 500

    return app


def request_wants_json() -> bool:
    """Return True if the active request targets an API endpoint or prefers JSON."""
    from flask import request

    return request.path.startswith("/api/") or (
        request.accept_mimetypes.best == "application/json"
    )


app = create_app()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run CareerPath server or DB setup.")
    parser.add_argument(
        "--init-db",
        action="store_true",
        help="Initialize MySQL database schema and seed verified data, then exit.",
    )
    args = parser.parse_args()

    if args.init_db:
        init_db()
        print("CareerPath MySQL database initialized and seeded successfully.")
    else:
        app.run(host="127.0.0.1", port=5000, debug=Config.DEBUG)
