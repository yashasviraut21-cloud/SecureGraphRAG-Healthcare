
import networkx as nx
from typing import Dict, List, Any, Optional
from pathlib import Path
from sqlalchemy.orm import Session

from backend.app.services.entity_extraction_service import process_entities
from backend.app.core.config import settings
from backend.app.core.database import SessionLocal
from backend.app.models.graph import EntityNode, RelationshipEdge


GRAPH_DIR = settings.GRAPH_DIR
GLOBAL_GRAPH_FILE = GRAPH_DIR / "global_healthcare_graph.graphml"


def load_or_create_global_graph() -> nx.DiGraph:
    """Load the legacy global graph or create an empty graph."""
    GRAPH_DIR.mkdir(parents=True, exist_ok=True)

    if GLOBAL_GRAPH_FILE.exists():
        try:
            return nx.read_graphml(GLOBAL_GRAPH_FILE)
        except Exception as e:
            print(f"Warning: Could not load global graph: {e}")

    return nx.DiGraph()


def save_global_graph(graph: nx.DiGraph):
    """Save the legacy global graph."""
    GRAPH_DIR.mkdir(parents=True, exist_ok=True)
    nx.write_graphml(graph, GLOBAL_GRAPH_FILE)


def _document_graph_path(document_id: str) -> Path:
    """Return the graph file path for a document."""
    if not document_id or not isinstance(document_id, str):
        raise ValueError("A valid document ID is required.")

    return GRAPH_DIR / f"{document_id}.graphml"


def _string_bool(value: Any) -> bool:
    """Normalize GraphML boolean values."""
    return str(value).lower() in ("true", "1", "yes")


def build_knowledge_graph(
    text: str,
    document_id: str,
    db: Optional[Session] = None
) -> dict:
    """
    Build a document-specific healthcare knowledge graph.

    Also updates the legacy global graph for visualization compatibility
    and synchronizes extracted entities and relationships with SQLite.
    """

    GRAPH_DIR.mkdir(parents=True, exist_ok=True)

    extraction_result = process_entities(text)

    entities = extraction_result.get("entities", [])
    relationships = extraction_result.get("relationships", [])

    doc_graph = nx.DiGraph()
    global_graph = load_or_create_global_graph()

    # --------------------------------------------------
    # 1. Add document-specific entity nodes
    # --------------------------------------------------

    for entity in entities:
        node_name = str(entity.get("name", "")).strip()

        if not node_name:
            continue

        node_attrs = {
            "entity_type": str(entity.get("type", "UNKNOWN")),
            "is_pii": "true" if entity.get("is_pii") else "false",
            "confidence": str(entity.get("confidence", 1.0)),
            "document_id": document_id
        }

        doc_graph.add_node(node_name, **node_attrs)

        # Legacy global graph is retained for visualization only.
        # It must not be used for authorization-sensitive retrieval.
        global_graph.add_node(node_name, **node_attrs)

    # --------------------------------------------------
    # 2. Add relationships
    # --------------------------------------------------

    for relationship in relationships:
        source = str(relationship.get("source", "")).strip()
        target = str(relationship.get("target", "")).strip()

        if not source or not target:
            continue

        edge_attrs = {
            "relation": str(
                relationship.get("relation", "RELATED_TO")
            ),
            "confidence": str(
                relationship.get("confidence", 1.0)
            ),
            "is_inferred": (
                "true" if relationship.get("is_inferred") else "false"
            ),
            "document_id": document_id
        }

        # Ensure source node exists.
        if source not in doc_graph:
            doc_graph.add_node(
                source,
                entity_type="UNKNOWN",
                is_pii="false",
                confidence="0.5",
                document_id=document_id
            )

        # Ensure target node exists.
        if target not in doc_graph:
            doc_graph.add_node(
                target,
                entity_type="UNKNOWN",
                is_pii="false",
                confidence="0.5",
                document_id=document_id
            )

        doc_graph.add_edge(source, target, **edge_attrs)

        # Legacy global graph.
        if source not in global_graph:
            global_graph.add_node(
                source,
                entity_type="UNKNOWN",
                is_pii="false",
                confidence="0.5",
                document_id=document_id
            )

        if target not in global_graph:
            global_graph.add_node(
                target,
                entity_type="UNKNOWN",
                is_pii="false",
                confidence="0.5",
                document_id=document_id
            )

        global_graph.add_edge(source, target, **edge_attrs)

    # --------------------------------------------------
    # 3. Save document graph and legacy global graph
    # --------------------------------------------------

    doc_graph_file = _document_graph_path(document_id)

    nx.write_graphml(doc_graph, doc_graph_file)
    save_global_graph(global_graph)

    # --------------------------------------------------
    # 4. Synchronize graph entities with SQLite
    # --------------------------------------------------

    should_close_db = False

    if db is None:
        db = SessionLocal()
        should_close_db = True

    try:
        db.query(EntityNode).filter(
            EntityNode.document_id == document_id
        ).delete(synchronize_session=False)

        db.query(RelationshipEdge).filter(
            RelationshipEdge.document_id == document_id
        ).delete(synchronize_session=False)

        for entity in entities:
            node_name = str(entity.get("name", "")).strip()

            if not node_name:
                continue

            db_node = EntityNode(
                document_id=document_id,
                name=node_name,
                entity_type=entity.get("type", "UNKNOWN"),
                is_pii=bool(entity.get("is_pii", False)),
                confidence=float(entity.get("confidence", 1.0)),
                chunk_id=entity.get("chunk_id")
            )

            db.add(db_node)

        for relationship in relationships:
            source = str(
                relationship.get("source", "")
            ).strip()

            target = str(
                relationship.get("target", "")
            ).strip()

            if not source or not target:
                continue

            db_edge = RelationshipEdge(
                document_id=document_id,
                source_node=source,
                target_node=target,
                relation_type=relationship.get(
                    "relation", "RELATED_TO"
                ),
                confidence=float(
                    relationship.get("confidence", 1.0)
                ),
                is_inferred=bool(
                    relationship.get("is_inferred", False)
                ),
                chunk_id=relationship.get("chunk_id")
            )

            db.add(db_edge)

        db.commit()

    except Exception as e:
        db.rollback()
        print(f"Warning: SQLite graph synchronization failed: {e}")

    finally:
        if should_close_db:
            db.close()

    # --------------------------------------------------
    # 5. Return graph summary
    # --------------------------------------------------

    return {
        "document_id": document_id,
        "total_nodes": doc_graph.number_of_nodes(),
        "total_edges": doc_graph.number_of_edges(),

        "nodes": [
            {
                "id": node,
                "name": node,
                "type": data.get("entity_type", "UNKNOWN"),
                "is_pii": _string_bool(data.get("is_pii", False)),
                "document_id": document_id
            }
            for node, data in doc_graph.nodes(data=True)
        ],

        "edges": [
            {
                "source": source,
                "target": target,
                "relation": data.get("relation", "RELATED_TO"),
                "confidence": float(data.get("confidence", 1.0)),
                "is_inferred": _string_bool(
                    data.get("is_inferred", False)
                ),
                "document_id": document_id
            }
            for source, target, data in doc_graph.edges(data=True)
        ],

        "graph_file": str(doc_graph_file)
    }


def get_graph_data(
    document_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Return graph data for visualization.

    Document-specific graphs should be used for protected data.
    The global graph is retained only for legacy visualization.
    """

    if document_id:
        graph_file = _document_graph_path(document_id)

        if not graph_file.exists():
            return {
                "nodes": [],
                "edges": [],
                "total_nodes": 0,
                "total_edges": 0
            }

        graph = nx.read_graphml(graph_file)

    else:
        graph = load_or_create_global_graph()

    nodes = []

    for node, data in graph.nodes(data=True):
        nodes.append({
            "id": node,
            "name": node,
            "type": data.get("entity_type", "UNKNOWN"),
            "is_pii": _string_bool(data.get("is_pii", False)),
            "document_id": data.get("document_id", "")
        })

    edges = []

    for source, target, data in graph.edges(data=True):
        edges.append({
            "source": source,
            "target": target,
            "relation": data.get("relation", "RELATED_TO"),
            "confidence": float(data.get("confidence", 1.0)),
            "is_inferred": _string_bool(
                data.get("is_inferred", False)
            ),
            "document_id": data.get("document_id", "")
        })

    return {
        "nodes": nodes,
        "edges": edges,
        "total_nodes": len(nodes),
        "total_edges": len(edges)
    }


def traverse_multi_hop(
    start_entities: List[str],
    max_depth: int = 2,
    document_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Perform multi-hop traversal inside one document-specific graph.

    Fail-closed behavior:
    - A document ID is mandatory.
    - Missing document graph returns no evidence.
    - Global graph traversal is not allowed here.
    """

    empty_result = {
        "start_entities": start_entities or [],
        "max_depth": max_depth,
        "total_nodes_visited": 0,
        "total_edges_traversed": 0,
        "nodes": [],
        "edges": [],
        "paths_text": []
    }

    # Never perform protected retrieval against the global graph.
    if not document_id:
        return empty_result

    if not start_entities:
        return empty_result

    if max_depth < 1:
        return empty_result

    # Prevent unexpectedly expensive graph traversal.
    max_depth = min(max_depth, 5)

    graph_file = _document_graph_path(document_id)

    # Do not fall back to the global graph.
    if not graph_file.exists():
        return empty_result

    try:
        graph = nx.read_graphml(graph_file)
    except Exception as e:
        print(f"Warning: Could not load document graph: {e}")
        return empty_result

    visited_nodes = set()
    collected_edges = []
    paths_text = set()

    # Case-insensitive entity lookup.
    canonical_map = {
        str(node).lower(): node
        for node in graph.nodes
    }

    current_frontier = set()

    for entity in start_entities:
        if not isinstance(entity, str):
            continue

        canonical_node = canonical_map.get(entity.strip().lower())

        if canonical_node is not None:
            current_frontier.add(canonical_node)
            visited_nodes.add(canonical_node)

    # --------------------------------------------------
    # Multi-hop breadth-first traversal
    # --------------------------------------------------

    for depth in range(1, max_depth + 1):

        next_frontier = set()

        for node in current_frontier:

            # Outgoing relationships.
            for successor in graph.successors(node):

                edge_data = graph.get_edge_data(node, successor) or {}

                relationship = edge_data.get(
                    "relation", "RELATED_TO"
                )

                collected_edges.append({
                    "source": node,
                    "relation": relationship,
                    "target": successor,
                    "depth": depth,
                    "document_id": document_id
                })

                paths_text.add(
                    f"({node}) -[{relationship}]-> ({successor})"
                )

                if successor not in visited_nodes:
                    visited_nodes.add(successor)
                    next_frontier.add(successor)

            # Incoming relationships.
            for predecessor in graph.predecessors(node):

                edge_data = graph.get_edge_data(
                    predecessor, node
                ) or {}

                relationship = edge_data.get(
                    "relation", "RELATED_TO"
                )

                collected_edges.append({
                    "source": predecessor,
                    "relation": relationship,
                    "target": node,
                    "depth": depth,
                    "document_id": document_id
                })

                paths_text.add(
                    f"({predecessor}) -[{relationship}]-> ({node})"
                )

                if predecessor not in visited_nodes:
                    visited_nodes.add(predecessor)
                    next_frontier.add(predecessor)

        current_frontier = next_frontier

        if not current_frontier:
            break

    # --------------------------------------------------
    # Build node details
    # --------------------------------------------------

    nodes_detail = []

    for node in visited_nodes:
        data = graph.nodes[node]

        nodes_detail.append({
            "id": node,
            "name": node,
            "type": data.get("entity_type", "UNKNOWN"),
            "is_pii": _string_bool(data.get("is_pii", False)),
            "document_id": document_id
        })

    return {
        "start_entities": start_entities,
        "max_depth": max_depth,
        "total_nodes_visited": len(nodes_detail),
        "total_edges_traversed": len(collected_edges),
        "nodes": nodes_detail,
        "edges": collected_edges,
        "paths_text": sorted(paths_text)
    }
