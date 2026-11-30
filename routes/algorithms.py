import json
import statistics
import sys
import time
import tracemalloc
from bisect import bisect_left, bisect_right

from flask import Blueprint, current_app, jsonify, request

from algorithms.caching import LRUCache
from algorithms.distributed import verify_shard_parity
from algorithms.indexing import BloomFilter, edit_distance
from algorithms.searching import exact_price_range, linear_search
from algorithms.streaming import CountMinSketch, HyperLogLog, TDigest
from algorithms.vector_search import RandomProjectionLSH, exact_vector_search, vectorize
from database.db import get_db
from services.catalogue_service import list_products
from services.search_service import clean_tokens

algorithms = Blueprint("algorithms", __name__, url_prefix="/api/algorithms")

ALGORITHM_CATALOGUE = [
    {"name": "Linear & binary search", "status": "implemented", "time": "O(n) / O(log n)", "space": "O(1)"},
    {"name": "Range query & category trie", "status": "implemented", "time": "O(log n + k)", "space": "O(n)"},
    {"name": "Hashing & Bloom filter", "status": "implemented", "time": "O(k)", "space": "O(m) bits"},
    {"name": "Substring & edit distance", "status": "implemented", "time": "O(n + m) / O(nm)", "space": "O(n)"},
    {"name": "MinHash + LSH duplicate candidates", "status": "implemented", "time": "O(n × s)", "space": "O(n × s)"},
    {"name": "HyperLogLog & Count-Min Sketch", "status": "implemented", "time": "O(1) per event", "space": "fixed"},
    {"name": "t-digest quantiles", "status": "implemented", "time": "amortized O(log k)", "space": "O(k) centroids"},
    {"name": "TF-IDF-style BM25 + vector cosine", "status": "implemented", "time": "O(n × d)", "space": "O(n × d)"},
    {"name": "Random-projection ANN", "status": "implemented", "time": "sublinear candidates; worst O(n)", "space": "O(n × h)"},
    {"name": "HNSW", "status": "guided trace", "time": "approx. O(log n)", "space": "O(n × M)"},
    {"name": "Sliding & tumbling windows", "status": "implemented", "time": "O(1) amortized", "space": "window bounded"},
    {"name": "LRU & version-aware cache", "status": "implemented", "time": "O(1) average", "space": "bounded"},
    {"name": "Sharding & replication", "status": "simulated locally", "time": "measured per run", "space": "replicas × data"},
]


def _measure(function, repeats=5):
    samples = []
    for _ in range(repeats):
        started = time.perf_counter_ns()
        function()
        samples.append((time.perf_counter_ns() - started) / 1_000_000)
    tracemalloc.start()
    function()
    _current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "median_ms": round(statistics.median(samples), 4),
        "trials_ms": [round(sample, 4) for sample in samples],
        "peak_allocated_bytes": peak,
    }


@algorithms.get("")
def algorithm_catalogue():
    return jsonify({"algorithms": ALGORITHM_CATALOGUE})


@algorithms.get("/benchmark")
def benchmark():
    products = list_products(limit=5000)
    if not products:
        return jsonify({"error": "catalogue is empty"}), 409
    requested_query = request.args.get("q", "lightweight laptop for programming")
    target_price = 60000
    sorted_products = sorted(products, key=lambda product: (product["price"], product["id"]))
    sorted_prices = [(product["price"], product["id"]) for product in sorted_products]
    vectors = []
    for product in products:
        row = get_db().execute(
            "SELECT vector_json FROM product_vectors WHERE product_id=?",
            (product["id"],),
        ).fetchone()
        vectors.append({**product, "vector": json.loads(row["vector_json"])})

    def linear_range():
        return linear_search(products, lambda product: product["price"] <= target_price)

    def binary_range():
        start = bisect_left(sorted_prices, (0, ""))
        end = bisect_right(sorted_prices, (target_price, "\U0010ffff"))
        return sorted_products[start:end]

    def keyword_search():
        terms = set(clean_tokens(requested_query))
        return [
            product for product in products
            if terms.intersection(clean_tokens(f'{product["title"]} {product["description"]}'))
        ]

    query_vector = vectorize(requested_query)
    lsh_index = RandomProjectionLSH(vectors)
    exact_vector = lambda: exact_vector_search(query_vector, vectors, 10)
    approximate_vector = lambda: lsh_index.search(query_vector, 10)

    event_users = [
        row["user_id"] for row in get_db().execute("SELECT user_id FROM events")
    ]
    exact_unique = lambda: len(set(event_users))
    hll = HyperLogLog()
    for user_id in event_users:
        hll.add(user_id)
    exact_count = exact_unique()
    estimated_count = hll.estimate()

    cold_cache_store = LRUCache(8)
    warm_cache_store = LRUCache(8)
    warm_cache_store.set("warm", requested_query)
    cold_cache = lambda: cold_cache_store.set(f"cold-{time.perf_counter_ns()}", requested_query)
    warm_cache = lambda: warm_cache_store.get("warm")
    parity = verify_shard_parity(products, lambda product: product["price"] <= target_price, 4, "category")
    bloom = BloomFilter(len(products))
    for product in products:
        bloom.add(product["id"])
    bloom_memory = bloom.memory_bytes
    cms = CountMinSketch()
    for product in products:
        cms.add(product["category"])
    digest = TDigest(compression=100)
    latencies = [
        row["latency_ms"] for row in get_db().execute("SELECT latency_ms FROM events")
    ]
    for latency in latencies:
        digest.add(latency)
    digest_p95 = digest.quantile(.95)
    exact_p95 = sorted(latencies)[min(len(latencies) - 1, int(.95 * len(latencies)))] if latencies else 0

    results = {
        "dataset_size": len(products),
        "event_count": len(event_users),
        "seed": 5206,
        "query": requested_query,
        "range_search": {
            "linear_scan": _measure(linear_range),
            "binary_index": _measure(binary_range),
            "result_parity": len(linear_range()) == len(binary_range()),
        },
        "retrieval": {
            "keyword_scan": _measure(keyword_search),
            "exact_vector": _measure(exact_vector),
            "approximate_vector": _measure(approximate_vector),
            "ann_candidates": approximate_vector()[1],
            "ann_total": len(products),
            "exact_vs_ann_top10_overlap": len(
                {row[1]["id"] for row in exact_vector()}
                & {row[1]["id"] for row in approximate_vector()[0]}
            ),
        },
        "counting": {
            "exact_unique_visitors": exact_count,
            "hll_estimate": estimated_count,
            "absolute_error": abs(exact_count - estimated_count),
            "registers": hll.register_count,
        },
        "compact_summaries": {
            "bloom_filter_bytes": bloom_memory,
            "count_min_sketch_cells": cms.memory_cells,
            "count_min_sketch_python_bytes": sys.getsizeof(cms.table) + sum(sys.getsizeof(row) for row in cms.table),
            "tdigest_centroids": len(digest.centroids),
            "tdigest_p95": digest_p95,
            "exact_p95": exact_p95,
            "p95_absolute_error": abs((digest_p95 or 0) - exact_p95),
        },
        "cache": {
            "cold_insert": _measure(cold_cache),
            "warm_lookup": _measure(warm_cache),
        },
        "sharding": parity,
        "edit_distance_example": {
            "left": "lightweight",
            "right": "light-weight",
            "distance": edit_distance("lightweight", "light-weight"),
        },
        "measurement_note": "Wall-clock values are local Python process measurements; repeat on the same host and treat small differences as noise.",
    }
    return jsonify(results)
