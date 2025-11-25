from typing import List, Dict, Any, Optional
from itertools import zip_longest
from app.storage.vector_store import VectorStore

class RetrieverAgent:
    """Find relevant offers for a user query using vector similarity."""
    def __init__(self, store: VectorStore):
        self.store = store

    def retrieve(self, query: str, k: int = 8, desired_size: Optional[int] = None) -> List[Dict[str, Any]]:
        # ask store for more than k so we can filter and still have enough left
        res = self.store.search(query, n_results=max(k * 2, k))

        # Chroma returns lists-of-lists; normalize safely
        docs  = (res.get("documents") or [[]])[0] or []
        metas = (res.get("metadatas") or [[]])[0] or []
        ids   = (res.get("ids")       or [[]])[0] or []

        items: List[Dict[str, Any]] = []
        for i, (doc, meta, _id) in enumerate(zip_longest(docs, metas, ids, fillvalue=None)):
            if doc is None:
                continue
            if meta is None:
                meta = {}
            if _id is None:
                _id = f"doc-{i}"
            items.append({"id": _id, "text": doc, "meta": meta})

        print(f"[RetrieverAgent] Retrieved {len(items)} docs for query: {query}")

        # Optional size filter
        if desired_size is not None:
            matches = [it for it in items if it["meta"].get("diameter_mm") == desired_size]
            if matches:  # only narrow if we actually have size matches
                items = matches

        return items[:k]