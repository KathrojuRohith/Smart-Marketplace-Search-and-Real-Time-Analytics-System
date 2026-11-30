import logging
import sqlite3
from pathlib import Path

from flask import Flask, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException, NotFound

from config import BASE_DIR, Config
from database.db import close_db, initialize_database
from routes.algorithms import algorithms
from routes.analytics import analytics
from routes.marketplace import marketplace
from services.catalogue_service import CatalogueError
from services.search_service import SearchService


def create_app(test_config=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    app.json.sort_keys = False

    initialize_database(app.config["DATABASE"])
    app.extensions["search_service"] = SearchService()
    app.teardown_appcontext(close_db)
    app.register_blueprint(marketplace)
    app.register_blueprint(analytics)
    app.register_blueprint(algorithms)

    @app.get("/")
    def index():
        return send_from_directory(BASE_DIR, "index.html")

    @app.get("/app.js")
    def frontend_javascript():
        return send_from_directory(BASE_DIR, "app.js")

    @app.get("/styles.css")
    def frontend_styles():
        return send_from_directory(BASE_DIR, "styles.css")

    @app.errorhandler(CatalogueError)
    def handle_catalogue_error(error):
        status = 404 if str(error) == "product not found" else 409 if "version conflict" in str(error) else 400
        return jsonify({"error": str(error)}), status

    @app.errorhandler(ValueError)
    def handle_value_error(error):
        return jsonify({"error": str(error)}), 400

    @app.errorhandler(sqlite3.Error)
    def handle_database_error(error):
        app.logger.exception("Marketplace database operation failed", exc_info=error)
        return jsonify({"error": "database operation failed"}), 500

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unhandled marketplace error")
        return jsonify({"error": "internal server error"}), 500

    return app


app = create_app()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host="127.0.0.1", port=5000, debug=False)
