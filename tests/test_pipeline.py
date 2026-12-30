import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.database import SessionLocal
from backend.app.models.user import User
from backend.app.services.document_service import process_document
from backend.app.services.vector_service import vector_store
from backend.app.services.knowledge_graph_service import get_graph_data, traverse_multi_hop
from backend.app.services.adaptive_retrieval_service import adaptive_retrieval_service
from backend.app.services.llm_service import llm_service
from backend.app.services.verification_service import verification_service
from backend.app.services.privacy_service import privacy_engine
from backend.app.models.audit import AuditLog

def run_integration_tests():
    print("==================================================")
    print("RUNNING SECUREGRAPHRAG FULL PIPELINE INTEGRATION TEST")
    print("==================================================")

    db = SessionLocal()
    try:
        # 1. Fetch test users
        dr = db.query(User).filter(User.username == "dr_smith").first()
        res = db.query(User).filter(User.username == "researcher_lee").first()
        assert dr is not None and res is not None, "Test users dr_smith and researcher_lee must exist"
        print("[OK] Step 1: User verification passed.")

        # 2. Ingest sample document if sample PDF exists
        sample_pdfs = list((PROJECT_ROOT / "datasets" / "uploads").glob("*.pdf"))
        doc_id = "test-doc-001"
        if sample_pdfs:
            pdf_path = sample_pdfs[0]
            print(f"Ingesting test PDF: {pdf_path.name}...")
            ingest_res = process_document(
                file_bytes=pdf_path.read_bytes(),
                filename=pdf_path.name,
                owner_id=dr.id,
                department="Oncology",
                sensitivity_level="INTERNAL",
                patient_identifier="TEST-0001",
                db=db
            )
            doc_id = ingest_res["document_id"]
            print(f"[OK] Step 2: Document ingested successfully (ID: {doc_id}, Chunks: {ingest_res['total_chunks']})")

        # 3. Vector indexing
        idx_res = vector_store.build_index_from_db()
        assert vector_store.is_fitted, "Vector store must be fitted"
        print(f"[OK] Step 3: Vector store indexed {idx_res['indexed_chunks']} chunks.")

        # 4. Knowledge graph querying
        kg_data = get_graph_data()
        assert kg_data["total_nodes"] > 0, "Global knowledge graph must have nodes"
        print(f"[OK] Step 4: Knowledge graph loaded ({kg_data['total_nodes']} nodes, {kg_data['total_edges']} edges).")

        # 5. Multi-hop traversal test
        sample_node = kg_data["nodes"][0]["name"]
        traversal = traverse_multi_hop([sample_node], max_depth=2)
        print(f"[OK] Step 5: Multi-hop traversal starting from '{sample_node}' visited {traversal['total_nodes_visited']} nodes.")

        # 6. Adaptive Retrieval Test - Doctor (Full Clinical Access with Raw PII)
        query = "What laboratory tests were conducted and what was the patient's fasting glucose?"
        retrieval_dr = adaptive_retrieval_service.retrieve(query, user=dr, access_purpose="TREATMENT", db=db)
        assert retrieval_dr["decision"] == "PERMIT", "Doctor query must be permitted"
        assert retrieval_dr["pii_protected"] is False, "Doctor clinical access should permit unmasked clinical identifiers"
        print(f"[OK] Step 6: Doctor retrieval PERMITTED (Strategy: {retrieval_dr['strategy_used']}, PII Protected: {retrieval_dr['pii_protected']})")

        # 7. Adaptive Retrieval Test - Researcher (Mandatory PII Masking & Cohort Privacy)
        patient_query = "Who is Synthetic Patient A and what clinical review was attended?"
        retrieval_res = adaptive_retrieval_service.retrieve(patient_query, user=res, access_purpose="RESEARCH", db=db)
        assert retrieval_res["decision"] == "PERMIT", "Researcher query must be permitted for cohort analysis"
        assert retrieval_res["pii_protected"] is True, "Researcher query MUST have PII protection active"
        assert "[REDACTED" in retrieval_res["secure_context"] or "[ANONYMIZED" in retrieval_res["secure_context"], "PII must be masked in researcher context"
        assert "Synthetic Patient A" not in retrieval_res["secure_context"], "Raw patient name must NOT appear in researcher context"
        print(f"[OK] Step 7: Researcher retrieval enforced privacy (PII Protected: {retrieval_res['pii_protected']}, Redactions: {retrieval_res['total_redactions']})")

        # 8. Answer Generation & Verification
        answer_data = llm_service.generate_answer(
            query=query,
            secure_context=retrieval_dr["secure_context"],
            retrieval_strategy=retrieval_dr["strategy_used"],
            pii_protected=retrieval_dr["pii_protected"]
        )
        assert len(answer_data["answer"]) > 50, "Answer must be generated"
        verif = verification_service.verify_answer(answer_data["answer"], retrieval_dr["secure_context"])
        print(f"[OK] Step 8: Answer generated ({answer_data['model_used']}) & Verified (Status: {verif['verification_status']}, Score: {verif['evidence_coverage_score']})")

        # 9. Audit Log Verification
        logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(2).all()
        assert len(logs) > 0, "Audit logs must record retrieval events"
        print(f"[OK] Step 9: Security audit logging verified (Recent Action: {logs[0].action}, Decision: {logs[0].access_decision})")

        print("==================================================")
        print("ALL SECUREGRAPHRAG BACKEND INTEGRATION TESTS PASSED 100%!")
        print("==================================================")

    finally:
        db.close()

if __name__ == "__main__":
    run_integration_tests()
