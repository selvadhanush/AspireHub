from collections import OrderedDict


class RetrievalCache:
    """Small manual LRU cache over VectorStoreRepository.retrieve_context
    results, keyed on (prompt, document_ids). Caches retrieval only, not
    generation -- generation is streamed token-by-token now, so caching the
    full output wouldn't help latency the way it did for a blocking call.

    No TTL and no invalidation on new uploads: an accepted staleness
    limitation for a small maxsize, single-process dev deployment. Not
    "fixed" -- just not a problem worth solving at this scope.
    """

    def __init__(self, maxsize: int = 128):
        self.maxsize = maxsize
        self._store: OrderedDict[tuple, tuple] = OrderedDict()

    @staticmethod
    def _key(prompt: str, document_ids: list[str] | None) -> tuple:
        return (prompt, tuple(sorted(document_ids)) if document_ids else ())

    def get(self, prompt: str, document_ids: list[str] | None):
        key = self._key(prompt, document_ids)
        if key not in self._store:
            return None
        self._store.move_to_end(key)
        return self._store[key]

    def set(self, prompt: str, document_ids: list[str] | None, value) -> None:
        key = self._key(prompt, document_ids)
        self._store[key] = value
        self._store.move_to_end(key)
        if len(self._store) > self.maxsize:
            self._store.popitem(last=False)
