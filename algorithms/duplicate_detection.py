from itertools import combinations

from algorithms.indexing import tokens


def minhash_signature(text, permutations=64):
    words = set(tokens(text))
    if not words:
        return tuple([0] * permutations)
    signature = []
    for seed in range(permutations):
        minimum = 0xFFFFFFFF
        for word in words:
            value = 2166136261 ^ (seed * 0x9E3779B1)
            for byte in word.encode("utf-8"):
                value = ((value ^ byte) * 16777619) & 0xFFFFFFFF
            minimum = min(minimum, value)
        signature.append(minimum)
    return tuple(signature)


def jaccard_similarity(left, right):
    left_set, right_set = set(tokens(left)), set(tokens(right))
    union = left_set | right_set
    return len(left_set & right_set) / len(union) if union else 1.0


def lsh_duplicate_candidates(products, bands=8, rows=8, threshold=.25):
    if bands * rows <= 0:
        raise ValueError("bands and rows must be positive")
    signatures = {
        product["id"]: minhash_signature(
            f'{product["title"]} {product["description"]}',
            bands * rows,
        )
        for product in products
    }
    buckets = {}
    for product_id, signature in signatures.items():
        for band in range(bands):
            start = band * rows
            key = (band, signature[start:start + rows])
            buckets.setdefault(key, set()).add(product_id)

    candidate_pairs = set()
    for members in buckets.values():
        candidate_pairs.update(combinations(sorted(members), 2))
    by_id = {product["id"]: product for product in products}
    pairs = []
    for first_id, second_id in candidate_pairs:
        first, second = by_id[first_id], by_id[second_id]
        similarity = jaccard_similarity(
            f'{first["title"]} {first["description"]}',
            f'{second["title"]} {second["description"]}',
        )
        if similarity >= threshold:
            pairs.append({
                "first": first,
                "second": second,
                "similarity": similarity,
                "method": f"MinHash LSH ({bands} bands × {rows} rows)",
            })
    return sorted(pairs, key=lambda pair: (-pair["similarity"], pair["first"]["id"], pair["second"]["id"]))
