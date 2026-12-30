
from typing import Optional, List, Dict, Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.user import User

from backend.app.services.adaptive_retrieval_service import (
    adaptive_retrieval_service
)
from backend.app.services.llm_service import llm_service
from backend.app.services.verification_service import (
    verification_service
)


router = APIRouter(
    prefix="/chat",
    tags=["Healthcare Knowledge Retrieval & Chat"]
)


class HealthcareQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)

    access_purpose: Literal[
        "TREATMENT",
        "RESEARCH",
        "AUDIT",
        "ADMINISTRATION"
    ] = "RESEARCH"

    top_k: int = Field(default=5, ge=1, le=20)
    max_depth: int = Field(default=2, ge=1, le=4)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Query cannot be empty.")

        return value


class HealthcareQueryResponse(BaseModel):
    query: str
    answer: str

    retrieval_strategy: str
    strategy_rationale: str

    access_decision: str
    matched_policy: Optional[str] = None

    retrieved_chunk_count: int
    graph_node_count: int
    graph_edge_count: int
    graph_path_count: int

    pii_protected: bool
    total_redactions: int

    verification_status: str
    evidence_coverage_score: float
    verification_summary: str
    verification_method: str
    claim_results: List[Dict[str, Any]]

    model_used: str
    api_connected: bool

    disclaimer: str


@router.post(
    "/query",
    response_model=HealthcareQueryResponse
)
def execute_healthcare_query(
    req: HealthcareQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Complete SecureGraphRAG healthcare query pipeline.

    1. ABAC authorization
    2. Authorized document selection
    3. Adaptive vector and graph retrieval
    4. Privacy filtering and secure context construction
    5. LLM answer generation
    6. Evidence-based claim verification
    7. Audit logging through the retrieval service
    """

    # Step 1: Adaptive retrieval and access control
    retrieval_result = adaptive_retrieval_service.retrieve(
        query=req.query,
        user=current_user,
        access_purpose=req.access_purpose,
        top_k=req.top_k,
        max_depth=req.max_depth,
        db=db
    )

    decision = retrieval_result.get("decision", "ERROR")

    # Step 2: Handle denied or failed retrieval
    if decision == "DENY":
        return HealthcareQueryResponse(
            query=req.query,
            answer="Access denied by the healthcare privacy policy.",
            retrieval_strategy="NONE",
            strategy_rationale="The ABAC policy denied this request.",
            access_decision="DENY",
            matched_policy=None,
            retrieved_chunk_count=0,
            graph_node_count=0,
            graph_edge_count=0,
            graph_path_count=0,
            pii_protected=True,
            total_redactions=0,
            verification_status="DENIED",
            evidence_coverage_score=0.0,
            verification_summary="No retrieval or answer generation was performed.",
            verification_method="NOT_APPLICABLE",
            claim_results=[],
            model_used="none",
            api_connected=False,
            disclaimer="Access was denied by the SecureGraphRAG privacy engine."
        )

    if decision != "PERMIT":
        raise HTTPException(
            status_code=500,
            detail="The retrieval pipeline could not complete the request."
        )

    secure_context = retrieval_result.get("secure_context", "")

    # Step 3: Do not generate answers without authorized evidence
    if not secure_context.strip():
        return HealthcareQueryResponse(
            query=req.query,
            answer=(
                "No authorized supporting evidence was found "
                "for this query."
            ),
            retrieval_strategy=retrieval_result.get(
                "strategy_used", "NONE"
            ),
            strategy_rationale=retrieval_result.get(
                "strategy_rationale",
                "No supporting evidence was available."
            ),
            access_decision="PERMIT",
            matched_policy=retrieval_result.get("matched_policy"),
            retrieved_chunk_count=len(
                retrieval_result.get("retrieved_chunks", [])
            ),
            graph_node_count=len(
                retrieval_result.get("graph_nodes", [])
            ),
            graph_edge_count=len(
                retrieval_result.get("graph_edges", [])
            ),
            graph_path_count=len(
                retrieval_result.get("graph_paths", [])
            ),
            pii_protected=retrieval_result.get(
                "pii_protected", True
            ),
            total_redactions=retrieval_result.get(
                "total_redactions", 0
            ),
            verification_status="NO_EVIDENCE",
            evidence_coverage_score=0.0,
            verification_summary=(
                "Answer generation was skipped because "
                "no authorized evidence was retrieved."
            ),
            verification_method="NOT_APPLICABLE",
            claim_results=[],
            model_used="none",
            api_connected=False,
            disclaimer=(
                "SecureGraphRAG is a research prototype. "
                "It does not provide autonomous medical diagnosis "
                "or treatment recommendations."
            )
        )

    # Step 4: Generate an answer using only secure context
    llm_result = llm_service.generate_answer(
        query=req.query,
        secure_context=secure_context,
        retrieval_strategy=retrieval_result.get(
            "strategy_used", "HYBRID_ADAPTIVE"
        ),
        pii_protected=retrieval_result.get(
            "pii_protected", True
        )
    )

    answer = llm_result.get(
        "answer",
        "Answer generation was unsuccessful."
    )

    # Step 5: Verify generated claims against retrieved evidence
    verification_result = verification_service.verify_answer(
        answer=answer,
        secure_context=secure_context
    )

    return HealthcareQueryResponse(
        query=req.query,
        answer=answer,
        retrieval_strategy=retrieval_result.get(
            "strategy_used", "UNKNOWN"
        ),
        strategy_rationale=retrieval_result.get(
            "strategy_rationale", ""
        ),
        access_decision=decision,
        matched_policy=retrieval_result.get("matched_policy"),
        retrieved_chunk_count=len(
            retrieval_result.get("retrieved_chunks", [])
        ),
        graph_node_count=len(
            retrieval_result.get("graph_nodes", [])
        ),
        graph_edge_count=len(
            retrieval_result.get("graph_edges", [])
        ),
        graph_path_count=len(
            retrieval_result.get("graph_paths", [])
        ),
        pii_protected=retrieval_result.get(
            "pii_protected", True
        ),
        total_redactions=retrieval_result.get(
            "total_redactions", 0
        ),
        verification_status=verification_result.get(
            "verification_status", "UNVERIFIED"
        ),
        evidence_coverage_score=verification_result.get(
            "evidence_coverage_score", 0.0
        ),
        verification_summary=verification_result.get(
            "summary", ""
        ),
        verification_method=verification_result.get(
            "verification_method",
            "UNKNOWN"
        ),
        claim_results=verification_result.get(
            "claim_results", []
        ),
        model_used=llm_result.get("model_used", "unknown"),
        api_connected=llm_result.get("api_connected", False),
        disclaimer=llm_result.get(
            "disclaimer",
            "Research prototype; not a substitute for professional medical advice."
        )
    )
