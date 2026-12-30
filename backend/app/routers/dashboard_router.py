from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.user import User
from backend.app.models.document import Document, Chunk
from backend.app.models.graph import EntityNode, RelationshipEdge
from backend.app.models.audit import AuditLog
from backend.app.models.policy import AccessPolicy

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard Statistics"]
)

@router.get("/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve real-time aggregate statistics for the main dashboard.
    """
    total_docs = db.query(Document).count()
    total_chunks = db.query(Chunk).count()
    total_entities = db.query(EntityNode).count()
    total_relationships = db.query(RelationshipEdge).count()
    total_queries = db.query(AuditLog).filter(AuditLog.action.in_(["QUERY_RETRIEVAL", "QUERY"])).count()
    total_policies = db.query(AccessPolicy).count()

    # Retrieval strategy distribution
    strategy_counts = db.query(
        AuditLog.retrieval_strategy,
        func.count(AuditLog.id)
    ).filter(AuditLog.retrieval_strategy.isnot(None)).group_by(AuditLog.retrieval_strategy).all()

    strategy_dist = {s or "OTHER": count for s, count in strategy_counts}

    # Access decisions breakdown
    decision_counts = db.query(
        AuditLog.access_decision,
        func.count(AuditLog.id)
    ).group_by(AuditLog.access_decision).all()

    decision_dist = {d: count for d, count in decision_counts}

    # Entity types breakdown
    entity_counts = db.query(
        EntityNode.entity_type,
        func.count(EntityNode.id)
    ).group_by(EntityNode.entity_type).all()

    entity_dist = [{"type": t, "count": count} for t, count in entity_counts]

    # Recent activity
    recent_logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(8).all()

    return {
        "summary": {
            "total_documents": total_docs,
            "total_chunks": total_chunks,
            "total_entities": total_entities,
            "total_relationships": total_relationships,
            "total_queries": total_queries,
            "total_policies": total_policies
        },
        "strategy_distribution": strategy_dist,
        "decision_distribution": decision_dist,
        "entity_distribution": entity_dist,
        "recent_activity": [l.to_dict() for l in recent_logs]
    }
