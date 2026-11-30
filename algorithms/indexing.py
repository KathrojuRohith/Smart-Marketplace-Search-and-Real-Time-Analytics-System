import math
import re
from collections import defaultdict


def tokens(text):
    return re.findall(r"[^\W_]+", text.casefold(), flags=re.UNICODE)


def token_hash(value, seed=2166136261):
    result = seed
    for byte in value.encode("utf-8"):
        result = ((result ^ byte) * 16777619) & 0xFFFFFFFF
    result ^= result >> 16
    result = (result * 0x85EBCA6B) & 0xFFFFFFFF
    result ^= result >> 13
    return result & 0xFFFFFFFF


class BloomFilter:
    def __init__(self, expected_items, false_positive_rate=.01):
        if expected_items <= 0 or not 0 < false_positive_rate < 1:
            raise ValueError("expected_items must be positive and error rate between zero and one")
        self.size = max(8, math.ceil(-expected_items * math.log(false_positive_rate) / math.log(2) ** 2))
        self.hash_count = max(1, round(self.size / expected_items * math.log(2)))
        self.bits = bytearray((self.size + 7) // 8)

    def _positions(self, value):
        text = str(value)
        first = token_hash(text)
        second = token_hash(text, 0x9E3779B9) | 1
        return ((first + index * second) % self.size for index in range(self.hash_count))

    def add(self, value):
        for position in self._positions(value):
            self.bits[position // 8] |= 1 << (position % 8)

    def __contains__(self, value):
        return all(self.bits[position // 8] & (1 << (position % 8)) for position in self._positions(value))

    @property
    def memory_bytes(self):
        return len(self.bits)


def edit_distance(left, right):
    if len(left) < len(right):
        left, right = right, left
    previous = list(range(len(right) + 1))
    for row, left_char in enumerate(left, 1):
        current = [row]
        for column, right_char in enumerate(right, 1):
            current.append(min(
                current[-1] + 1,
                previous[column] + 1,
                previous[column - 1] + (left_char != right_char),
            ))
        previous = current
    return previous[-1]


class TrigramIndex:
    def __init__(self, products):
        self.products = {product["id"]: product for product in products}
        self.postings = defaultdict(set)
        for product in products:
            text = f'{product["title"]} {product["description"]}'.casefold()
            for gram in self._grams(text):
                self.postings[gram].add(product["id"])

    @staticmethod
    def _grams(text):
        return {text[index:index + 3] for index in range(max(0, len(text) - 2))}

    def search(self, query):
        needle = query.casefold().strip()
        if len(needle) < 3:
            return []
        postings = [self.postings.get(gram, set()) for gram in self._grams(needle)]
        if not postings:
            return []
        candidates = set.intersection(*(set(posting) for posting in postings))
        return [
            self.products[product_id]
            for product_id in sorted(candidates)
            if needle in f'{self.products[product_id]["title"]} {self.products[product_id]["description"]}'.casefold()
        ]
