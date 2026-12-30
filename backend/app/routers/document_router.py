from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pathlib import Path

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_roles
from backend.app.models.user import User, RoleEnum
from backend.app.models.document import Document, Chunk
from backend.app.models.audit import AuditLog
from backend.app.services.document_service import process_document
from backend.app.services.vector_service import vector_store
from backend.app.services.knowledge_graph_service import get_graph_data

router = APIRouter(
    prefix="/documents",
    tags=["Healthcare Document Processing"]
)

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    department: str = Form("General"),
    sensitivity: Optional[str] = Form(None),
    patient_identifier: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Upload and process a healthcare PDF document:
    Extract text, chunk, extract medical entities/relationships, construct knowledge graph,
    and persist metadata in SQLite.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF documents are accepted."
        )

    file_bytes = await file.read()

    if len(file_bytes) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 15 MB threshold."
        )

    if not file_bytes.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="File is not a valid PDF format."
        )

    try:
        user_id = current_user.id if current_user else None
        result = process_document(
            file_bytes=file_bytes,
            filename=file.filename,
            owner_id=user_id,
            department=department,
            sensitivity_level=sensitivity,
            patient_identifier=patient_identifier,
            db=db
        )

        # Update vector index with newly processed chunks
        vector_store.build_index_from_db()

        # Audit log the upload
        if current_user:
            audit = AuditLog(
                user_id=current_user.id,
                username=current_user.username,
                user_role=current_user.role,
                action="DOCUMENT_UPLOAD",
                access_decision="PERMIT",
                documents_accessed=result["document_id"],
                details=f"Uploaded '{file.filename}', {result['total_chunks']} chunks, sensitivity {result['sensitivity_level']}"
            )
            db.add(audit)
            db.commit()

        return {
            "status": "success",
            "message": "Document ingested and knowledge graph generated successfully",
            "document_id": result["document_id"],
            "filename": result["filename"],
            "text_length": result["text_length"],
            "total_chunks": result["total_chunks"],
            "sensitivity_level": result["sensitivity_level"],
            "department": result["department"],
            "patient_identifier": result["patient_identifier"],
            "graph_summary": result["graph_summary"],
            "extracted_text": result["extracted_text"],
            "chunks": result["chunks"]
        }

    except ValueError as val_err:
        raise HTTPException(status_code=422, detail=str(val_err))
    except Exception as err:
        print(f"Error processing document: {err}")
        raise HTTPException(status_code=500, detail=f"Document processing failed: {str(err)}")

@router.get("")
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List healthcare documents available according to the user's role and clearance.
    """
    query = db.query(Document)

    # Patient isolation
    if current_user.role == RoleEnum.PATIENT.value:
        query = query.filter(Document.patient_identifier == current_user.patient_mrn)
    elif current_user.role == RoleEnum.RESEARCHER.value:
        query = query.filter(Document.sensitivity_level.in_(["PUBLIC", "INTERNAL"]))

    documents = query.order_by(Document.created_at.desc()).all()
    return [d.to_dict() for d in documents]

@router.get("/{document_id}")
def get_document_details(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve document metadata and text chunks.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    chunks = db.query(Chunk).filter(Chunk.document_id == document_id).order_by(Chunk.chunk_index.asc()).all()

    return {
        "document": doc.to_dict(),
        "chunks": [c.to_dict() for c in chunks]
    }

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([RoleEnum.ADMINISTRATOR.value]))
):
    """
    Delete a document and its associated chunks and graphs (Administrator only).
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    # Remove files
    Path(doc.storage_path).unlink(missing_ok=True)
    Path(doc.processed_text_path).unlink(missing_ok=True)
    if doc.graphml_path:
        Path(doc.graphml_path).unlink(missing_ok=True)

    db.delete(doc)
    db.commit()

    # Rebuild vector index
    vector_store.build_index_from_db()

    return {"status": "success", "message": f"Document {document_id} deleted successfully"}

@router.get("/{document_id}/graph")
def get_document_graph(
    document_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve the visual knowledge graph for a specific document.
    """
    return get_graph_data(document_id=document_id)
