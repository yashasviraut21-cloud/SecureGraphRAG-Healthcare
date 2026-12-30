
import re
from typing import Dict, List, Any, Optional, Tuple

from sqlalchemy.orm import Session

from backend.app.models.user import User
from backend.app.models.policy import AccessPolicy
from backend.app.models.audit import AuditLog
from backend.app.core.database import SessionLocal


class PrivacyEngine:
    """
    Privacy and Security Engine for SecureGraphRAG Healthcare.

    Implements:
    1. Role-Based Access Control (RBAC)
    2. Attribute-Based Access Control (ABAC)
    3. PII detection and masking
    4. Knowledge graph privacy filtering
    5. Secure LLM context construction
    6. Security audit logging

    Research prototype. Requires additional security validation
    before production healthcare deployment.
    """

    def __init__(self):

        self.pii_patterns = [
            (
                re.compile(
                    r"Patient label:\s*(.*?)(?=\s+Age|\s*,|\n|$)",
                    re.IGNORECASE
                ),
                "[REDACTED_PATIENT_NAME]"
            ),
            (
                re.compile(
                    r"Patient Name:\s*(.*?)(?=\s+DOB|\s*,|\n|$)",
                    re.IGNORECASE
                ),
                "[REDACTED_PATIENT_NAME]"
            ),
            (
                re.compile(
                    r"\bSynthetic Patient\s+[A-Za-z0-9]+\b",
                    re.IGNORECASE
                ),
                "[REDACTED_PATIENT_NAME]"
            ),
            (
                re.compile(
                    r"Medical record number:\s*[A-Za-z0-9-]+",
                    re.IGNORECASE
                ),
                "Medical record number: [REDACTED_MRN]"
            ),
            (
                re.compile(
                    r"Record ID:\s*[A-Za-z0-9-]+",
                    re.IGNORECASE
                ),
                "Record ID: [REDACTED_RECORD_ID]"
            ),
            (
                re.compile(
                    r"MRN:\s*[A-Za-z0-9-]+",
                    re.IGNORECASE
                ),
                "MRN: [REDACTED_MRN]"
            ),
            (
                re.compile(
                    r"\bTEST-[A-Za-z0-9-]+\b",
                    re.IGNORECASE
                ),
                "[REDACTED_RECORD_ID]"
            ),
            (
                re.compile(
                    r"\b\d{3}-\d{2}-\d{4}\b"
                ),
                "[REDACTED_SSN]"
            ),
            (
                re.compile(
                    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
                ),
                "[REDACTED_EMAIL]"
            ),
            (
                re.compile(
                    r"(?<!\d)(?:\+?\d{1,3}[-.\s]?)?"
                    r"(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}(?!\d)"
                ),
                "[REDACTED_PHONE]"
            ),
            (
                re.compile(
                    r"\b\d{4}-\d{2}-\d{2}\b"
                ),
                "[REDACTED_DATE]"
            )
        ]

    # =========================================================
    # 1. RBAC + ABAC POLICY EVALUATION
    # =========================================================

    def evaluate_abac_policy(
        self,
        user,
        access_purpose="RESEARCH",
        db=None
    ) -> Dict[str, Any]:

        should_close_db = False

        if user is None:
            return {
                "decision": "DENY",
                "allowed_sensitivities": [],
                "allow_pii_view": False,
                "patient_isolation_mrn": None,
                "matched_policy": None,
                "reason": "Authentication is required."
            }

        if not getattr(user, "is_active", False):
            return {
                "decision": "DENY",
                "allowed_sensitivities": [],
                "allow_pii_view": False,
                "patient_isolation_mrn": None,
                "matched_policy": None,
                "reason": "User account is inactive."
            }

        clearance_rank = {
            "PUBLIC": 0,
            "STANDARD": 1,
            "CONFIDENTIAL": 2,
            "TOP_SECRET": 3
        }

        known_sensitivities = {
            "PUBLIC",
            "INTERNAL",
            "RESTRICTED",
            "CONFIDENTIAL"
        }

        user_clearance = str(
            user.clearance_level or ""
        ).upper()

        purpose = str(access_purpose or "").upper()
        user_role = str(user.role or "").upper()
        user_department = str(user.department or "").strip()

        if user_clearance not in clearance_rank:
            return {
                "decision": "DENY",
                "allowed_sensitivities": [],
                "allow_pii_view": False,
                "patient_isolation_mrn": None,
                "matched_policy": None,
                "reason": "Unknown user clearance level."
            }

        if user_role == "PATIENT" and not user.patient_mrn:
            return {
                "decision": "DENY",
                "allowed_sensitivities": [],
                "allow_pii_view": False,
                "patient_isolation_mrn": None,
                "matched_policy": None,
                "reason": "Patient account has no registered MRN."
            }

        try:

            if db is None:
                db = SessionLocal()
                should_close_db = True

            policies = (
                db.query(AccessPolicy)
                .filter(
                    AccessPolicy.is_active == True,
                    AccessPolicy.target_role.in_([user_role, "*"])
                )
                .all()
            )

            matching_policies = []

            for policy in policies:

                target_department = (
                    policy.target_department or "*"
                ).strip()

                if (
                    target_department != "*"
                    and target_department != user_department
                ):
                    continue

                allowed_purposes = {
                    item.strip().upper()
                    for item in (
                        policy.allowed_purposes or ""
                    ).split(",")
                    if item.strip()
                }

                if purpose not in allowed_purposes:
                    continue

                minimum_clearance = str(
                    policy.min_clearance or ""
                ).upper()

                if minimum_clearance not in clearance_rank:
                    continue

                if (
                    clearance_rank[user_clearance]
                    < clearance_rank[minimum_clearance]
                ):
                    continue

                matching_policies.append(policy)

            if not matching_policies:
                return {
                    "decision": "DENY",
                    "allowed_sensitivities": [],
                    "allow_pii_view": False,
                    "patient_isolation_mrn": None,
                    "matched_policy": None,
                    "reason": (
                        "No active policy matches the user's role, "
                        "department, purpose and clearance."
                    )
                }

            matching_policies.sort(
                key=lambda policy: (
                    policy.target_role == user_role,
                    policy.target_department != "*"
                ),
                reverse=True
            )

            selected_policy = matching_policies[0]

            allowed_sensitivities = [
                item.strip().upper()
                for item in (
                    selected_policy.allowed_sensitivities or ""
                ).split(",")
                if item.strip()
            ]

            if (
                not allowed_sensitivities
                or not set(allowed_sensitivities).issubset(
                    known_sensitivities
                )
            ):
                return {
                    "decision": "DENY",
                    "allowed_sensitivities": [],
                    "allow_pii_view": False,
                    "patient_isolation_mrn": None,
                    "matched_policy": selected_policy.name,
                    "reason": (
                        "Policy contains invalid or empty "
                        "sensitivity settings."
                    )
                }

            patient_mrn = (
                user.patient_mrn
                if user_role == "PATIENT"
                else None
            )

            return {
                "decision": "PERMIT",
                "allowed_sensitivities": allowed_sensitivities,
                "allow_pii_view": bool(
                    selected_policy.allow_pii_view
                ),
                "patient_isolation_mrn": patient_mrn,
                "matched_policy": selected_policy.name,
                "allowed_purposes": [
                    item.strip().upper()
                    for item in (
                        selected_policy.allowed_purposes or ""
                    ).split(",")
                    if item.strip()
                ],
                "min_clearance": selected_policy.min_clearance,
                "target_department": (
                    selected_policy.target_department
                ),
                "reason": (
                    "Access permitted by the matched ABAC policy."
                )
            }

        except Exception as exc:

            print(f"ABAC policy evaluation error: {exc}")

            return {
                "decision": "DENY",
                "allowed_sensitivities": [],
                "allow_pii_view": False,
                "patient_isolation_mrn": None,
                "matched_policy": None,
                "reason": (
                    "Authorization failed due to an internal policy error."
                )
            }

        finally:

            if should_close_db and db is not None:
                db.close()

    # =========================================================
    # 2. PII DETECTION AND MASKING
    # =========================================================

    def mask_pii(
        self,
        text: str
    ) -> Tuple[str, int]:

        if not isinstance(text, str):
            return "", 0

        sanitized_text = text
        total_masked = 0

        for pattern, replacement in self.pii_patterns:

            matches = list(
                pattern.finditer(sanitized_text)
            )

            if matches:
                total_masked += len(matches)

                sanitized_text = pattern.sub(
                    replacement,
                    sanitized_text
                )

        return sanitized_text, total_masked

    # =========================================================
    # 3. KNOWLEDGE GRAPH PRIVACY FILTERING
    # =========================================================

    def filter_graph_for_privacy(
        self,
        nodes: List[Dict[str, Any]],
        edges: List[Dict[str, Any]],
        graph_paths: Optional[List[str]] = None,
        allow_pii_view: bool = False
    ) -> Tuple[
        List[Dict[str, Any]],
        List[Dict[str, Any]],
        List[str],
        int
    ]:

        paths = graph_paths or []

        if allow_pii_view:
            return nodes, edges, paths, 0

        filtered_nodes = []
        filtered_edges = []
        blocked_nodes = set()
        masked_count = 0

        for node in nodes:

            name = str(node.get("name", ""))
            node_type = str(
                node.get("type", "UNKNOWN")
            ).upper()

            is_pii = (
                bool(node.get("is_pii", False))
                or node_type in {
                    "PATIENT",
                    "PERSON",
                    "IDENTIFIER"
                }
            )

            if is_pii:
                blocked_nodes.add(name)
                masked_count += 1
                continue

            safe_node = dict(node)

            safe_name, count = self.mask_pii(name)

            safe_node["name"] = safe_name
            safe_node["id"] = safe_name

            masked_count += count

            for key, value in list(safe_node.items()):

                if isinstance(value, str):
                    safe_value, count = self.mask_pii(value)
                    safe_node[key] = safe_value
                    masked_count += count

            filtered_nodes.append(safe_node)

        for edge in edges:

            source = str(edge.get("source", ""))
            target = str(edge.get("target", ""))

            if (
                source in blocked_nodes
                or target in blocked_nodes
            ):
                continue

            safe_edge = dict(edge)

            safe_source, count1 = self.mask_pii(source)
            safe_target, count2 = self.mask_pii(target)

            safe_edge["source"] = safe_source
            safe_edge["target"] = safe_target

            masked_count += count1 + count2

            for key, value in list(safe_edge.items()):

                if isinstance(value, str):
                    safe_value, count = self.mask_pii(value)
                    safe_edge[key] = safe_value
                    masked_count += count

            filtered_edges.append(safe_edge)

        sanitized_paths = []

        for path in paths:

            clean_path = str(path)

            if any(
                blocked_name and blocked_name in clean_path
                for blocked_name in blocked_nodes
            ):
                continue

            clean_path, count = self.mask_pii(clean_path)

            masked_count += count
            sanitized_paths.append(clean_path)

        return (
            filtered_nodes,
            filtered_edges,
            sanitized_paths,
            masked_count
        )

    # =========================================================
    # 4. SECURE CONTEXT CONSTRUCTION
    # =========================================================

    def construct_secure_context(
        self,
        vector_chunks: List[Dict[str, Any]],
        graph_paths: List[str],
        allow_pii_view: bool = False
    ) -> Dict[str, Any]:

        total_redactions = 0
        sanitized_chunks = []

        for chunk in vector_chunks:

            safe_chunk = dict(chunk)

            raw_text = str(
                chunk.get("text", "")
            )

            if not allow_pii_view:
                safe_text, count = self.mask_pii(raw_text)
                total_redactions += count
            else:
                safe_text = raw_text

            safe_chunk["text"] = safe_text

            filename = str(
                safe_chunk.get("filename", "Doc")
            )

            if not allow_pii_view:
                filename, count = self.mask_pii(filename)
                total_redactions += count

            safe_chunk["filename"] = filename

            sanitized_chunks.append(safe_chunk)

        sanitized_graph_paths = []

        for path in graph_paths:

            if not allow_pii_view:
                safe_path, count = self.mask_pii(str(path))
                total_redactions += count
            else:
                safe_path = str(path)

            sanitized_graph_paths.append(safe_path)

        context_parts = []

        if sanitized_graph_paths:

            context_parts.append(
                "### Authorized Knowledge Graph Relationships:"
            )

            for path in sanitized_graph_paths:
                context_parts.append(f"- {path}")

        if sanitized_chunks:

            context_parts.append(
                "\n### Authorized Healthcare Document Excerpts:"
            )

            for index, chunk in enumerate(
                sanitized_chunks, 1
            ):

                filename = chunk.get("filename", "Doc")
                chunk_index = chunk.get("chunk_index", index)

                citation = (
                    f"[{filename}: Chunk {chunk_index}]"
                )

                context_parts.append(
                    f"{citation}\n{chunk.get('text', '')}\n"
                )

        full_context_text = "\n".join(context_parts)

        return {
            "context_text": full_context_text,
            "sanitized_chunks": sanitized_chunks,
            "sanitized_graph_paths": sanitized_graph_paths,
            "total_redactions": total_redactions,
            "pii_protected": not allow_pii_view
        }

    # =========================================================
    # 5. SECURITY AUDIT LOGGING
    # =========================================================

    def log_audit_event(
        self,
        user: User,
        action: str,
        access_decision: str,
        query_text: Optional[str] = None,
        retrieval_strategy: Optional[str] = None,
        documents_accessed: Optional[List[str]] = None,
        entities_filtered: int = 0,
        ip_address: Optional[str] = None,
        details: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Optional[AuditLog]:

        should_close = False

        if db is None:
            db = SessionLocal()
            should_close = True

        try:

            log_entry = AuditLog(
                user_id=user.id,
                username=user.username,
                user_role=user.role,
                action=action,
                query_text=query_text,
                access_decision=access_decision,
                retrieval_strategy=retrieval_strategy,
                documents_accessed=(
                    ",".join(documents_accessed)
                    if documents_accessed
                    else None
                ),
                entities_filtered=entities_filtered,
                ip_address=ip_address,
                details=details
            )

            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)

            return log_entry

        except Exception as exc:

            db.rollback()
            print(f"Audit logging error: {exc}")
            return None

        finally:

            if should_close:
                db.close()


# =============================================================
# SINGLETON PRIVACY ENGINE
# =============================================================

privacy_engine = PrivacyEngine()
