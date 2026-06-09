from sentence_transformers import SentenceTransformer
from typing import List


class EmbeddingsService:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)

    def embed(self, texts: List[str]) -> List[List[float]]:
        return self.model.encode(texts, show_progress_bar=False, convert_to_numpy=True).tolist()


_default = None


def get_embeddings(model_name: str = "all-MiniLM-L6-v2") -> EmbeddingsService:
    global _default
    if _default is None:
        _default = EmbeddingsService(model_name)
    return _default
