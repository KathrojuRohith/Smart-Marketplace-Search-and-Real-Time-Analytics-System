# Smart Marketplace Search and Real-Time Analytics System

Local Flask + SQLite application for the Algorithm Engineering for Data Systems project (26CS5206E, 2026–2027 Even Semester). It combines a customer marketplace, catalogue management, algorithm demonstrations, and analytics over synthetic events.

## Run on Windows

Requires Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). SQLite initializes automatically at `instance/marketplace.sqlite3` with a deterministic 1,000-product catalogue, fixed text vectors, judged example queries, and seeded anonymous events. Use the sidebar reset button to recreate the sample dataset. The SQLite database is local and is not included in source control.

Run tests with:

```powershell
python -m unittest discover -v
```

## What is implemented

- **Marketplace:** natural-language query expansion, BM25-style lexical ranking, deterministic hashed vectors and cosine similarity, intent/coverage reranking, binary-searched price ranges, category-path trie filtering, and a separate price ceiling.
- **Catalogue API:** paginated/filterable products, validated JSON import, stock changes with optimistic version checks, product version history, product edits/archival, and transactional simulated purchases.
- **Duplicate review:** MinHash/LSH candidate generation, exact Jaccard verification, title edit distance, and persisted approve/reject decisions.
- **Analytics:** SQLite-backed search/view/purchase events, windowed counts, exact and HyperLogLog unique visitors, Count-Min Sketch top-query estimates, t-digest latency estimates compared with exact percentiles, category/product activity, and 5-minute chart buckets.
- **Algorithm modules:** linear and binary/range search, category trie, Bloom filter, trigram substring index, edit distance, MinHash+LSH, fixed-vector search, random-projection ANN, HyperLogLog, Count-Min Sketch, sliding/tumbling windows, t-digest, LRU/version-aware caches, and local shard/replica experiments.
- **Measured comparisons:** `/api/algorithms/benchmark` reports repeatable local timings, peak allocations, result parity, ANN overlap, and approximation error for the current host and seeded data. Treat small timing differences as noise.

HNSW is a guided trace, not an implemented index. Random-projection LSH is the implemented approximate nearest-neighbour method. Product images are local category illustrations/emoji, and all catalogue/event records are generated; there are no external APIs or real customer data.

## Useful API routes

| Route | Purpose |
| --- | --- |
| `GET /api/health` | Service status |
| `GET /api/catalogue?limit=1000&offset=0` | Products, categories, catalogue version |
| `GET /api/search?q=...&max_price=60000` | Filtered hybrid search; records a search event by default |
| `GET /api/products/<id>` | Product and version history |
| `POST /api/products/import` | Validate and import a JSON product array |
| `PATCH /api/products/<id>/stock` | Inventory update with optional `expected_version` |
| `GET /api/events?limit=12000` | Recent event history |
| `GET /api/analytics?window_minutes=60` | Windowed analytics and approximate summaries |
| `GET /api/duplicates` | LSH duplicate candidates |
| `POST /api/duplicates/review` | Persist a duplicate review decision |
| `GET /api/algorithms/benchmark` | Run local algorithm comparisons |

The browser UI falls back to its local sample mode when opened directly from a file. Run the Flask app for SQLite persistence and API-backed search, catalogue writes, and event recording.
