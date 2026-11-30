import json
import random
from datetime import datetime, timedelta, timezone

from algorithms.vector_search import vectorize

SEED = 5206
PRODUCT_SEEDS = [
    ("NovaBook Air 14", "Featherlight laptop with a fast processor, all-day battery and a crisp display for coding on the go.", "Electronics / Computers / Laptops", 54990, 18, "💻"),
    ("ForgeBook Pro 15", "Programming laptop with 16GB memory, dedicated graphics and a comfortable keyboard.", "Electronics / Computers / Laptops", 58990, 9, "💻"),
    ("ThinkLite Developer 13", "Portable developer notebook, long battery life, quick SSD and a bright anti-glare screen.", "Electronics / Computers / Laptops", 46990, 24, "💻"),
    ("Airframe 14 Notebook", "Slim notebook computer with a responsive SSD, reliable battery and lightweight chassis.", "Electronics / Computers / Laptops", 57990, 12, "💻"),
    ("Pixel 9 Smartphone", "Fast smartphone with a vivid display, excellent camera and all-day battery life.", "Electronics / Smartphones", 42990, 22, "📱"),
    ("Orbit One Phone", "Affordable Android smartphone with a bright screen, capable camera and quick charging.", "Electronics / Smartphones", 18990, 30, "📱"),
    ("Pulse ANC Headphones", "Comfortable wireless headphones with noise cancellation and a long-lasting battery.", "Electronics / Headphones", 6990, 21, "🎧"),
    ("QuietSound Studio", "Over-ear Bluetooth headphones with clear sound, soft cushions and an adjustable fit.", "Electronics / Headphones", 4990, 17, "🎧"),
    ("Aero Laptop Stand", "Foldable aluminium laptop riser for a lighter, more ergonomic desk setup.", "Electronics / Accessories", 2499, 41, "🖥️"),
    ("TypeFlow Mechanical Keyboard", "Compact mechanical keyboard with a precise feel for long coding sessions.", "Electronics / Accessories", 4299, 16, "⌨️"),
    ("PixelPro USB-C Hub", "Portable multiport adapter with HDMI, USB and fast charging for your laptop.", "Electronics / Accessories", 2799, 0, "🔌"),
    ("GameCore Wireless Controller", "Responsive wireless controller with low-latency input for PC and console gaming.", "Electronics / Gaming", 3999, 19, "🎮"),
    ("Nebula Gaming Mouse", "Lightweight gaming mouse with precise tracking, programmable buttons and RGB lighting.", "Electronics / Gaming", 2499, 14, "🖱️"),
    ("SmartCook Air Fryer", "Compact air fryer with simple temperature controls for quick weeknight meals.", "Home / Kitchen", 6499, 13, "🍳"),
    ("Focus Desk Lamp", "Adjustable LED light with warm and cool modes for a focused home workspace.", "Home / Workspace", 1599, 14, "💡"),
    ("CloudRest Ergonomic Chair", "Supportive adjustable desk chair with breathable mesh and lumbar support.", "Home / Workspace", 12990, 5, "🪑"),
    ("Atlas Data Structures", "Illustrated guide to algorithms, data structures and complexity analysis.", "Books / Technology", 1199, 34, "📗"),
    ("Everyday Backpack 20L", "Lightweight water-resistant backpack with a padded sleeve for a 14-inch laptop.", "Sports / Outdoors", 3199, 29, "🎒"),
    ("TrailFlex Running Shoes", "Light responsive running shoes with a breathable upper for everyday training.", "Sports / Outdoors", 4999, 11, "👟"),
    ("Ceramic Travel Mug", "Double-wall insulated travel cup that keeps coffee warm on the daily commute.", "Home / Kitchen", 749, 38, "☕"),
]


def utc_now():
    return datetime.now(timezone.utc)


def seed_database(connection):
    connection.execute(
        "INSERT OR IGNORE INTO app_meta(key,value) VALUES ('catalogue_version','1')"
    )
    if connection.execute("SELECT COUNT(*) FROM products").fetchone()[0]:
        connection.commit()
        return

    rng = random.Random(SEED)
    now = utc_now()
    adjectives = ["Nova", "Everyday", "Aero", "Bright", "Smart", "Urban", "Core", "Atlas", "Swift", "Prime"]
    products = []
    for index in range(1000):
        if index < len(PRODUCT_SEEDS):
            title, description, category, price, stock, image = PRODUCT_SEEDS[index]
        else:
            base = PRODUCT_SEEDS[rng.randrange(len(PRODUCT_SEEDS))]
            model = f"{index + 1:03d}"
            title = f"{rng.choice(adjectives)} {base[0]} · Series {model}"
            description = f"{base[1]} Series {model} edition, selected for everyday reliability and practical value."
            category, base_price, image = base[2], base[3], base[5]
            price = round(base_price * rng.uniform(.72, 1.54) / 10) * 10
            stock = rng.randrange(39)
        product_id = f"MW-{index + 1:04d}"
        created_at = (now - timedelta(days=rng.randrange(1, 120))).isoformat()
        document = (title, description, category)
        products.append((
            product_id, title, description, category, price, stock, 1, image,
            created_at, created_at, json.dumps(vectorize(" ".join(document))),
        ))

    connection.executemany(
        """INSERT INTO products
           (id,title,description,category,price,stock,version,image,created_at,updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        [product[:10] for product in products],
    )
    connection.executemany(
        "INSERT INTO product_vectors(product_id,vector_json) VALUES (?,?)",
        [(product[0], product[10]) for product in products],
    )
    connection.executemany(
        """INSERT INTO product_versions
           (product_id,version,title,description,category,price,stock,changed_at,change_reason)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        [
            (row[0], 1, row[1], row[2], row[3], row[4], row[5], row[9], "Initial catalogue seed")
            for row in products
        ],
    )

    queries = [
        "lightweight laptop for programming", "wireless headphones",
        "gaming mouse", "desk lamp", "smartphone with a good camera",
        "comfortable keyboard for coding",
    ]
    events = []
    for index in range(240):
        event_type = "search" if index < 155 else rng.choice(("search", "view", "purchase"))
        occurred_at = (now - timedelta(minutes=(240 - index) * 4)).isoformat()
        user_id = f"visitor-{rng.randrange(93):03d}"
        query = rng.choice(queries) if event_type == "search" else None
        product_id = f"MW-{rng.randrange(1, 1001):04d}" if event_type != "search" else None
        latency = round(32 + rng.random() ** 3 * 360, 2)
        events.append((event_type, occurred_at, user_id, query, product_id, latency))
    connection.executemany(
        """INSERT INTO events
           (event_type,occurred_at,user_id,query,product_id,latency_ms)
           VALUES (?,?,?,?,?,?)""",
        events,
    )
    judged = [
        ("lightweight laptop for programming", ["MW-0001", "MW-0002", "MW-0003"]),
        ("wireless noise cancelling headphones", ["MW-0007", "MW-0008"]),
        ("gaming mouse", ["MW-0013"]),
    ]
    connection.executemany(
        "INSERT INTO judged_queries(query,judgments_json) VALUES (?,?)",
        [(query, json.dumps(ids)) for query, ids in judged],
    )
    connection.commit()
