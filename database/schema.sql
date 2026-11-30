CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    price INTEGER NOT NULL CHECK (price >= 0),
    stock INTEGER NOT NULL CHECK (stock >= 0),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0),
    image TEXT NOT NULL DEFAULT '📦',
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_products_price ON products(price, id);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category, id);
CREATE INDEX IF NOT EXISTS idx_products_title ON products(title COLLATE NOCASE);

CREATE TABLE IF NOT EXISTS product_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id TEXT NOT NULL REFERENCES products(id),
    version INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    price INTEGER NOT NULL,
    stock INTEGER NOT NULL,
    changed_at TEXT NOT NULL,
    change_reason TEXT NOT NULL,
    UNIQUE(product_id, version)
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL CHECK (event_type IN ('search', 'view', 'purchase')),
    occurred_at TEXT NOT NULL,
    user_id TEXT NOT NULL,
    query TEXT,
    product_id TEXT REFERENCES products(id),
    latency_ms REAL NOT NULL DEFAULT 0 CHECK (latency_ms >= 0)
);

CREATE INDEX IF NOT EXISTS idx_events_occurred_at ON events(occurred_at);
CREATE INDEX IF NOT EXISTS idx_events_type_time ON events(event_type, occurred_at);
CREATE INDEX IF NOT EXISTS idx_events_user_time ON events(user_id, occurred_at);

CREATE TABLE IF NOT EXISTS product_vectors (
    product_id TEXT PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
    vector_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS judged_queries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query TEXT NOT NULL UNIQUE,
    judgments_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS duplicate_reviews (
    first_product_id TEXT NOT NULL REFERENCES products(id),
    second_product_id TEXT NOT NULL REFERENCES products(id),
    status TEXT NOT NULL CHECK (status IN ('approved','rejected')),
    reviewed_at TEXT NOT NULL,
    PRIMARY KEY(first_product_id, second_product_id)
);

CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
