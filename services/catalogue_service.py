import json
import math
import sqlite3
from datetime import datetime, timezone

from algorithms.duplicate_detection import lsh_duplicate_candidates
from algorithms.indexing import edit_distance
from algorithms.vector_search import vectorize
from database.db import get_db
from services.search_service import product_from_row


class CatalogueError(ValueError):
    pass


def current_version(connection=None):
    connection = connection or get_db()
    return int(connection.execute(
        "SELECT value FROM app_meta WHERE key='catalogue_version'"
    ).fetchone()["value"])


def bump_catalogue_version(connection):
    connection.execute(
        "UPDATE app_meta SET value=CAST(value AS INTEGER)+1 WHERE key='catalogue_version'"
    )


def list_products(limit=1000, offset=0, query=""):
    connection = get_db()
    if query:
        pattern = f"%{query.strip()}%"
        rows = connection.execute(
            """SELECT * FROM products
               WHERE is_active=1 AND (title LIKE ? OR category LIKE ? OR id LIKE ?)
               ORDER BY id LIMIT ? OFFSET ?""",
            (pattern, pattern, pattern, limit, offset),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT * FROM products WHERE is_active=1 ORDER BY id LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return [product_from_row(row) for row in rows]


def get_product(product_id):
    connection = get_db()
    row = connection.execute("SELECT * FROM products WHERE id=? AND is_active=1", (product_id,)).fetchone()
    if row is None:
        return None
    product = product_from_row(row)
    product["versions"] = [
        dict(version)
        for version in connection.execute(
            """SELECT version,title,description,category,price,stock,changed_at,change_reason
               FROM product_versions WHERE product_id=? ORDER BY version DESC""",
            (product_id,),
        ).fetchall()
    ]
    return product


def adjust_stock(product_id, delta, expected_version=None):
    if not isinstance(delta, int) or delta == 0:
        raise CatalogueError("stock delta must be a non-zero integer")
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
        if row is None:
            raise CatalogueError("product not found")
        if expected_version is not None and row["version"] != expected_version:
            raise CatalogueError("version conflict; refresh and retry")
        next_stock = row["stock"] + delta
        if next_stock < 0:
            raise CatalogueError("stock cannot be negative")
        next_version = row["version"] + 1
        changed_at = datetime.now(timezone.utc).isoformat()
        connection.execute(
            "UPDATE products SET stock=?,version=?,updated_at=? WHERE id=?",
            (next_stock, next_version, changed_at, product_id),
        )
        connection.execute(
            """INSERT INTO product_versions
               (product_id,version,title,description,category,price,stock,changed_at,change_reason)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (product_id, next_version, row["title"], row["description"], row["category"], row["price"], next_stock, changed_at, "Inventory adjustment"),
        )
        bump_catalogue_version(connection)
        connection.commit()
        return get_product(product_id)
    except (CatalogueError, sqlite3.Error):
        connection.rollback()
        raise


def update_product(product_id, payload):
    if not isinstance(payload, dict):
        raise CatalogueError("request body must be a product object")
    expected_version = payload.get("expected_version")
    if expected_version is not None and (
        isinstance(expected_version, bool) or not isinstance(expected_version, int)
    ):
        raise CatalogueError("expected_version must be an integer")
    item = validate_import([payload])[0]
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT * FROM products WHERE id=? AND is_active=1",
            (product_id,),
        ).fetchone()
        if row is None:
            raise CatalogueError("product not found")
        if expected_version is not None and row["version"] != expected_version:
            raise CatalogueError("version conflict; refresh and retry")
        next_version = row["version"] + 1
        changed_at = datetime.now(timezone.utc).isoformat()
        connection.execute(
            """UPDATE products SET title=?,description=?,category=?,price=?,stock=?,
               image=?,version=?,updated_at=? WHERE id=?""",
            (
                item["title"], item["description"], item["category"], item["price"],
                item["stock"], item["image"], next_version, changed_at, product_id,
            ),
        )
        connection.execute(
            """INSERT INTO product_versions
               (product_id,version,title,description,category,price,stock,changed_at,change_reason)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                product_id, next_version, item["title"], item["description"], item["category"],
                item["price"], item["stock"], changed_at, "Catalogue edit",
            ),
        )
        connection.execute(
            "UPDATE product_vectors SET vector_json=? WHERE product_id=?",
            (json.dumps(vectorize(f'{item["title"]} {item["description"]} {item["category"]}')), product_id),
        )
        bump_catalogue_version(connection)
        connection.commit()
        return get_product(product_id)
    except (CatalogueError, sqlite3.Error):
        connection.rollback()
        raise


def delete_product(product_id, expected_version=None):
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT * FROM products WHERE id=? AND is_active=1",
            (product_id,),
        ).fetchone()
        if row is None:
            raise CatalogueError("product not found")
        if expected_version is not None and row["version"] != expected_version:
            raise CatalogueError("version conflict; refresh and retry")
        next_version = row["version"] + 1
        changed_at = datetime.now(timezone.utc).isoformat()
        connection.execute(
            "UPDATE products SET is_active=0,version=?,updated_at=? WHERE id=?",
            (next_version, changed_at, product_id),
        )
        connection.execute(
            """INSERT INTO product_versions
               (product_id,version,title,description,category,price,stock,changed_at,change_reason)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                product_id, next_version, row["title"], row["description"], row["category"],
                row["price"], row["stock"], changed_at, "Product archived",
            ),
        )
        bump_catalogue_version(connection)
        connection.commit()
        return {"id": product_id, "version": next_version, "archived": True}
    except (CatalogueError, sqlite3.Error):
        connection.rollback()
        raise


def purchase_product(product_id, user_id):
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT * FROM products WHERE id=? AND is_active=1",
            (product_id,),
        ).fetchone()
        if row is None:
            raise CatalogueError("product not found")
        if row["stock"] < 1:
            raise CatalogueError("product is out of stock")
        next_version = row["version"] + 1
        next_stock = row["stock"] - 1
        changed_at = datetime.now(timezone.utc).isoformat()
        connection.execute(
            "UPDATE products SET stock=?,version=?,updated_at=? WHERE id=?",
            (next_stock, next_version, changed_at, product_id),
        )
        connection.execute(
            """INSERT INTO product_versions
               (product_id,version,title,description,category,price,stock,changed_at,change_reason)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                product_id, next_version, row["title"], row["description"], row["category"],
                row["price"], next_stock, changed_at, "Purchase",
            ),
        )
        connection.execute(
            """INSERT INTO events(event_type,occurred_at,user_id,product_id,latency_ms)
               VALUES ('purchase',?,?,?,0)""",
            (changed_at, user_id, product_id),
        )
        bump_catalogue_version(connection)
        connection.commit()
        return get_product(product_id)
    except (CatalogueError, sqlite3.Error):
        connection.rollback()
        raise


def validate_import(items):
    if not isinstance(items, list) or not items:
        raise CatalogueError("provide a non-empty JSON array of products")
    if len(items) > 5000:
        raise CatalogueError("imports are limited to 5,000 products per request")
    validated = []
    required = ("title", "description", "category", "price", "stock")
    for row_number, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise CatalogueError(f"row {row_number} must be a product object")
        missing = [field for field in required if field not in item or item[field] is None or item[field] == ""]
        if missing:
            raise CatalogueError(f"row {row_number} is missing: {', '.join(missing)}")
        if not all(isinstance(item[field], str) and item[field].strip() for field in ("title", "description", "category")):
            raise CatalogueError(f"row {row_number} title, description and category must be non-empty text")
        if isinstance(item["price"], bool) or isinstance(item["stock"], bool):
            raise CatalogueError(f"row {row_number} price and stock must be numbers")
        try:
            price, stock = float(item["price"]), int(item["stock"])
        except (TypeError, ValueError) as error:
            raise CatalogueError(f"row {row_number} has invalid price or stock") from error
        if not math.isfinite(price) or price < 0 or not price.is_integer() or stock < 0 or str(item["stock"]).strip() != str(stock):
            raise CatalogueError(f"row {row_number} price must be a non-negative integer and stock a non-negative integer")
        validated.append({
            "title": item["title"].strip(),
            "description": item["description"].strip(),
            "category": item["category"].strip(),
            "price": int(price),
            "stock": stock,
            "image": str(item.get("image", item.get("emoji", "📦")))[:200],
        })
    return validated


def import_products(items):
    validated = validate_import(items)
    connection = get_db()
    now = datetime.now(timezone.utc).isoformat()
    added, skipped = [], []
    try:
        connection.execute("BEGIN IMMEDIATE")
        existing = {
            (row["title"].casefold(), row["category"].casefold())
            for row in connection.execute("SELECT title,category FROM products")
        }
        next_id = connection.execute(
            "SELECT COALESCE(MAX(CAST(SUBSTR(id,4) AS INTEGER)),0)+1 FROM products"
        ).fetchone()[0]
        for item in validated:
            duplicate_key = (item["title"].casefold(), item["category"].casefold())
            if duplicate_key in existing:
                skipped.append(item["title"])
                continue
            existing.add(duplicate_key)
            product_id = f"MW-{next_id:04d}"
            next_id += 1
            connection.execute(
                """INSERT INTO products
                   (id,title,description,category,price,stock,version,image,created_at,updated_at)
                   VALUES (?,?,?,?,?,?,1,?,?,?)""",
                (product_id, item["title"], item["description"], item["category"], item["price"], item["stock"], item["image"], now, now),
            )
            connection.execute(
                """INSERT INTO product_versions
                   (product_id,version,title,description,category,price,stock,changed_at,change_reason)
                   VALUES (?,1,?,?,?,?,?,?,?)""",
                (product_id, item["title"], item["description"], item["category"], item["price"], item["stock"], now, "Catalogue import"),
            )
            connection.execute(
                "INSERT INTO product_vectors(product_id,vector_json) VALUES (?,?)",
                (product_id, json.dumps(vectorize(f'{item["title"]} {item["description"]} {item["category"]}'))),
            )
            added.append(product_id)
        if added:
            bump_catalogue_version(connection)
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise
    return {"added": added, "skipped": skipped, "catalogue_version": current_version(connection)}


def duplicate_candidates(limit=30):
    products = list_products(limit=5000)
    pairs = lsh_duplicate_candidates(products, threshold=.22)
    connection = get_db()
    reviews = {
        (row["first_product_id"], row["second_product_id"]): row["status"]
        for row in connection.execute("SELECT first_product_id,second_product_id,status FROM duplicate_reviews")
    }
    results = []
    for pair in pairs[:limit]:
        first_id, second_id = sorted((pair["first"]["id"], pair["second"]["id"]))
        results.append({
            "first": pair["first"],
            "second": pair["second"],
            "similarity": pair["similarity"],
            "method": pair["method"],
            "edit_distance": edit_distance(pair["first"]["title"].casefold(), pair["second"]["title"].casefold()),
            "review_status": reviews.get((first_id, second_id), "pending"),
        })
    return results
