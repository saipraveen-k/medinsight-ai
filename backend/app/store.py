import time
from collections import OrderedDict

from app.models.medical import Analysis


class Store:
    """Holds analyses in memory for a short time. Nothing is written to disk."""

    def __init__(self, keep_seconds: float, limit: int, clock=time.monotonic):
        self._items: OrderedDict[str, tuple[float, Analysis]] = OrderedDict()
        self._keep, self._limit, self._clock = keep_seconds, limit, clock

    def put(self, analysis: Analysis) -> None:
        self._purge()
        self._items[analysis.id] = (self._clock(), analysis)
        while len(self._items) > self._limit:
            self._items.popitem(last=False)

    def get(self, key: str) -> Analysis | None:
        self._purge()
        item = self._items.get(key)
        return item[1] if item else None

    def delete(self, key: str) -> bool:
        return self._items.pop(key, None) is not None

    def _purge(self) -> None:
        cutoff = self._clock() - self._keep
        while self._items and next(iter(self._items.values()))[0] < cutoff:
            self._items.popitem(last=False)
