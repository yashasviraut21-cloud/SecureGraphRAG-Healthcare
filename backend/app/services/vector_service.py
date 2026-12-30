
import json
import numpy as np
from typing import List, Dict, Any, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.core.config import settings
from backend.app.core.database import SessionLocal
from backend.app.models.document import Chunk, Document

VECTOR_DIR = settings.VECTOR_DIR
INDEX_META_FILE = VECTOR_DIR / "vector_metadata.json"
INDEX_MATRIX_FILE = VECTOR_DIR / "vector_matrix.npy"


class MedicalVectorStore:
    """
    Lightweight, CPU-optimized healthcare vector index.

    Supports persistent TF-IDF indexing, cosine similarity search,
    and strict metadata-based access filtering.
    """

    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 3),
            max_features=10000,
            sublinear_tf=True
        )

        self.chunk_ids: List[str] = []
        self.metadata: List[Dict[str, Any]] = []
        self.matrix: Optional[np.ndarray] = None
        self.is_fitted = False

        self._load_from_disk()

    def _load_from_disk(self):
        """Load the persisted vector index."""
        if INDEX_META_FILE.exists() and INDEX_MATRIX_FILE.exists():
            try:
                with open(INDEX_META_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)

                self.chunk_ids = data.get("chunk_ids", [])
                self.metadata = data.get("metadata", [])
                corpus = data.get("corpus", [])

                if corpus:
                    matrix = np.load(INDEX_MATRIX_FILE)

                    if len(corpus) == len(self.metadata) == len(self.chunk_ids):
                        self.vectorizer.fit(corpus)

                        if matrix.shape[0] == len(corpus):
                            self.matrix = matrix
                            self.is_fitted = True
                        else:
                            raise ValueError("Vector matrix and metadata sizes differ.")

            except Exception as e:
                print(f"Warning: Failed to load vector index: {e}")
                self.chunk_ids = []
                self.metadata = []
                self.matrix = None
                self.is_fitted = False

    def _save_to_disk(self, corpus: List[str]):
        """Save vector index and metadata."""
        try:
            VECTOR_DIR.mkdir(parents=True, exist_ok=True)

            with open(INDEX_META_FILE, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "chunk_ids": self.chunk_ids,
                        "metadata": self.metadata,
                        "corpus": corpus
                    },
                    f,
                    indent=2
                )

            if self.matrix is not None:
                np.save(INDEX_MATRIX_FILE, self.matrix)

        except Exception as e:
            print(f"Warning: Failed to save vector index: {e}")

    def build_index_from_db(self):
        """Rebuild the vector index from authorized database records."""
        db = SessionLocal()

        try:
            chunks = (
                db.query(Chunk)
                .join(Document, Chunk.document_id == Document.id)
                .all()
            )

            self.chunk_ids = []
            self.metadata = []
            self.matrix = None
            self.is_fitted = False

            if not chunks:
                return {
                    "indexed_chunks": 0,
                    "status": "No chunks found in database"
                }

            corpus = []

            for chunk in chunks:
                doc = chunk.document

                if doc is None:
                    continue

                corpus.append(chunk.text)

                self.chunk_ids.append(chunk.id)

                self.metadata.append({
                    "chunk_id": chunk.id,
                    "document_id": chunk.document_id,
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                    "sensitivity_level": str(chunk.sensitivity_level).upper(),
                    "contains_pii": bool(chunk.contains_pii),
                    "department": doc.department,
                    "patient_identifier": doc.patient_identifier,
                    "filename": doc.original_name
                })

            if not corpus:
                return {
                    "indexed_chunks": 0,
                    "status": "No valid document chunks found"
                }

            self.matrix = self.vectorizer.fit_transform(corpus).toarray()
            self.is_fitted = True

            self._save_to_disk(corpus)

            return {
                "indexed_chunks": len(self.chunk_ids),
                "features": self.matrix.shape[1],
                "status": "success"
            }

        finally:
            db.close()

    def search(
        self,
        query: str,
        top_k: int = 5,
        allowed_sensitivities: Optional[List[str]] = None,
        allowed_department: Optional[str] = None,
        patient_identifier: Optional[str] = None,
        min_similarity: float = 0.05
    ) -> List[Dict[str, Any]]:
        """
        Search document chunks using TF-IDF and cosine similarity.

        Access restrictions are applied before evidence is returned.
        """

        # Fail closed if authorization information is missing.
        if allowed_sensitivities is None or not allowed_sensitivities:
            return []

        if not query or not query.strip():
            return []

        if top_k <= 0:
            return []

        if not self.is_fitted or self.matrix is None or not self.chunk_ids:
            self.build_index_from_db()

        if not self.is_fitted or self.matrix is None or not self.chunk_ids:
            return []

        query_vec = self.vectorizer.transform([query]).toarray()
        scores = cosine_similarity(query_vec, self.matrix)[0]

        ranked_indices = np.argsort(scores)[::-1]

        results = []

        normalized_sensitivities = {
            str(level).upper()
            for level in allowed_sensitivities
        }

        for idx in ranked_indices:

            score = float(scores[idx])

            if score < min_similarity:
                break

            meta = self.metadata[idx]

            # 1. Sensitivity authorization
            document_sensitivity = str(
                meta.get("sensitivity_level") or ""
            ).upper()

            if document_sensitivity not in normalized_sensitivities:
                continue

            # 2. Department authorization
            if allowed_department is not None and allowed_department != "*":
                if meta.get("department") != allowed_department:
                    continue

            # 3. Strict patient isolation
            if patient_identifier is not None:
                if meta.get("patient_identifier") != patient_identifier:
                    continue

            # 4. Required metadata validation
            if not meta.get("document_id") or not meta.get("chunk_id"):
                continue

            results.append({
                "chunk_id": meta["chunk_id"],
                "document_id": meta["document_id"],
                "filename": meta.get("filename", ""),
                "chunk_index": meta.get("chunk_index", 0),
                "text": meta.get("text", ""),
                "similarity_score": round(score, 4),
                "sensitivity_level": document_sensitivity,
                "contains_pii": bool(meta.get("contains_pii", False)),
                "department": meta.get("department"),
                "patient_identifier": meta.get("patient_identifier")
            })

            if len(results) >= top_k:
                break

        return results


# Singleton vector store instance
vector_store = MedicalVectorStore()
