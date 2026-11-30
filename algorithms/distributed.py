from collections import defaultdict

from algorithms.indexing import token_hash


def shard_products(products, shard_count=4, partition_by="id"):
    if shard_count <= 0:
        raise ValueError("shard_count must be positive")
    if partition_by not in {"id", "category"}:
        raise ValueError("partition_by must be 'id' or 'category'")
    shards = [[] for _ in range(shard_count)]
    categories = {
        category: index % shard_count
        for index, category in enumerate(sorted({product["category"] for product in products}))
    }
    for product in products:
        bucket = categories[product["category"]] if partition_by == "category" else token_hash(product["id"]) % shard_count
        shards[bucket].append(product)
    return shards


def replicated_write(product_id, value, replica_count=2):
    if replica_count < 1:
        raise ValueError("replica_count must be at least one")
    replicas = [dict() for _ in range(replica_count)]
    for replica in replicas:
        replica[product_id] = value
    return replicas


def verify_shard_parity(products, predicate, shard_count=4, partition_by="id"):
    exact = sorted(product["id"] for product in products if predicate(product))
    shards = shard_products(products, shard_count, partition_by)
    partitioned = sorted(
        product["id"]
        for shard in shards
        for product in shard
        if predicate(product)
    )
    return {
        "matches": exact == partitioned,
        "exact_count": len(exact),
        "shard_count": shard_count,
        "shard_sizes": [len(shard) for shard in shards],
    }
