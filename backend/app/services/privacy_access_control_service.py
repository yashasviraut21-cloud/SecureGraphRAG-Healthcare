
import re
from copy import deepcopy


# --------------------------------------------------
# ROLE-BASED ACCESS CONTROL (RBAC)
# --------------------------------------------------

ROLE_PURPOSES = {
    "clinician": {"treatment"},
    "researcher": {"research"},
    "admin": {"administration", "research", "treatment"}
}

CLEARANCE_LEVELS = {
    "low": 1,
    "medium": 2,
    "high": 3
}


# --------------------------------------------------
# ATTRIBUTE-BASED ACCESS CONTROL (ABAC)
# --------------------------------------------------

def authorize_user(user_context: dict) -> dict:
    """
    Validate the user's role and attributes before
    allowing access to retrieved healthcare evidence.
    """

    if not isinstance(user_context, dict):
        return {
            "authorized": False,
            "reason": "Invalid user context."
        }

    role = str(user_context.get("role", "")).lower()
    department = str(
        user_context.get("department", "")
    ).lower()
    clearance = str(
        user_context.get("clearance", "")
    ).lower()
    purpose = str(
        user_context.get("purpose", "")
    ).lower()

    consent = user_context.get("consent", False)

    if role not in ROLE_PURPOSES:
        return {
            "authorized": False,
            "reason": "Unrecognized user role."
        }

    if purpose not in ROLE_PURPOSES[role]:
        return {
            "authorized": False,
            "reason": "Role is not permitted for this purpose."
        }

    if clearance not in CLEARANCE_LEVELS:
        return {
            "authorized": False,
            "reason": "Invalid security clearance."
        }

    # Clinician-specific attributes.
    if role == "clinician":

        if department != "oncology":
            return {
                "authorized": False,
                "reason": "Clinician must belong to the oncology department."
            }

        if clearance != "high":
            return {
                "authorized": False,
                "reason": "High security clearance is required."
            }

        if consent is not True:
            return {
                "authorized": False,
                "reason": "Patient consent is required for treatment access."
            }

    # Researcher-specific attributes.
    elif role == "researcher":

        if department != "research":
            return {
                "authorized": False,
                "reason": "Researcher must belong to the research department."
            }

    # Administrator-specific attributes.
    elif role == "admin":

        if clearance != "high":
            return {
                "authorized": False,
                "reason": "High security clearance is required."
            }

    return {
        "authorized": True,
        "reason": "User authorization successful."
    }


# --------------------------------------------------
# PII DETECTION AND MASKING
# --------------------------------------------------

def mask_pii(text: str) -> str:
    if not isinstance(text, str):
        return text

    masked_text = text

    # Dates first.
    masked_text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", "[DATE]", masked_text)
    masked_text = re.sub(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", "[DATE]", masked_text)
    masked_text = re.sub(
        r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b",
        "[DATE]", masked_text, flags=re.IGNORECASE
    )

    # Patient labels.
    masked_text = re.sub(
        r"Synthetic\s+Patient\s+[A-Z0-9]+",
        "[PATIENT]", masked_text, flags=re.IGNORECASE
    )

    # Medical record IDs.
    masked_text = re.sub(r"\b[A-Z]{2,5}-\d{3,}\b", "[RECORD_ID]", masked_text)

    # Email addresses.
    masked_text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL]", masked_text
    )

    # Age.
    masked_text = re.sub(
        r"(\bAge\s*:\s*)\d+", r"\1[AGE]", masked_text, flags=re.IGNORECASE
    )

    # Phone numbers last.
    masked_text = re.sub(
        r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)",
        "[PHONE]", masked_text
    )

    return masked_text

# --------------------------------------------------
# PRIVACY-AWARE EVIDENCE FILTERING
# --------------------------------------------------

def apply_privacy_controls(
    retrieval_result: dict,
    user_context: dict
) -> dict:
    """
    Apply authorization and PII protection to hybrid
    retrieval evidence before it reaches an LLM.
    """

    authorization = authorize_user(user_context)

    if not authorization["authorized"]:
        return {
            "authorized": False,
            "reason": authorization["reason"],
            "evidence": [],
            "total_evidence": 0,
            "masked_items": 0,
            "blocked_items": 0
        }

    if not isinstance(retrieval_result, dict):
        raise ValueError("Invalid retrieval result.")

    original_evidence = retrieval_result.get("evidence", [])

    if not isinstance(original_evidence, list):
        raise ValueError("Invalid evidence collection.")

    role = user_context["role"].lower()

    # Researchers receive de-identified evidence.
    # Clinicians and administrators receive authorized raw evidence.
    researcher_mode = role == "researcher"

    # Identify sensitive graph nodes before filtering relationships.
    pii_nodes = {
        str(item.get("entity"))
        for item in original_evidence
        if item.get("source") == "GRAPH"
        and item.get("is_pii") is True
    }

    secure_evidence = []
    masked_items = 0
    blocked_items = 0

    for original_item in original_evidence:

        item = deepcopy(original_item)

        # ------------------------------------------
        # VECTOR EVIDENCE
        # ------------------------------------------

        if item.get("source") == "VECTOR":

            if researcher_mode:

                original_text = item.get("text", "")
                masked_text = mask_pii(original_text)

                if masked_text != original_text:
                    masked_items += 1

                item["text"] = masked_text
                item["pii_masked"] = True

            else:
                item["pii_masked"] = False

            secure_evidence.append(item)

        # ------------------------------------------
        # GRAPH EVIDENCE
        # ------------------------------------------

        elif item.get("source") == "GRAPH":

            entity = str(item.get("entity", ""))
            is_pii = item.get("is_pii") is True

            # Researchers must not receive sensitive
            # patient identity nodes.
            if researcher_mode and is_pii:
                blocked_items += 1
                continue

            relationships = item.get("relationships", [])

            if researcher_mode:

                safe_relationships = []

                for relationship in relationships:

                    source = str(
                        relationship.get("source", "")
                    )
                    target = str(
                        relationship.get("target", "")
                    )

                    # Remove edges connected to sensitive nodes.
                    if source in pii_nodes or target in pii_nodes:
                        continue

                    safe_relationships.append(relationship)

                item["relationships"] = safe_relationships
                item["pii_masked"] = True

            else:
                item["pii_masked"] = False

            # Do not expose sensitive entity names.
            if researcher_mode and is_pii:
                blocked_items += 1
                continue

            secure_evidence.append(item)

        else:
            blocked_items += 1

    return {
        "authorized": True,
        "reason": authorization["reason"],
        "user_role": role,
        "document_id": retrieval_result.get("document_id"),
        "query": retrieval_result.get("query"),
        "evidence": secure_evidence,
        "total_evidence": len(secure_evidence),
        "masked_items": masked_items,
        "blocked_items": blocked_items
    }
