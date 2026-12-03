import os

# Sentence Transformers only needs PyTorch here. Avoid loading optional TensorFlow
# integrations and the Keras/TensorFlow compatibility dependency.
os.environ.setdefault("USE_TF", "0")
from typing import List, Optional
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from .pdf_processor import Chunk


class RAGIndex:
    def __init__(self, embedding_model: str, threshold: float):
        self.model = SentenceTransformer(embedding_model)
        self.dimension = self.model.get_sentence_embedding_dimension()
        self.index = faiss.IndexFlatIP(self.dimension)
        self.chunks: List[Chunk] = []
        self.threshold = threshold

    def add_chunks(self, chunks: List[Chunk]) -> None:
        if not chunks:
            return
        embeddings = self.model.encode(
            [chunk.text for chunk in chunks],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        ).astype("float32")
        self.index.add(embeddings)
        self.chunks.extend(chunks)

    def retrieve(self, question: str, top_k: int = 6) -> List[Chunk]:
        if not self.chunks:
            return []
        query = self.model.encode(
            [question],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        ).astype("float32")
        scores, indices = self.index.search(query, min(top_k, len(self.chunks)))
        results = []
        for score, index in zip(scores[0], indices[0]):
            if index >= 0 and float(score) >= self.threshold:
                results.append(self.chunks[index])
        return results
