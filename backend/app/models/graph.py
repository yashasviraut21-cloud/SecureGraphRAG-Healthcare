from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey

from backend.app.core.database import Base

class EntityNode(Base):
    __tablename__ = "entity_nodes"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), index=True, nullable=False)
    entity_type = Column(String(50), nullable=False)  # PATIENT, DISEASE, SYMPTOM, MEDICATION, LAB_TEST, etc.
    is_pii = Column(Boolean, default=False, nullable=False)
    confidence = Column(Float, default=1.0, nullable=False)
    chunk_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "document_id": self.document_id,
            "name": self.name,
            "entity_type": self.entity_type,
            "is_pii": self.is_pii,
            "confidence": self.confidence,
            "chunk_id": self.chunk_id,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

class RelationshipEdge(Base):
    __tablename__ = "relationship_edges"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    source_node = Column(String(200), index=True, nullable=False)
    target_node = Column(String(200), index=True, nullable=False)
    relation_type = Column(String(50), nullable=False)  # HAS_SYMPTOM, DIAGNOSED_WITH, PRESCRIBED, etc.
    confidence = Column(Float, default=1.0, nullable=False)
    is_inferred = Column(Boolean, default=False, nullable=False)
    chunk_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "document_id": self.document_id,
            "source_node": self.source_node,
            "target_node": self.target_node,
            "relation_type": self.relation_type,
            "confidence": self.confidence,
            "is_inferred": self.is_inferred,
            "chunk_id": self.chunk_id,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
