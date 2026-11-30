import math
import uuid
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request

from algorithms.indexing import TrigramIndex
from database.db import get_db
from database.seed import seed_database
from services.catalogue_service import (
    CatalogueError,
    adjust_stock,
    delete_product,
    duplicate_candidates,
    get_product,
    import_products,
    list_products,
    purchase_product,
    update_product,
)

marketplace = Blueprint("marketplace", __name__, url_prefix="/api")


def _integer_arg(name, default, minimum=None, maximum=None):
    value = request.args.get(name)
    if value is None:
        return default
    try:
        result = int(value)
    except ValueError as error:
        raise ValueError(f"{name} must be an integer") from error
    if minimum is not None and result < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    if maximum is not None and result > maximum:
        raise ValueError(f"{name} must be at most {maximum}")
    return result


def _log_event(event_type, user_id, query=None, product_id=None, latency=0):
    connection = get_db()
    if product_id and connection.execute("SELECT 1 FROM products WHERE id=?", (product_id,)).fetchone() is None:
        raise CatalogueError("product not found")
    cursor = connection.execute(
        """INSERT INTO events(event_type,occurred_at,user_id,query,product_id,latency_ms)
           VALUES (?,?,?,?,?,?)""",
        (
            event_type,
            datetime.now(timezone.utc).isoformat(),
            user_id,
            query,
            product_id,
            max(0, float(latency)),
        ),
    )
    connection.commit()
    return cursor.lastrowid


@marketplace.get("/health")
def health():
    get_db().execute("SELECT 1")
    return jsonify({"status": "ok", "service": "smart-marketplace"})


@marketplace.get("/catalogue")
def catalogue():
    limit = _integer_arg("limit", 1000, 1, 5000)
    offset = _integer_arg("offset", 0, 0)
    query = request.args.get("q", "").strip()
    products = list_products(limit=limit, offset=offset, query=query)
    connection = get_db()
    total = connection.execute("SELECT COUNT(*) FROM products WHERE is_active=1").fetchone()[0]
    categories = [
        row["category"]
        for row in connection.execute("SELECT DISTINCT category FROM products WHERE is_active=1 ORDER BY category")
    ]
    version = int(connection.execute(
        "SELECT value FROM app_meta WHERE key='catalogue_version'"
    ).fetchone()["value"])
    return jsonify({"products": products, "total": total, "categories": categories, "catalogue_version": version})


@marketplace.get("/products/<product_id>")
def product_detail(product_id):
    product = get_product(product_id)
    if product is None:
        return jsonify({"error": "product not found"}), 404
    return jsonify(product)


@marketplace.get("/substring")
def substring_search():
    query = request.args.get("q", "").strip()
    if len(query) < 3:
        return jsonify({"error": "query must contain at least three characters"}), 400
    products = list_products(limit=5000)
    results = TrigramIndex(products).search(query)
    return jsonify({"query": query, "total": len(results), "products": results})


@marketplace.get("/events")
def events():
    limit = _integer_arg("limit", 12000, 1, 12000)
    rows = get_db().execute(
        """SELECT id,event_type,occurred_at,user_id,query,product_id,latency_ms
           FROM events ORDER BY occurred_at DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    return jsonify({"events": [
        {
            "id": row["id"],
            "type": row["event_type"],
            "at": row["occurred_at"],
            "userId": row["user_id"],
            "query": row["query"],
            "productId": row["product_id"],
            "latency": row["latency_ms"],
        }
        for row in reversed(rows)
    ]})


@marketplace.get("/search")
def search():
    minimum = _integer_arg("min_price", 0, 0)
    maximum = _integer_arg("max_price", 60000, 0)
    if minimum > maximum:
        return jsonify({"error": "min_price cannot exceed max_price"}), 400
    limit = _integer_arg("limit", 100, 1, 1000)
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "all").strip()
    service = current_app.extensions["search_service"]
    result = service.search(query, minimum, maximum, category, limit)
    if request.args.get("track", "true").casefold() == "true":
        user_id = request.args.get("user_id", "")[:80] or f"visitor-{uuid.uuid4().hex[:12]}"
        best_product = result["results"][0]["product"]["id"] if result["results"] else None
        _log_event("search", user_id, query or "browse all products", best_product, result["latency_ms"])
    return jsonify(result)


@marketplace.post("/events")
def create_event():
    payload = request.get_json()
    if not isinstance(payload, dict):
        return jsonify({"error": "request body must be a JSON object"}), 400
    event_type = payload.get("type")
    if event_type not in {"search", "view", "purchase"}:
        return jsonify({"error": "type must be search, view, or purchase"}), 400
    user_id = payload.get("userId")
    if not isinstance(user_id, str) or not user_id.strip() or len(user_id) > 80:
        return jsonify({"error": "userId must be non-empty text of at most 80 characters"}), 400
    query = payload.get("query")
    if query is not None and (not isinstance(query, str) or len(query) > 500):
        return jsonify({"error": "query must be text of at most 500 characters"}), 400
    product_id = payload.get("productId")
    if product_id is not None and not isinstance(product_id, str):
        return jsonify({"error": "productId must be text"}), 400
    latency = payload.get("latency", 0)
    if isinstance(latency, bool) or not isinstance(latency, (int, float)) or not math.isfinite(latency) or latency < 0:
        return jsonify({"error": "latency must be a finite non-negative number"}), 400
    event_id = _log_event(event_type, user_id.strip(), query, product_id, latency)
    return jsonify({"id": event_id, "status": "recorded"}), 201


@marketplace.patch("/products/<product_id>/stock")
def stock_update(product_id):
    payload = request.get_json()
    if not isinstance(payload, dict):
        return jsonify({"error": "request body must be a JSON object"}), 400
    delta, expected = payload.get("delta"), payload.get("expected_version")
    if isinstance(delta, bool) or not isinstance(delta, int):
        return jsonify({"error": "delta must be an integer"}), 400
    if expected is not None and (isinstance(expected, bool) or not isinstance(expected, int)):
        return jsonify({"error": "expected_version must be an integer"}), 400
    product = adjust_stock(product_id, delta, expected)
    return jsonify(product)


@marketplace.post("/products")
def create_product():
    payload = request.get_json()
    result = import_products([payload] if isinstance(payload, dict) else payload)
    if not result["added"]:
        return jsonify({"error": "a product with this title and category already exists"}), 409
    return jsonify(get_product(result["added"][0])), 201


@marketplace.put("/products/<product_id>")
def edit_product(product_id):
    return jsonify(update_product(product_id, request.get_json()))


@marketplace.delete("/products/<product_id>")
def archive_product(product_id):
    payload = request.get_json(silent=True) or {}
    expected = payload.get("expected_version")
    if expected is not None and (isinstance(expected, bool) or not isinstance(expected, int)):
        return jsonify({"error": "expected_version must be an integer"}), 400
    return jsonify(delete_product(product_id, expected))


@marketplace.post("/products/<product_id>/purchase")
def purchase(product_id):
    payload = request.get_json(silent=True) or {}
    user_id = payload.get("userId", "")
    if not isinstance(user_id, str) or not user_id.strip() or len(user_id) > 80:
        return jsonify({"error": "userId must be non-empty text of at most 80 characters"}), 400
    return jsonify(purchase_product(product_id, user_id.strip()))


@marketplace.post("/products/import")
def import_catalogue():
    payload = request.get_json()
    if isinstance(payload, dict):
        payload = payload.get("products")
    result = import_products(payload)
    return jsonify(result), 201


@marketplace.get("/duplicates")
def duplicates():
    limit = _integer_arg("limit", 30, 1, 500)
    return jsonify({"candidates": duplicate_candidates(limit)})


@marketplace.post("/duplicates/review")
def review_duplicate():
    payload = request.get_json()
    if not isinstance(payload, dict):
        return jsonify({"error": "request body must be a JSON object"}), 400
    first = payload.get("first_product_id")
    second = payload.get("second_product_id")
    status = payload.get("status")
    if not isinstance(first, str) or not isinstance(second, str) or first == second:
        return jsonify({"error": "provide two different product IDs"}), 400
    if status not in {"approved", "rejected"}:
        return jsonify({"error": "status must be approved or rejected"}), 400
    connection = get_db()
    ids = sorted((first, second))
    for product_id in ids:
        if connection.execute("SELECT 1 FROM products WHERE id=?", (product_id,)).fetchone() is None:
            return jsonify({"error": f"product {product_id} not found"}), 404
    connection.execute(
        """INSERT INTO duplicate_reviews(first_product_id,second_product_id,status,reviewed_at)
           VALUES (?,?,?,?)
           ON CONFLICT(first_product_id,second_product_id)
           DO UPDATE SET status=excluded.status,reviewed_at=excluded.reviewed_at""",
        (*ids, status, datetime.now(timezone.utc).isoformat()),
    )
    connection.commit()
    return jsonify({"first_product_id": ids[0], "second_product_id": ids[1], "status": status})


@marketplace.post("/reset")
def reset_demo_data():
    connection = get_db()
    current_version = int(connection.execute(
        "SELECT value FROM app_meta WHERE key='catalogue_version'"
    ).fetchone()["value"])
    connection.execute("DELETE FROM duplicate_reviews")
    connection.execute("DELETE FROM judged_queries")
    connection.execute("DELETE FROM events")
    connection.execute("DELETE FROM product_vectors")
    connection.execute("DELETE FROM product_versions")
    connection.execute("DELETE FROM products")
    connection.execute(
        "UPDATE app_meta SET value=? WHERE key='catalogue_version'",
        (str(current_version + 1),),
    )
    seed_database(connection)
    return jsonify({"status": "reset", "catalogue_version": current_version + 1})
