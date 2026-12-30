
from typing import Dict, List, Any, Optional

from sqlalchemy.orm import Session

from backend.app.core.database import SessionLocal
from backend.app.models.user import User
from backend.app.models.document import Document

from backend.app.services.vector_service import vector_store
from backend.app.services.knowledge_graph_service import traverse_multi_hop
from backend.app.services.entity_extraction_service import extract_entities
from backend.app.services.privacy_service import privacy_engine


class AdaptiveGraphRAGService:
    """
    Adaptive Privacy-aware Graph Retrieval (APGR).

    Performs:
    1. ABAC policy evaluation
    2. Authorized document selection
    3. Adaptive vector and graph retrieval
    4. Document-scoped graph traversal
    5. PII protection
    6. Secure context construction
    7. Audit logging
    """

    # =========================================================
    # 1. QUERY ANALYSIS
    # =========================================================

    def analyze_query(self, query: str) -> Dict[str, Any]:

        entities = extract_entities(query)

        if not isinstance(entities, list):
            entities = []

        entity_names = []

        for entity in entities:

            if not isinstance(entity, dict):
                continue

            name = entity.get("name")

            if isinstance(name, str) and name.strip():
                entity_names.append(name.strip())

        entity_names = list(dict.fromkeys(entity_names))

        lower_q = query.lower()

        relational_keywords = [
            "relat", "connect", "link", "between", "path", "hop",
            "contain", "include", "attend", "diagnos", "prescrib",
            "associat", "which test", "what panel", "what symptom",
            "who", "whom"
        ]

        semantic_keywords = [
            "explain", "describe", "summary", "summarize",
            "overview", "guideline", "notice", "disclaimer",
            "definition", "purpose", "why"
        ]

        is_relational = (
            any(keyword in lower_q for keyword in relational_keywords)
            or len(entity_names) >= 2
        )

        is_semantic = any(
            keyword in lower_q
            for keyword in semantic_keywords
        )

        if is_relational and not is_semantic and entity_names:

            strategy = "GRAPH_ONLY"

            rationale = (
                "The query focuses on entity relationships "
                "and structural connections."
            )

        elif is_semantic and not is_relational:

            strategy = "VECTOR_ONLY"

            rationale = (
                "The query requests descriptive or conceptual "
                "information suited to semantic retrieval."
            )

        else:

            strategy = "HYBRID_ADAPTIVE"

            rationale = (
                "The query may require both semantic document "
                "retrieval and structured graph reasoning."
            )

        return {
            "query": query,
            "detected_entities": entities,
            "entity_names": entity_names,
            "strategy": strategy,
            "rationale": rationale
        }

    # =========================================================
    # 2. AUTHORIZED DOCUMENT SELECTION
    # =========================================================

    def _get_authorized_documents(
        self,
        db: Session,
        policy_decision: Dict[str, Any]
    ) -> List[Document]:

        allowed_sensitivities = policy_decision.get(
            "allowed_sensitivities", []
        )

        target_department = policy_decision.get(
            "target_department"
        )

        patient_mrn = policy_decision.get(
            "patient_isolation_mrn"
        )

        if not allowed_sensitivities:
            return []

        query = db.query(Document).filter(
            Document.sensitivity_level.in_(
                allowed_sensitivities
            )
        )

        if target_department and target_department != "*":

            query = query.filter(
                Document.department == target_department
            )

        if patient_mrn is not None:

            query = query.filter(
                Document.patient_identifier == patient_mrn
            )

        return query.all()

    # =========================================================
    # 3. SAFE ENTITY OUTPUT
    # =========================================================

    def _safe_detected_entities(
        self,
        entities: List[Dict[str, Any]],
        allow_pii: bool
    ) -> List[Dict[str, Any]]:

        safe_entities = []

        for entity in entities:

            if not isinstance(entity, dict):
                continue

            entity_copy = dict(entity)

            is_pii = bool(
                entity_copy.get("is_pii", False)
            )

            if is_pii and not allow_pii:
                continue

            if not allow_pii:

                for key, value in list(entity_copy.items()):

                    if isinstance(value, str):

                        entity_copy[key] = (
                            privacy_engine.mask_pii(value)[0]
                        )

            safe_entities.append(entity_copy)

        return safe_entities

    # =========================================================
    # 4. ADAPTIVE PRIVACY-AWARE RETRIEVAL
    # =========================================================

    def retrieve(
        self,
        query: str,
        user: User,
        access_purpose: str = "RESEARCH",
        top_k: int = 5,
        max_depth: int = 2,
        db: Optional[Session] = None
    ) -> Dict[str, Any]:

        should_close_db = False

        if db is None:

            db = SessionLocal()
            should_close_db = True

        try:

            # -------------------------------------------------
            # STEP 1: Sanitize query for audit logging
            # -------------------------------------------------

            safe_query = privacy_engine.mask_pii(
                query or ""
            )[0]

            # -------------------------------------------------
            # STEP 2: Evaluate ABAC policy
            # -------------------------------------------------

            policy_decision = (
                privacy_engine.evaluate_abac_policy(
                    user=user,
                    access_purpose=access_purpose,
                    db=db
                )
            )

            if policy_decision.get("decision") != "PERMIT":

                privacy_engine.log_audit_event(
                    user=user,
                    action="RETRIEVAL_DENIED",
                    access_decision="DENY",
                    query_text=safe_query,
                    details=policy_decision.get(
                        "reason",
                        "ABAC policy denied access."
                    ),
                    db=db
                )

                return {
                    "decision": "DENY",
                    "reason": policy_decision.get("reason"),
                    "strategy_used": "NONE",
                    "retrieved_chunks": [],
                    "graph_nodes": [],
                    "graph_edges": [],
                    "graph_paths": [],
                    "secure_context": "",
                    "total_redactions": 0,
                    "pii_protected": True
                }

            allowed_sensitivities = (
                policy_decision.get(
                    "allowed_sensitivities", []
                )
            )

            allow_pii = bool(
                policy_decision.get("allow_pii_view", False)
            )

            # -------------------------------------------------
            # STEP 3: Get authorized documents
            # -------------------------------------------------

            authorized_documents = (
                self._get_authorized_documents(
                    db=db,
                    policy_decision=policy_decision
                )
            )

            authorized_document_ids = {
                document.id
                for document in authorized_documents
            }

            if not authorized_document_ids:

                privacy_engine.log_audit_event(
                    user=user,
                    action="QUERY_RETRIEVAL",
                    access_decision="PERMIT",
                    query_text=safe_query,
                    documents_accessed=[],
                    details=(
                        "ABAC policy permitted access, but no "
                        "matching authorized documents were found."
                    ),
                    db=db
                )

                return {
                    "decision": "PERMIT",
                    "strategy_used": "NONE",
                    "strategy_rationale": (
                        "No documents matched the user's access policy."
                    ),
                    "detected_entities": [],
                    "authorized_document_count": 0,
                    "documents_accessed": [],
                    "retrieved_chunks": [],
                    "graph_nodes": [],
                    "graph_edges": [],
                    "graph_paths": [],
                    "secure_context": "",
                    "total_redactions": 0,
                    "pii_protected": not allow_pii,
                    "matched_policy": policy_decision.get(
                        "matched_policy"
                    )
                }

            # -------------------------------------------------
            # STEP 4: Analyze query
            # -------------------------------------------------

            analysis = self.analyze_query(query)

            strategy = analysis["strategy"]

            entity_names = analysis["entity_names"]

            retrieved_chunks = []
            graph_nodes = []
            graph_edges = []
            graph_paths = []

            graph_masked_count = 0

            # -------------------------------------------------
            # STEP 5: Authorized vector retrieval
            # -------------------------------------------------

            if strategy in [
                "VECTOR_ONLY",
                "HYBRID_ADAPTIVE"
            ]:

                indexed_count = len(
                    vector_store.metadata
                )

                if indexed_count > 0:

                    candidate_chunks = vector_store.search(
                        query=query,
                        top_k=indexed_count,
                        allowed_sensitivities=(
                            allowed_sensitivities
                        ),
                        allowed_department=(
                            policy_decision.get(
                                "target_department"
                            )
                        ),
                        patient_identifier=(
                            policy_decision.get(
                                "patient_isolation_mrn"
                            )
                        )
                    )

                    # Enforce the authorized document allow-list.
                    retrieved_chunks = [
                        chunk
                        for chunk in candidate_chunks
                        if chunk.get("document_id")
                        in authorized_document_ids
                    ][:max(1, top_k)]

            # -------------------------------------------------
            # STEP 6: Identify graph search entities
            # -------------------------------------------------

            search_entities = list(entity_names)

            if not search_entities and retrieved_chunks:

                for chunk in retrieved_chunks[:2]:

                    chunk_entities = extract_entities(
                        chunk.get("text", "")
                    )

                    if not isinstance(chunk_entities, list):
                        continue

                    for entity in chunk_entities:

                        if not isinstance(entity, dict):
                            continue

                        name = entity.get("name")

                        if isinstance(name, str) and name.strip():

                            search_entities.append(
                                name.strip()
                            )

                search_entities = list(
                    dict.fromkeys(search_entities)
                )[:10]

            # -------------------------------------------------
            # STEP 7: Document-scoped graph retrieval
            # -------------------------------------------------

            if (
                strategy in [
                    "GRAPH_ONLY",
                    "HYBRID_ADAPTIVE"
                ]
                and search_entities
            ):

                for document_id in authorized_document_ids:

                    traversal_result = traverse_multi_hop(
                        start_entities=search_entities,
                        max_depth=max_depth,
                        document_id=document_id
                    )

                    raw_nodes = traversal_result.get(
                        "nodes", []
                    )

                    raw_edges = traversal_result.get(
                        "edges", []
                    )

                    raw_paths = traversal_result.get(
                        "paths_text", []
                    )

                    # Enforce document boundaries.
                    raw_nodes = [
                        node
                        for node in raw_nodes
                        if node.get("document_id") == document_id
                    ]

                    raw_edges = [
                        edge
                        for edge in raw_edges
                        if edge.get("document_id") == document_id
                    ]

                    # Apply graph privacy filtering.
                    (
                        auth_nodes,
                        auth_edges,
                        auth_paths,
                        masked_count
                    ) = privacy_engine.filter_graph_for_privacy(
                        nodes=raw_nodes,
                        edges=raw_edges,
                        graph_paths=raw_paths,
                        allow_pii_view=allow_pii
                    )

                    graph_nodes.extend(auth_nodes)
                    graph_edges.extend(auth_edges)
                    graph_paths.extend(auth_paths)

                    graph_masked_count += masked_count

            # -------------------------------------------------
            # STEP 8: Remove duplicate graph evidence
            # -------------------------------------------------

            unique_nodes = {}

            for node in graph_nodes:

                node_key = (
                    node.get("document_id"),
                    node.get("id") or node.get("name")
                )

                unique_nodes[node_key] = node

            graph_nodes = list(
                unique_nodes.values()
            )

            unique_edges = {}

            for edge in graph_edges:

                edge_key = (
                    edge.get("document_id"),
                    edge.get("source"),
                    edge.get("relation"),
                    edge.get("target")
                )

                unique_edges[edge_key] = edge

            graph_edges = list(
                unique_edges.values()
            )

            graph_paths = list(
                dict.fromkeys(graph_paths)
            )

            # -------------------------------------------------
            # STEP 9: Construct secure LLM context
            # -------------------------------------------------

            secure_context_data = (
                privacy_engine.construct_secure_context(
                    vector_chunks=retrieved_chunks,
                    graph_paths=graph_paths,
                    allow_pii_view=allow_pii
                )
            )

            # -------------------------------------------------
            # STEP 10: Prepare audit information
            # -------------------------------------------------

            documents_accessed = sorted(
                {
                    chunk["document_id"]
                    for chunk in retrieved_chunks
                    if chunk.get("document_id")
                }
                |
                {
                    node["document_id"]
                    for node in graph_nodes
                    if node.get("document_id")
                }
            )

            total_redactions = (
                secure_context_data.get(
                    "total_redactions", 0
                )
                + graph_masked_count
            )

            privacy_engine.log_audit_event(
                user=user,
                action="QUERY_RETRIEVAL",
                access_decision="PERMIT",
                query_text=safe_query,
                retrieval_strategy=strategy,
                documents_accessed=documents_accessed,
                entities_filtered=total_redactions,
                details=(
                    f"Policy: {policy_decision.get('matched_policy')} | "
                    f"Authorized documents: "
                    f"{len(authorized_documents)} | "
                    f"PII permission: {allow_pii}"
                ),
                db=db
            )

            # -------------------------------------------------
            # STEP 11: Return retrieval result
            # -------------------------------------------------

            return {
                "decision": "PERMIT",

                "strategy_used": strategy,

                "strategy_rationale": analysis["rationale"],

                "detected_entities": (
                    self._safe_detected_entities(
                        analysis["detected_entities"],
                        allow_pii
                    )
                ),

                "authorized_document_count": len(
                    authorized_documents
                ),

                "documents_accessed": documents_accessed,

                "retrieved_chunks": (
                    secure_context_data["sanitized_chunks"]
                ),

                "graph_nodes": graph_nodes,

                "graph_edges": graph_edges,

                "graph_paths": (
                    secure_context_data["sanitized_graph_paths"]
                ),

                "secure_context": (
                    secure_context_data["context_text"]
                ),

                "total_redactions": total_redactions,

                "pii_protected": not allow_pii,

                "matched_policy": (
                    policy_decision.get("matched_policy")
                )
            }

        except Exception as e:

            db.rollback()

            print(
                f"Adaptive retrieval error: "
                f"{type(e).__name__}: {e}"
            )

            return {
                "decision": "ERROR",
                "reason": (
                    "Retrieval could not be completed safely."
                ),
                "strategy_used": "NONE",
                "retrieved_chunks": [],
                "graph_nodes": [],
                "graph_edges": [],
                "graph_paths": [],
                "secure_context": "",
                "total_redactions": 0,
                "pii_protected": True
            }

        finally:

            if should_close_db:
                db.close()


# =============================================================
# SINGLETON SERVICE INSTANCE
# =============================================================

adaptive_retrieval_service = AdaptiveGraphRAGService()
