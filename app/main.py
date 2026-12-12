"""Minimal Flask API used as the scan target of the DevSecOps pipeline.

The app is intentionally small: the point of this repository is the pipeline,
not the business logic. It still follows secure defaults (input validation,
security headers, JSON-only errors, no debug mode).
"""

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

MAX_NAME_LENGTH = 100

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cache-Control": "no-store",
}


def create_app() -> Flask:
    app = Flask(__name__)
    items: dict[int, dict] = {1: {"id": 1, "name": "example"}}

    @app.after_request
    def set_security_headers(response):
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        return jsonify(error=error.name), error.code

    @app.get("/")
    def index():
        return jsonify(service="secure-cicd-demo", docs="/api/v1/items")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/api/v1/items")
    def list_items():
        return jsonify(items=list(items.values()))

    @app.get("/api/v1/items/<int:item_id>")
    def get_item(item_id: int):
        item = items.get(item_id)
        if item is None:
            return jsonify(error="Not Found"), 404
        return jsonify(item)

    @app.post("/api/v1/items")
    def create_item():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Body must be a JSON object"), 400

        name = payload.get("name")
        if not isinstance(name, str) or not name.strip():
            return jsonify(error="'name' must be a non-empty string"), 400
        if len(name) > MAX_NAME_LENGTH:
            return jsonify(error=f"'name' must be at most {MAX_NAME_LENGTH} characters"), 400

        item_id = max(items, default=0) + 1
        items[item_id] = {"id": item_id, "name": name.strip()}
        return jsonify(items[item_id]), 201

    return app
