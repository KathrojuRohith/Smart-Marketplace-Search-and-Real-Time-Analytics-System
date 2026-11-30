from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity=128):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._values = OrderedDict()

    def get(self, key, default=None):
        if key not in self._values:
            return default
        self._values.move_to_end(key)
        return self._values[key]

    def set(self, key, value):
        self._values[key] = value
        self._values.move_to_end(key)
        if len(self._values) > self.capacity:
            self._values.popitem(last=False)

    def clear(self):
        self._values.clear()

    def __len__(self):
        return len(self._values)


class VersionAwareCache:
    def __init__(self, capacity=128):
        self._cache = LRUCache(capacity)

    def get(self, version, key, default=None):
        return self._cache.get((version, key), default)

    def set(self, version, key, value):
        self._cache.set((version, key), value)

    def invalidate_before(self, version):
        self._cache._values = OrderedDict(
            (key, value) for key, value in self._cache._values.items()
            if key[0] >= version
        )

    def __len__(self):
        return len(self._cache)
