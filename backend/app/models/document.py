import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from backend.app.core.database import Base

class SensitivityLevel(str, enum.Enum):
    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    RESTRICTED = "RESTRICTED"
    CONFIDENTIAL = "CONFIDENTIAL"

class Document(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_name = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=False, default=0)
    text_length = Column(Integer, nullable=False, default=0)
    total_chunks = Column(Integer, nullable=False, default=0)
    sensitivity_level = Column(String(20), default=SensitivityLevel.INTERNAL.value, nullable=False)
    department = Column(String(50), default="General", nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    patient_identifier = Column(String(50), nullable=True)  # MRN or synthetic patient ID
    storage_path = Column(String(500), nullable=False)
    processed_text_path = Column(String(500), nullable=False)
    graphml_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "original_name": self.original_name,
            "file_size": self.file_size,
            "text_length": self.text_length,
            "total_chunks": self.total_chunks,
            "sensitivity_level": self.sensitivity_level,
            "department": self.department,
            "owner_id": self.owner_id,
            "patient_identifier": self.patient_identifier,
            "storage_path": self.storage_path,
            "processed_text_path": self.processed_text_path,
            "graphml_path": self.graphml_path,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(String(36), primary_key=True, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    start_char = Column(Integer, default=0)
    end_char = Column(Integer, default=0)
    sensitivity_level = Column(String(20), default=SensitivityLevel.INTERNAL.value, nullable=False)
    contains_pii = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    document = relationship("Document", back_populates="chunks")

    def to_dict(self):
        return {
            "id": self.id,
            "document_id": self.document_id,
            "chunk_index": self.chunk_index,
            "text": self.text,
            "start_char": self.start_char,
            "end_char": self.end_char,
            "sensitivity_level": self.sensitivity_level,
            "contains_pii": self.contains_pii,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
