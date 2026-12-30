import re
from pathlib import Path
from uuid import uuid4
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session

try:
    import pymupdf as fitz
except ImportError:
    import fitz

from backend.app.core.config import settings
from backend.app.core.database import SessionLocal
from backend.app.models.document import Document, Chunk, SensitivityLevel
from backend.app.services.knowledge_graph_service import build_knowledge_graph

UPLOAD_DIR = settings.UPLOAD_DIR
PROCESSED_DIR = settings.PROCESSED_DIR

def clean_text(text: str) -> str:
    """Normalize whitespace and remove non-printable control characters."""
    return re.sub(r"\s+", " ", text).strip()

def extract_pdf_text(file_bytes: bytes) -> str:
    """Extract full plaintext from uploaded PDF stream."""
    document = fitz.open(stream=file_bytes, filetype="pdf")
    try:
        pages = [page.get_text() for page in document]
        return clean_text(" ".join(pages))
    finally:
        document.close()

def split_into_chunks(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50
) -> List[Dict[str, Any]]:
    """
    Split text into chunks with character boundaries and PII detection.
    """
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap.")

    chunks = []
    start = 0
    chunk_index = 0

    # Common PII indicators
    pii_regex = re.compile(r"(patient label|patient name|mrn|record id|ssn|date of birth|dob)", re.IGNORECASE)

    while start < len(text):
        end = min(start + chunk_size, len(text))
        
        # Adjust end to nearest whitespace if not at end of text
        if end < len(text):
            last_space = text.rfind(" ", start, end)
            if last_space > start + (chunk_size // 2):
                end = last_space

        chunk_text = text[start:end].strip()
        if chunk_text:
            contains_pii = bool(pii_regex.search(chunk_text))
            chunks.append({
                "id": str(uuid4()),
                "index": chunk_index,
                "text": chunk_text,
                "start_char": start,
                "end_char": end,
                "contains_pii": contains_pii
            })
            chunk_index += 1

        start += max(1, (end - start) - overlap)

    return chunks

def classify_sensitivity(text: str, default_sensitivity: str = "INTERNAL") -> str:
    """
    Heuristically determine document sensitivity if not explicitly set.
    """
    lower = text.lower()
    if any(k in lower for k in ["top secret", "highly restricted", "classified"]):
        return SensitivityLevel.CONFIDENTIAL.value
    if any(k in lower for k in ["patient label", "medical record number", "mrn", "clinical notes"]):
        return SensitivityLevel.RESTRICTED.value
    if any(k in lower for k in ["public", "clinical guideline", "research paper", "abstract"]):
        return SensitivityLevel.PUBLIC.value
    return default_sensitivity

def process_document(
    file_bytes: bytes,
    filename: str,
    owner_id: Optional[int] = None,
    department: str = "General",
    sensitivity_level: Optional[str] = None,
    patient_identifier: Optional[str] = None,
    db: Optional[Session] = None
) -> Dict[str, Any]:
    """
    Ingest, clean, chunk, persist, and build knowledge graph for a medical PDF.
    """
    document_id = str(uuid4())
    saved_pdf = UPLOAD_DIR / f"{document_id}.pdf"
    saved_text = PROCESSED_DIR / f"{document_id}.txt"

    saved_pdf.write_bytes(file_bytes)

    try:
        extracted_text = extract_pdf_text(file_bytes)
        if not extracted_text:
            raise ValueError("No readable text found. Scanned or empty PDFs are not supported.")

        saved_text.write_text(extracted_text, encoding="utf-8")
        chunk_items = split_into_chunks(extracted_text)

        # Detect patient MRN from text if not provided
        if not patient_identifier:
            mrn_match = re.search(r"(?:Medical record number|Record ID|MRN)[:\s]+([A-Za-z0-9-]+)", extracted_text, re.IGNORECASE)
            if mrn_match:
                patient_identifier = mrn_match.group(1).strip()

        # Determine sensitivity
        effective_sensitivity = sensitivity_level or classify_sensitivity(extracted_text)

        # Save to SQLite Database
        should_close_db = False
        if db is None:
            db = SessionLocal()
            should_close_db = True

        doc_record = Document(
            id=document_id,
            filename=f"{document_id}.pdf",
            original_name=filename,
            file_size=len(file_bytes),
            text_length=len(extracted_text),
            total_chunks=len(chunk_items),
            sensitivity_level=effective_sensitivity,
            department=department,
            owner_id=owner_id,
            patient_identifier=patient_identifier,
            storage_path=str(saved_pdf),
            processed_text_path=str(saved_text),
            graphml_path=str(settings.GRAPH_DIR / f"{document_id}.graphml"),
            created_at=datetime.utcnow()
        )
        db.add(doc_record)

        for c in chunk_items:
            chunk_record = Chunk(
                id=c["id"],
                document_id=document_id,
                chunk_index=c["index"],
                text=c["text"],
                start_char=c["start_char"],
                end_char=c["end_char"],
                sensitivity_level=effective_sensitivity,
                contains_pii=c["contains_pii"],
                created_at=datetime.utcnow()
            )
            db.add(chunk_record)

        db.commit()

        # Build Knowledge Graph and sync nodes/edges
        graph_result = build_knowledge_graph(extracted_text, document_id, db=db)

        if should_close_db:
            db.close()

        return {
            "document_id": document_id,
            "filename": filename,
            "text_length": len(extracted_text),
            "total_chunks": len(chunk_items),
            "sensitivity_level": effective_sensitivity,
            "department": department,
            "patient_identifier": patient_identifier,
            "extracted_text": extracted_text,
            "chunks": [c["text"] for c in chunk_items],
            "chunk_objects": chunk_items,
            "graph_summary": {
                "nodes": graph_result["total_nodes"],
                "edges": graph_result["total_edges"]
            },
            "saved_pdf": str(saved_pdf),
            "saved_text": str(saved_text)
        }

    except Exception as e:
        saved_pdf.unlink(missing_ok=True)
        saved_text.unlink(missing_ok=True)
        raise e
