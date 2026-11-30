import math

from algorithms.indexing import token_hash


class HyperLogLog:
    def __init__(self, precision=6):
        if not 4 <= precision <= 16:
            raise ValueError("precision must be between 4 and 16")
        self.precision = precision
        self.register_count = 1 << precision
        self.registers = [0] * self.register_count

    def add(self, value):
        hashed = token_hash(str(value))
        bucket = hashed >> (32 - self.precision)
        remainder = (hashed << self.precision) & 0xFFFFFFFF
        rank = 33 if remainder == 0 else 32 - remainder.bit_length() + 1
        self.registers[bucket] = max(self.registers[bucket], rank)

    def estimate(self):
        count = self.register_count
        alpha = .7213 / (1 + 1.079 / count)
        estimate = alpha * count * count / sum(2.0 ** -rank for rank in self.registers)
        zeroes = self.registers.count(0)
        if estimate <= 2.5 * count and zeroes:
            estimate = count * math.log(count / zeroes)
        return round(estimate)


class CountMinSketch:
    def __init__(self, width=512, depth=5):
        if width <= 0 or depth <= 0:
            raise ValueError("width and depth must be positive")
        self.width = width
        self.depth = depth
        self.table = [[0] * width for _ in range(depth)]

    def _columns(self, item):
        for row in range(self.depth):
            yield token_hash(str(item), 0x9E3779B9 ^ (row * 0x85EBCA6B)) % self.width

    def add(self, item, count=1):
        if count < 0:
            raise ValueError("count must not be negative")
        for row, column in enumerate(self._columns(item)):
            self.table[row][column] += count

    def estimate(self, item):
        return min(self.table[row][column] for row, column in enumerate(self._columns(item)))

    @property
    def memory_cells(self):
        return self.width * self.depth


class SlidingWindow:
    def __init__(self, duration_seconds):
        if duration_seconds <= 0:
            raise ValueError("window duration must be positive")
        self.duration_seconds = duration_seconds
        self.events = []

    def add(self, timestamp, value):
        self.events.append((float(timestamp), value))
        self._expire(float(timestamp))

    def _expire(self, now):
        cutoff = now - self.duration_seconds
        first_valid = 0
        while first_valid < len(self.events) and self.events[first_valid][0] < cutoff:
            first_valid += 1
        if first_valid:
            del self.events[:first_valid]

    def values(self, now):
        self._expire(float(now))
        return [value for _, value in self.events]


def tumbling_windows(events, duration_seconds):
    if duration_seconds <= 0:
        raise ValueError("window duration must be positive")
    windows = {}
    for timestamp, value in events:
        window_start = math.floor(timestamp / duration_seconds) * duration_seconds
        windows.setdefault(window_start, []).append(value)
    return dict(sorted(windows.items()))


class TDigest:
    """A compact centroid digest for approximate streaming quantiles."""

    def __init__(self, compression=100):
        if compression < 10:
            raise ValueError("compression must be at least 10")
        self.compression = compression
        self.centroids = []
        self.count = 0

    def add(self, value):
        if not math.isfinite(value):
            raise ValueError("digest accepts finite values only")
        self.centroids.append([float(value), 1])
        self.count += 1
        if len(self.centroids) > self.compression * 4:
            self.compress()

    def compress(self):
        if not self.centroids:
            return
        ordered = sorted(self.centroids, key=lambda centroid: centroid[0])
        merged = []
        cumulative = 0
        for mean, weight in ordered:
            if not merged:
                merged.append([mean, weight])
                continue
            previous = merged[-1]
            quantile = (cumulative + previous[1] / 2) / max(1, self.count)
            capacity = max(1, int(4 * self.count * quantile * (1 - quantile) / self.compression))
            if previous[1] + weight <= capacity:
                total = previous[1] + weight
                previous[0] = (previous[0] * previous[1] + mean * weight) / total
                previous[1] = total
            else:
                cumulative += previous[1]
                merged.append([mean, weight])
        self.centroids = merged

    def quantile(self, fraction):
        if not 0 <= fraction <= 1:
            raise ValueError("quantile must be between zero and one")
        if not self.count:
            return None
        self.compress()
        target = fraction * (self.count - 1)
        cumulative = 0
        for mean, weight in self.centroids:
            if cumulative + weight > target:
                return mean
            cumulative += weight
        return self.centroids[-1][0]
