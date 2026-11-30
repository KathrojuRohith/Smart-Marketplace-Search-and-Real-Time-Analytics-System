import json
import math
import re
import time
from bisect import bisect_left, bisect_right
from collections import Counter

from algorithms.caching import VersionAwareCache
from algorithms.indexing import BloomFilter, tokens
from algorithms.searching import CategoryTrie
from algorithms.vector_search import cosine_similarity, vectorize
from database.db import get_db

STOP_WORDS = {"a", "an", "and", "for", "in", "of", "on", "the", "to", "with", "your"}
SYNONYMS = {
    "lightweight": ("light", "portable", "slim", "featherlight"),
    "laptop": ("notebook", "computer", "pc"),
    "programming": ("coding", "developer", "software", "code"),
    "headphones": ("headset", "earphones", "audio"),
    "shoes": ("sneakers", "trainers", "footwear"),
    "backpack": ("daypack", "rucksack", "bag"),
}


def clean_tokens(text):
    return [word for word in tokens(text) if word not in STOP_WORDS]


def product_from_row(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "category": row["category"],
        "price": row["price"],
        "stock": row["stock"],
        "version": row["version"],
        "image": row["image"],
        "emoji": row["image"],
        "tone": "blue",
        "updatedAt": row["updated_at"],
    }


class SearchService:
    def __init__(self):
        self.cache = VersionAwareCache(capacity=64)
        self._version = None

    def _snapshot(self):
        connection = get_db()
        version = int(connection.execute(
            "SELECT value FROM app_meta WHERE key='catalogue_version'"
        ).fetchone()["value"])
        if self._version == version:
            return self._products, self._by_id, self._document_frequency, self._average_length, self._trie, self._bloom

        rows = connection.execute(
            """SELECT p.*, v.vector_json FROM products p
               JOIN product_vectors v ON v.product_id=p.id
               WHERE p.is_active=1
               ORDER BY p.id"""
        ).fetchall()
        products = []
        by_id = {}
        document_frequency = Counter()
        total_length = 0
        trie = CategoryTrie()
        bloom = BloomFilter(max(1, len(rows)))
        for row in rows:
            product = product_from_row(row)
            product["vector"] = json.loads(row["vector_json"])
            product["terms"] = clean_tokens(f'{product["title"]} {product["description"]} {product["category"]}')
            product["term_counts"] = Counter(product["terms"])
            products.append(product)
            by_id[product["id"]] = product
            document_frequency.update(set(product["terms"]))
            total_length += len(product["terms"])
            trie.add(product["category"], product["id"])
            bloom.add(product["id"])
        self._version = version
        self._products = products
        self._by_id = by_id
        self._document_frequency = document_frequency
        self._average_length = total_length / max(1, len(products))
        self._price_index = sorted((product["price"], product["id"]) for product in products)
        self._trie = trie
        self._bloom = bloom
        return products, by_id, document_frequency, self._average_length, trie, bloom

    def catalogue(self):
        products, _by_id, _df, _average, _trie, _bloom = self._snapshot()
        return products, self._version

    def search(self, query="", minimum=0, maximum=None, category="all", limit=100):
        started = time.perf_counter()
        query = query.strip()
        max_price = math.inf if maximum is None else maximum
        self._snapshot()
        version = self._version
        key = (query.casefold(), minimum, max_price, category, limit)
        cached = self.cache.get(version, key)
        if cached is not None:
            return {**cached, "latency_ms": (time.perf_counter() - started) * 1000, "cached": True}

        products, by_id, document_frequency, average_length, trie, bloom = self._snapshot()
        price_start = bisect_left(self._price_index, (minimum, ""))
        price_end = bisect_right(self._price_index, (max_price, "\U0010ffff"))
        eligible_ids = {product_id for _price, product_id in self._price_index[price_start:price_end]}
        if category and category.casefold() != "all":
            eligible_ids.intersection_update(trie.descendants(category))

        original_terms = clean_tokens(query)
        query_terms = set(original_terms)
        for term in original_terms:
            for synonym in SYNONYMS.get(term, ()):
                query_terms.update(clean_tokens(synonym))
        query_vector = vectorize(query)
        laptop_intent = any(term in {"laptop", "notebook", "computer", "pc"} for term in original_terms)
        programming_intent = any(term in {"programming", "coding", "developer", "software", "code"} for term in original_terms)
        ranked = []
        corpus_size = max(1, len(products))
        for product_id in eligible_ids:
            if product_id not in bloom:
                continue
            product = by_id[product_id]
            counts = product["term_counts"]
            length_norm = max(.25, .25 + .75 * len(product["terms"]) / max(1, average_length))
            lexical = 0.0
            for term in query_terms:
                frequency = counts.get(term, 0)
                if frequency:
                    doc_frequency = document_frequency.get(term, 0)
                    inverse_frequency = math.log(1 + (corpus_size - doc_frequency + .5) / (doc_frequency + .5))
                    lexical += inverse_frequency * (frequency * 2.2) / (frequency + 1.2 * length_norm)

            title_terms = set(clean_tokens(product["title"]))
            text_terms = set(product["terms"])
            coverage = (
                sum(
                    term in text_terms or any(syn in text_terms for syn in SYNONYMS.get(term, ()))
                    for term in original_terms
                ) / len(original_terms)
                if original_terms else 0
            )
            category_match = "laptops" in product["category"].casefold()
            programming_match = bool(re.search(
                r"\b(programming|coding|developer|software|code)\b",
                f'{product["title"]} {product["description"]}',
                re.IGNORECASE,
            ))
            if original_terms and lexical <= 0:
                continue
            if laptop_intent and not category_match and "laptop" not in title_terms:
                continue
            if programming_intent and not programming_match:
                continue
            semantic = cosine_similarity(query_vector, product["vector"])
            title_boost = min(.18, sum(term in title_terms for term in query_terms) * .06)
            intent_boost = (.22 if laptop_intent and category_match else 0) + (
                .12 if programming_intent and programming_match else 0
            )
            score = (
                .38 * lexical / (lexical + 4)
                + .10 * semantic
                + .20 * coverage
                + .55 * intent_boost
                + .45 * title_boost
                if original_terms else 0
            )
            ranked.append({
                "product": {key: value for key, value in product.items() if key not in {"vector", "terms", "term_counts"}},
                "score": score,
                "lexical_score": lexical,
                "vector_score": semantic,
            })

        ranked.sort(key=lambda result: (-result["score"], result["product"]["price"], result["product"]["id"]))
        result = {
            "results": ranked[:limit],
            "total": len(ranked),
            "catalogue_version": version,
            "latency_ms": (time.perf_counter() - started) * 1000,
            "cached": False,
        }
        self.cache.set(version, key, result)
        return result

