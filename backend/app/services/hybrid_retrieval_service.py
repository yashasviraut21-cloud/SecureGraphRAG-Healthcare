
from pathlib import Path

import networkx as nx

from backend.app.services.vector_store_service import semantic_search


PROJECT_ROOT = Path(__file__).resolve().parents[3]
GRAPH_DIR = PROJECT_ROOT / "knowledge_graph"


def load_document_graph(document_id: str):
    graph_file = GRAPH_DIR / f"{document_id}.graphml"

    if not graph_file.exists():
        raise FileNotFoundError(
            f"Knowledge graph not found for document: {document_id}"
        )

    return nx.read_graphml(graph_file)


def search_graph(
    query: str,
    document_id: str,
    expand_neighbors: bool = True
) -> list:

    graph = load_document_graph(document_id)

    query_terms = {
        word.lower().strip(".,?!:;()[]{}")
        for word in query.split()
        if len(word.strip(".,?!:;()[]{}")) > 2
    }

    # Find nodes whose names match words in the query.
    matched_nodes = []

    for node, attributes in graph.nodes(data=True):
        node_name = str(node).lower()
        entity_type = str(
            attributes.get("entity_type", "")
        ).lower()

        if any(
            term in node_name or node_name in term
            for term in query_terms
        ):
            matched_nodes.append(node)

        # Support general healthcare query terms.
        elif "patient" in query_terms and entity_type == "patient":
            matched_nodes.append(node)

    # Expand matched nodes to include their connected neighbours.
    relevant_nodes = set(matched_nodes)

    if expand_neighbors:
        for node in matched_nodes:
            relevant_nodes.update(graph.successors(node))
            relevant_nodes.update(graph.predecessors(node))

    graph_results = []

    for node in sorted(relevant_nodes, key=str):
        attributes = graph.nodes[node]

        relationships = []

        # Outgoing relationships.
        for neighbor in graph.successors(node):
            edge_data = graph.get_edge_data(node, neighbor) or {}

            relationships.append({
                "source": str(node),
                "relation": edge_data.get("relation", "RELATED_TO"),
                "target": str(neighbor)
            })

        # Incoming relationships.
        for predecessor in graph.predecessors(node):
            edge_data = graph.get_edge_data(predecessor, node) or {}

            relationships.append({
                "source": str(predecessor),
                "relation": edge_data.get("relation", "RELATED_TO"),
                "target": str(node)
            })

        graph_results.append({
            "node": str(node),
            "entity_type": attributes.get(
                "entity_type", "UNKNOWN"
            ),
            "is_pii": str(
                attributes.get("is_pii", "false")
            ).lower() == "true",
            "matched_directly": node in matched_nodes,
            "relationships": relationships
        })

    return graph_results


def hybrid_retrieval(
    query: str,
    document_id: str,
    top_k: int = 5
) -> dict:

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    if not document_id:
        raise ValueError("Document ID is required.")

    # Retrieve meaningful chunks from the selected document.
    vector_results = semantic_search(
        query=query,
        top_k=top_k,
        document_id=document_id,
        min_text_length=80
    )

    # Retrieve matched graph entities and their neighbours.
    graph_results = search_graph(
        query=query,
        document_id=document_id,
        expand_neighbors=True
    )

    evidence = []

    for item in vector_results:
        evidence.append({
            "source": "VECTOR",
            "document_id": item["document_id"],
            "chunk_id": item["chunk_id"],
            "chunk_index": item.get("chunk_index"),
            "text": item["text"],
            "score": item["similarity_score"],
            "contains_pii": item.get("contains_pii", False)
        })

    for item in graph_results:
        evidence.append({
            "source": "GRAPH",
            "document_id": document_id,
            "entity": item["node"],
            "entity_type": item["entity_type"],
            "is_pii": item["is_pii"],
            "matched_directly": item["matched_directly"],
            "relationships": item["relationships"]
        })

    return {
        "query": query,
        "document_id": document_id,
        "vector_result_count": len(vector_results),
        "graph_result_count": len(graph_results),
        "total_evidence": len(evidence),
        "evidence": evidence
    }
