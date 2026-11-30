import unittest

from algorithms.caching import LRUCache, VersionAwareCache
from algorithms.distributed import verify_shard_parity
from algorithms.duplicate_detection import lsh_duplicate_candidates
from algorithms.indexing import BloomFilter, TrigramIndex, edit_distance
from algorithms.searching import CategoryTrie, exact_price_range, linear_search
from algorithms.streaming import CountMinSketch, HyperLogLog, SlidingWindow, TDigest, tumbling_windows
from algorithms.vector_search import RandomProjectionLSH, cosine_similarity, exact_vector_search, vectorize


class SearchAlgorithmTests(unittest.TestCase):
    def setUp(self):
        self.products = [
            {"id": "p1", "title": "Laptop alpha", "description": "Light coding notebook", "category": "Electronics / Laptops", "price": 50000},
            {"id": "p2", "title": "Phone beta", "description": "Bright camera", "category": "Electronics / Phones", "price": 10000},
            {"id": "p3", "title": "Laptop gamma", "description": "Portable coding system", "category": "Electronics / Laptops", "price": 60000},
        ]

    def test_exact_price_range_is_inclusive_and_matches_linear_scan(self):
        actual = exact_price_range(self.products, 10000, 50000)
        expected = linear_search(self.products, lambda product: 10000 <= product["price"] <= 50000)
        self.assertEqual({product["id"] for product in actual}, {product["id"] for product in expected})

    def test_category_trie_includes_descendants(self):
        trie = CategoryTrie()
        for product in self.products:
            trie.add(product["category"], product["id"])
        self.assertEqual(trie.descendants("Electronics"), {"p1", "p2", "p3"})
        self.assertEqual(trie.descendants("Electronics / Laptops"), {"p1", "p3"})

    def test_bloom_filter_has_no_false_negatives_for_inserted_ids(self):
        bloom = BloomFilter(100)
        for index in range(100):
            bloom.add(f"id-{index}")
        self.assertTrue(all(f"id-{index}" in bloom for index in range(100)))

    def test_trigram_index_verifies_substrings_inside_words(self):
        index = TrigramIndex(self.products)
        self.assertEqual([product["id"] for product in index.search("top al")], ["p1"])
        self.assertEqual(index.search("missing"), [])

    def test_edit_distance(self):
        self.assertEqual(edit_distance("lightweight", "light-weight"), 1)

    def test_duplicate_lsh_returns_similar_records(self):
        products = [
            {"id": "p1", "title": "Aero laptop stand", "description": "Foldable aluminium laptop riser"},
            {"id": "p2", "title": "Aero laptop riser", "description": "Foldable aluminium stand for laptop"},
            {"id": "p3", "title": "Trail running shoes", "description": "Breathable shoes for daily training"},
        ]
        pairs = lsh_duplicate_candidates(products, bands=4, rows=4, threshold=.2)
        self.assertTrue(any(pair["first"]["id"] == "p1" and pair["second"]["id"] == "p2" for pair in pairs))

    def test_vector_search_and_random_projection_index(self):
        products = [{**product, "vector": vectorize(product["title"] + " " + product["description"])} for product in self.products]
        query = vectorize("laptop coding")
        self.assertGreater(cosine_similarity(query, products[0]["vector"]), cosine_similarity(query, products[1]["vector"]))
        self.assertEqual(exact_vector_search(query, products, 1)[0][1]["id"], "p1")
        results, candidate_count = RandomProjectionLSH(products, planes=8).search(query, 2)
        self.assertLessEqual(candidate_count, len(products))
        self.assertTrue(results)

    def test_shard_partition_preserves_exact_result_ids(self):
        result = verify_shard_parity(self.products, lambda product: product["price"] <= 50000, 4, "category")
        self.assertTrue(result["matches"])
        self.assertEqual(result["exact_count"], 2)


class StreamingAndCacheTests(unittest.TestCase):
    def test_hll_estimates_distinct_values_with_bounded_error(self):
        sketch = HyperLogLog(precision=8)
        for index in range(2000):
            sketch.add(f"user-{index}")
        estimate = sketch.estimate()
        self.assertLess(abs(estimate - 2000) / 2000, .2)

    def test_count_min_sketch_never_underestimates(self):
        sketch = CountMinSketch(width=2048, depth=5)
        values = ["laptop", "phone", "laptop", "headphones"]
        for value in values:
            sketch.add(value)
        self.assertGreaterEqual(sketch.estimate("laptop"), 2)
        self.assertGreaterEqual(sketch.estimate("phone"), 1)

    def test_sliding_and_tumbling_windows(self):
        window = SlidingWindow(10)
        window.add(1, "a")
        window.add(8, "b")
        self.assertEqual(window.values(12), ["b"])
        self.assertEqual(tumbling_windows([(1, "a"), (9, "b"), (11, "c")], 10), {0: ["a", "b"], 10: ["c"]})

    def test_tdigest_quantile_tracks_ordered_input(self):
        digest = TDigest(compression=30)
        for value in range(1000):
            digest.add(float(value))
        estimate = digest.quantile(.95)
        self.assertIsNotNone(estimate)
        self.assertLess(abs(estimate - 949), 80)

    def test_lru_eviction_and_versioned_cache(self):
        cache = LRUCache(2)
        cache.set("a", 1)
        cache.set("b", 2)
        self.assertEqual(cache.get("a"), 1)
        cache.set("c", 3)
        self.assertIsNone(cache.get("b"))
        versioned = VersionAwareCache(2)
        versioned.set(1, "query", "old")
        versioned.set(2, "query", "new")
        self.assertEqual(versioned.get(2, "query"), "new")
        self.assertEqual(versioned.get(3, "query"), None)


if __name__ == "__main__":
    unittest.main()
