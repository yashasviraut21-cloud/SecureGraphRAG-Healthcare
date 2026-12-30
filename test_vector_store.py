
from pathlib import Path

from backend.app.services.document_service import split_into_chunks

from backend.app.services.vector_store_service import (
    add_document_to_vector_store,
    semantic_search
)


# Find the latest processed healthcare document
processed_files = list(
    Path("datasets/processed").glob("*.txt")
)

if not processed_files:
    raise FileNotFoundError(
        "No processed document found. Upload a PDF first."
    )

document_file = max(
    processed_files,
    key=lambda file: file.stat().st_mtime
)

document_id = document_file.stem
filename = document_id + ".pdf"

text = document_file.read_text(encoding="utf-8")

# Generate structured chunks
chunks = split_into_chunks(text)

print("\nDOCUMENT INFORMATION")
print("Document ID:", document_id)
print("Total chunks:", len(chunks))
print("First chunk fields:", list(chunks[0].keys()))


# Add chunks to vector database
print("\nAdding document to vector database...")

result = add_document_to_vector_store(
    chunks=chunks,
    document_id=document_id,
    filename=filename
)

print("\nVECTOR DATABASE RESULT")

for key, value in result.items():
    print(key, ":", value)


# Perform semantic search
query = "What laboratory tests are included in the patient's report?"

print("\nSEARCH QUERY:", query)

results = semantic_search(query, top_k=3)

print("\nRETRIEVED RESULTS")

for item in results:

    print("\nSimilarity:", item["similarity_score"])
    print("Chunk ID:", item["chunk_id"])
    print("Chunk Index:", item["chunk_index"])
    print("Contains PII:", item["contains_pii"])
    print("Text:", item["text"])


print("\nVECTOR DATABASE TEST COMPLETED")
