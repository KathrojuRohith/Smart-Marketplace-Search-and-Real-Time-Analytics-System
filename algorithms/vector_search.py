import math
import random

from algorithms.indexing import token_hash, tokens

VECTOR_DIMENSIONS = 96


def vectorize(text, dimensions=VECTOR_DIMENSIONS):
    vector = [0.0] * dimensions
    for token in tokens(text):
        hashed = token_hash(token)
        index = hashed % dimensions
        sign = 1.0 if hashed & 1 else -1.0
        vector[index] += sign
    return vector


def cosine_similarity(left, right):
    if len(left) != len(right):
        raise ValueError("vectors must have the same dimensions")
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    return dot / (left_norm * right_norm) if left_norm and right_norm else 0.0


def exact_vector_search(query_vector, products, limit=10):
    ranked = (
        (cosine_similarity(query_vector, product["vector"]), product)
        for product in products
    )
    return sorted(ranked, key=lambda row: (-row[0], row[1]["id"]))[:limit]


class RandomProjectionLSH:
    """Approximate nearest-neighbour index using deterministic random hyperplanes."""

    def __init__(self, products, dimensions=VECTOR_DIMENSIONS, planes=16, seed=5206):
        rng = random.Random(seed)
        self.planes = [
            [rng.gauss(0, 1) for _ in range(dimensions)]
            for _ in range(planes)
        ]
        self.products = {product["id"]: product for product in products}
        self.buckets = {}
        for product in products:
            signature = self._signature(product["vector"])
            self.buckets.setdefault(signature, set()).add(product["id"])

    def _signature(self, vector):
        signature = 0
        for index, plane in enumerate(self.planes):
            if sum(value * weight for value, weight in zip(vector, plane)) >= 0:
                signature |= 1 << index
        return signature

    def search(self, query_vector, limit=10):
        signature = self._signature(query_vector)
        candidate_ids = set(self.buckets.get(signature, ()))
        for bit in range(len(self.planes)):
            candidate_ids.update(self.buckets.get(signature ^ (1 << bit), ()))
        if not candidate_ids and self.buckets:
            nearest_signature = min(
                self.buckets,
                key=lambda candidate: ((signature ^ candidate).bit_count(), candidate),
            )
            candidate_ids.update(self.buckets[nearest_signature])
        candidates = [self.products[product_id] for product_id in candidate_ids]
        ranked = exact_vector_search(query_vector, candidates, limit)
        return ranked, len(candidate_ids)
