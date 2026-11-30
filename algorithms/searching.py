from bisect import bisect_left, bisect_right


def linear_search(products, predicate):
    return [product for product in products if predicate(product)]


def binary_search(sorted_values, key, target):
    low, high = 0, len(sorted_values)
    while low < high:
        middle = (low + high) // 2
        if key(sorted_values[middle]) < target:
            low = middle + 1
        else:
            high = middle
    return low


def exact_price_range(products, minimum=0, maximum=None):
    ordered = sorted(products, key=lambda product: (product["price"], product["id"]))
    upper = float("inf") if maximum is None else maximum
    start = bisect_left([(p["price"], p["id"]) for p in ordered], (minimum, ""))
    end = bisect_right([(p["price"], p["id"]) for p in ordered], (upper, "\U0010ffff"))
    return ordered[start:end]


class CategoryTrie:
    def __init__(self):
        self.root = {}

    def add(self, path, product_id):
        node = self.root
        for component in path.split(" / "):
            node = node.setdefault(component.casefold(), {})
        node.setdefault(None, set()).add(product_id)

    def descendants(self, path):
        node = self.root
        for component in path.split(" / "):
            node = node.get(component.casefold())
            if node is None:
                return set()
        result = set()
        stack = [node]
        while stack:
            current = stack.pop()
            result.update(current.get(None, set()))
            stack.extend(value for key, value in current.items() if key is not None)
        return result
