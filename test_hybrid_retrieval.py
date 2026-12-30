
from backend.app.services.hybrid_retrieval_service import (
    hybrid_retrieval
)

from backend.app.services.vector_store_service import (
    load_vector_store
)


# Identify the document in the vector database
vectors, metadata = load_vector_store()

if not metadata:
    raise RuntimeError("Vector database is empty.")

document_id = metadata[-1]["document_id"]


# Test query
query = "What symptoms and medical findings are associated with the patient?"

print("\nHYBRID GRAPH + VECTOR RETRIEVAL")
print("Document ID:", document_id)
print("Query:", query)


result = hybrid_retrieval(
    query=query,
    document_id=document_id,
    top_k=5
)


print("\nRETRIEVAL SUMMARY")
print("Vector results:", result["vector_result_count"])
print("Graph results:", result["graph_result_count"])
print("Total evidence:", result["total_evidence"])


print("\nRETRIEVED EVIDENCE")

for item in result["evidence"]:

    print("\nSource:", item["source"])

    if item["source"] == "VECTOR":

        print("Chunk ID:", item["chunk_id"])
        print("Similarity:", item["score"])
        print("Contains PII:", item["contains_pii"])
        print("Text:", item["text"][:300])

    else:

        print("Entity:", item["entity"])
        print("Entity type:", item["entity_type"])
        print("Is PII:", item["is_pii"])

        for relationship in item["relationships"]:
            print(
                relationship["source"],
                "--",
                relationship["relation"],
                "-->",
                relationship["target"]
            )


print("\nHYBRID RETRIEVAL TEST COMPLETED")
