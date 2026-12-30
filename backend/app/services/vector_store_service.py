
import json
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding


PROJECT_ROOT = Path(__file__).resolve().parents[3]

VECTOR_DIR = PROJECT_ROOT / "vector_database"
VECTOR_DIR.mkdir(parents=True, exist_ok=True)

VECTOR_FILE = VECTOR_DIR / "vectors.npz"
METADATA_FILE = VECTOR_DIR / "metadata.json"

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIMENSIONS = 384

_embedding_model = None


def get_embedding_model():
    global _embedding_model

    if _embedding_model is None:
        print("Loading healthcare embedding model...")
        _embedding_model = TextEmbedding(model_name=MODEL_NAME)
        print("Embedding model loaded successfully.")

    return _embedding_model


def load_vector_store():

    if VECTOR_FILE.exists():
        with np.load(VECTOR_FILE) as data:
            vectors = data["vectors"].astype(np.float32)
    else:
        vectors = np.empty(
            (0, EMBEDDING_DIMENSIONS),
            dtype=np.float32
        )

    if METADATA_FILE.exists():
        metadata = json.loads(
            METADATA_FILE.read_text(encoding="utf-8")
        )
    else:
        metadata = []

    if len(vectors) != len(metadata):
        raise ValueError(
            "Vector and metadata counts do not match."
        )

    return vectors, metadata


def save_vector_store(vectors, metadata):

    with open(VECTOR_FILE, "wb") as file:
        np.savez_compressed(file, vectors=vectors)

    METADATA_FILE.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def add_document_to_vector_store(
    chunks: list,
    document_id: str,
    filename: str
) -> dict:

    if not chunks:
        raise ValueError("No document chunks provided.")

    normalized_chunks = []

    for index, chunk in enumerate(chunks):

        if isinstance(chunk, dict):

            chunk_text = chunk.get("text", "")

            if not isinstance(chunk_text, str):
                raise ValueError(f"Chunk {index} has invalid text.")

            metadata_item = {
                "document_id": document_id,
                "filename": filename,
                "chunk_id": chunk.get("id", str(index)),
                "chunk_index": chunk.get("index", index),
                "start_char": chunk.get("start_char"),
                "end_char": chunk.get("end_char"),
                "contains_pii": chunk.get("contains_pii", False),
                "text": chunk_text
            }

        elif isinstance(chunk, str):

            chunk_text = chunk

            metadata_item = {
                "document_id": document_id,
                "filename": filename,
                "chunk_id": str(index),
                "chunk_index": index,
                "start_char": None,
                "end_char": None,
                "contains_pii": False,
                "text": chunk
            }

        else:
            raise ValueError(
                f"Unsupported chunk type at index {index}."
            )

        if not chunk_text.strip():
            raise ValueError(f"Chunk {index} contains empty text.")

        normalized_chunks.append(metadata_item)

    texts = [item["text"] for item in normalized_chunks]

    model = get_embedding_model()

    new_vectors = np.array(
        list(model.embed(texts, batch_size=16)),
        dtype=np.float32
    )

    if (
        new_vectors.ndim != 2
        or new_vectors.shape[1] != EMBEDDING_DIMENSIONS
    ):
        raise ValueError("Unexpected embedding dimensions.")

    norms = np.linalg.norm(
        new_vectors,
        axis=1,
        keepdims=True
    )

    new_vectors = new_vectors / np.maximum(norms, 1e-12)

    vectors, metadata = load_vector_store()

    # Replace existing vectors for this document.
    keep_indices = [
        i for i, item in enumerate(metadata)
        if item["document_id"] != document_id
    ]

    if len(keep_indices) != len(metadata):
        vectors = vectors[keep_indices]
        metadata = [metadata[i] for i in keep_indices]

    updated_vectors = np.vstack([vectors, new_vectors])
    updated_metadata = metadata + normalized_chunks

    save_vector_store(updated_vectors, updated_metadata)

    return {
        "document_id": document_id,
        "embedded_chunks": len(new_vectors),
        "embedding_dimensions": int(new_vectors.shape[1]),
        "total_stored_vectors": len(updated_vectors),
        "vector_file": str(VECTOR_FILE)
    }


def semantic_search(
    query: str,
    top_k: int = 5,
    document_id: str = None,
    min_text_length: int = 80
) -> list:

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    if min_text_length < 0:
        raise ValueError("Minimum text length cannot be negative.")

    vectors, metadata = load_vector_store()

    if len(vectors) == 0:
        return []

    # Filter document and short chunks before ranking.
    valid_indices = []

    for index, item in enumerate(metadata):

        if document_id and item.get("document_id") != document_id:
            continue

        chunk_text = item.get("text", "")

        if not isinstance(chunk_text, str):
            continue

        if len(chunk_text.strip()) < min_text_length:
            continue

        valid_indices.append(index)

    if not valid_indices:
        return []

    filtered_vectors = vectors[valid_indices]

    model = get_embedding_model()

    query_vector = np.array(
        list(model.query_embed([query])),
        dtype=np.float32
    )[0]

    query_norm = np.linalg.norm(query_vector)

    query_vector = query_vector / max(
        float(query_norm),
        1e-12
    )

    scores = filtered_vectors @ query_vector

    best_positions = np.argsort(scores)[::-1][:top_k]

    results = []

    for position in best_positions:

        original_index = valid_indices[int(position)]

        result = metadata[original_index].copy()

        result["similarity_score"] = round(
            float(scores[int(position)]),
            4
        )

        results.append(result)

    return results
