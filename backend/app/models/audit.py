from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime

from backend.app.core.database import Base

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    username = Column(String(50), nullable=False)
    user_role = Column(String(50), nullable=False)
    action = Column(String(50), nullable=False)  # QUERY, RETRIEVE, UPLOAD, DELETE, POLICY_CHANGE, LOGIN
    query_text = Column(Text, nullable=True)
    access_decision = Column(String(20), nullable=False)  # PERMIT, PARTIAL, DENY
    retrieval_strategy = Column(String(50), nullable=True)  # VECTOR, GRAPH, HYBRID_ADAPTIVE
    documents_accessed = Column(Text, nullable=True)  # JSON or comma-separated document IDs
    entities_filtered = Column(Integer, default=0, nullable=False)
    ip_address = Column(String(50), nullable=True)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "user_role": self.user_role,
            "action": self.action,
            "query_text": self.query_text,
            "access_decision": self.access_decision,
            "retrieval_strategy": self.retrieval_strategy,
            "documents_accessed": self.documents_accessed,
            "entities_filtered": self.entities_filtered,
            "ip_address": self.ip_address,
            "details": self.details,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None
        }
