import chromadb
from chromadb.utils import embedding_functions
import uuid

def _sanitize_meta(meta: dict) -> dict:
    """Chroma metadata must be only Bool/Int/Float/Str (no None). Drop Nones; stringify anything else."""
    clean = {}
    for k, v in meta.items():
        if v is None:
            continue  # drop None keys
        if isinstance(v, (bool, int, float, str)):
            clean[k] = v
        else:
            clean[k] = str(v)  # just in case
    return clean

class VectorStore:
    def __init__(self, persist_dir="data/chroma"):
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(
            name="quotations",
            embedding_function=embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="all-MiniLM-L6-v2"
            )
        )

    def add_one(self, text: str, meta: dict):
        meta = _sanitize_meta(meta)
        self.collection.add(
            documents=[text],
            ids=[str(uuid.uuid4())],
            metadatas=[meta]
        )

    def add_many(self, texts: list[str], metas: list[dict]):
        ids = [str(uuid.uuid4()) for _ in texts]
        metas = [_sanitize_meta(m) for m in metas]
        self.collection.add(documents=texts, ids=ids, metadatas=metas)

    def search(self, query: str, n_results=5):
        return self.collection.query(query_texts=[query], n_results=n_results)