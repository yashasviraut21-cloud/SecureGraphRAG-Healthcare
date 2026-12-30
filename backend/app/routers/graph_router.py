from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.user import User
from backend.app.models.graph import EntityNode, RelationshipEdge
from backend.app.services.knowledge_graph_service import get_graph_data, traverse_multi_hop
from backend.app.services.privacy_service import privacy_engine

router = APIRouter(
    prefix="/graph",
    tags=["Healthcare Knowledge Graph"]
)

class TraversalRequest(BaseModel):
    start_entities: List[str]
    max_depth: int = 2
    document_id: Optional[str] = None

@router.get("/global")
def get_global_graph(current_user: User = Depends(get_current_user)):
    """
    Retrieve the complete unified healthcare knowledge graph.
    Applies privacy masking if the user role is not authorized to view raw PII.
    """
    graph_data = get_graph_data(document_id=None)
    allow_pii = (current_user.role in ["ADMINISTRATOR", "DOCTOR"])
    nodes, edges, _, masked = privacy_engine.filter_graph_for_privacy(
        nodes=graph_data["nodes"],
        edges=graph_data["edges"],
        graph_paths=[],
        allow_pii_view=allow_pii
    )

    return {
        "nodes": nodes,
        "edges": edges,
        "total_nodes": len(nodes),
        "total_edges": len(edges),
        "pii_masked": not allow_pii,
        "masked_entity_count": masked
    }

@router.get("/entities")
def list_entities(
    entity_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List extracted medical entities optionally filtered by type.
    """
    query = db.query(EntityNode)
    if entity_type:
        query = query.filter(EntityNode.entity_type == entity_type.upper())

    entities = query.all()
    allow_pii = (current_user.role in ["ADMINISTRATOR", "DOCTOR"])

    results = []
    for e in entities:
        item = e.to_dict()
        if not allow_pii and (e.is_pii or e.entity_type == "PATIENT"):
            item["name"] = f"[ANONYMIZED_{e.entity_type}]"
        results.append(item)

    return results

@router.post("/traverse")
def traverse_graph(
    req: TraversalRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Perform multi-hop reasoning traversal across connected medical entities.
    """
    traversal = traverse_multi_hop(
        start_entities=req.start_entities,
        max_depth=req.max_depth,
        document_id=req.document_id
    )

    allow_pii = (current_user.role in ["ADMINISTRATOR", "DOCTOR"])
    nodes, edges, paths, masked = privacy_engine.filter_graph_for_privacy(
        nodes=traversal["nodes"],
        edges=traversal["edges"],
        graph_paths=traversal.get("paths_text", []),
        allow_pii_view=allow_pii
    )

    return {
        **traversal,
        "nodes": nodes,
        "edges": edges,
        "paths_text": paths,
        "pii_masked": not allow_pii,
        "masked_count": masked
    }
