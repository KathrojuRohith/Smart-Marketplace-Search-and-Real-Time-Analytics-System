import math
from collections import Counter
from datetime import datetime, timedelta, timezone

from algorithms.streaming import CountMinSketch, HyperLogLog, TDigest
from database.db import get_db


def _percentile(values, fraction):
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1)]


def _event_dict(row):
    return {
        "id": row["id"],
        "type": row["event_type"],
        "at": row["occurred_at"],
        "userId": row["user_id"],
        "query": row["query"],
        "productId": row["product_id"],
        "latency": row["latency_ms"],
    }


def analytics_summary(window_minutes=60):
    if not 1 <= window_minutes <= 60 * 24 * 30:
        raise ValueError("window must be between 1 minute and 30 days")
    connection = get_db()
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(minutes=window_minutes)).isoformat()
    rows = connection.execute(
        """SELECT e.*, p.title AS product_title, p.category AS product_category
           FROM events e LEFT JOIN products p ON p.id=e.product_id
           WHERE e.occurred_at >= ? ORDER BY e.occurred_at""",
        (cutoff,),
    ).fetchall()
    counts = Counter(row["event_type"] for row in rows)
    users = HyperLogLog()
    cms = CountMinSketch(width=512, depth=5)
    exact_queries = Counter()
    latency_values = []
    digest = TDigest(compression=100)
    products = Counter()
    categories = Counter()
    chart = {}
    for row in rows:
        users.add(row["user_id"])
        latency = float(row["latency_ms"])
        latency_values.append(latency)
        digest.add(latency)
        if row["event_type"] == "search" and row["query"]:
            exact_queries[row["query"]] += 1
            cms.add(row["query"])
        if row["product_id"] and row["product_title"]:
            products[row["product_title"]] += 1
            categories[row["product_category"]] += 1
        occurred = datetime.fromisoformat(row["occurred_at"]).timestamp()
        bucket = int(occurred // 300) * 300
        bucket_data = chart.setdefault(bucket, {"searches": 0, "views": 0, "purchases": 0})
        bucket_data[{"search": "searches", "view": "views", "purchase": "purchases"}[row["event_type"]]] += 1

    top_queries = [
        {"query": query, "count": cms.estimate(query)}
        for query, _count in exact_queries.most_common(5)
    ]
    recent = [_event_dict(row) for row in reversed(rows[-8:])]
    latencies = {
        "average": round(sum(latency_values) / len(latency_values), 2) if latency_values else 0,
        "p50": round(_percentile(latency_values, .50), 2),
        "p90": round(_percentile(latency_values, .90), 2),
        "p95": round(_percentile(latency_values, .95), 2),
        "p99": round(_percentile(latency_values, .99), 2),
        "tdigest_p95": round(digest.quantile(.95) or 0, 2),
    }
    return {
        "window_minutes": window_minutes,
        "total_events": len(rows),
        "searches": counts["search"],
        "views": counts["view"],
        "purchases": counts["purchase"],
        "unique_visitors": {
            "approximate": users.estimate(),
            "exact": len({row["user_id"] for row in rows}),
            "registers": users.register_count,
        },
        "latency_ms": latencies,
        "top_searches": top_queries,
        "most_interacted_products": [
            {"title": title, "events": count} for title, count in products.most_common(5)
        ],
        "trending_categories": [
            {"category": category, "events": count} for category, count in categories.most_common(5)
        ],
        "chart": [
            {"timestamp": datetime.fromtimestamp(bucket, timezone.utc).isoformat(), **values}
            for bucket, values in sorted(chart.items())
        ],
        "recent_events": recent,
    }
