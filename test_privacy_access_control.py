
from backend.app.services.hybrid_retrieval_service import hybrid_retrieval
from backend.app.services.vector_store_service import load_vector_store
from backend.app.services.privacy_access_control_service import (
    authorize_user,
    apply_privacy_controls,
    mask_pii
)


def run_privacy_tests():

    print("\n" + "=" * 60)
    print("SECUREGRAPHRAG - PRIVACY ACCESS CONTROL TEST")
    print("=" * 60)

    # Discover document ID from stored vector metadata.
    vectors, metadata = load_vector_store()

    if not metadata:
        raise RuntimeError("No document metadata found in vector store.")

    document_id = metadata[-1]["document_id"]

    print("\nDocument ID:", document_id)

    # Run hybrid retrieval.
    query = "What symptoms and medical findings are associated with the patient?"

    retrieval_result = hybrid_retrieval(
        query=query,
        document_id=document_id
    )

    print("\nOriginal evidence count:", len(retrieval_result.get("evidence", [])))

    # Test users.
    users = {
        "RESEARCHER": {
            "role": "researcher",
            "department": "research",
            "clearance": "medium",
            "purpose": "research",
            "consent": False
        },
        "CLINICIAN": {
            "role": "clinician",
            "department": "oncology",
            "clearance": "high",
            "purpose": "treatment",
            "consent": True
        },
        "ADMINISTRATOR": {
            "role": "admin",
            "department": "administration",
            "clearance": "high",
            "purpose": "administration",
            "consent": False
        },
        "UNAUTHORIZED CLINICIAN": {
            "role": "clinician",
            "department": "oncology",
            "clearance": "high",
            "purpose": "treatment",
            "consent": False
        }
    }

    # Test authorization and privacy controls.
    for name, user_context in users.items():

        print("\n" + "-" * 45)
        print(name)

        authorization = authorize_user(user_context)

        print("Authorization:", authorization)

        secured_result = apply_privacy_controls(
            retrieval_result,
            user_context
        )

        evidence = secured_result.get("evidence", [])

        print("Returned evidence:", len(evidence))
        print("PII masked:", secured_result.get("masked_count", "Check service output"))
        print("PII blocked:", secured_result.get("blocked_count", "Check service output"))

        if name == "RESEARCHER":
            assert authorization.get("authorized") is True
            assert len(evidence) > 0

            # Ensure patient identity is not exposed in graph evidence.
            for item in evidence:
                if item.get("source") == "graph":
                    assert item.get("entity") != "Synthetic Patient C"

            print("RESEARCHER TEST: PASSED")

        elif name == "UNAUTHORIZED CLINICIAN":
            assert authorization.get("authorized") is False
            assert len(evidence) == 0

            print("UNAUTHORIZED ACCESS TEST: PASSED")

        else:
            assert authorization.get("authorized") is True
            print(name + " TEST: PASSED")

    # Test PII masking independently.
    print("\n" + "=" * 60)
    print("PII MASKING TEST")
    print("=" * 60)

    sample = (
        "Synthetic Patient C, Age: 62, "
        "Record ID: ONC-9011, Date: 2026-11-15"
    )

    masked_text = mask_pii(sample)

    print("Original:", sample)
    print("Masked:", masked_text)

    assert "[PATIENT]" in masked_text
    assert "[AGE]" in masked_text
    assert "[RECORD_ID]" in masked_text
    assert "[DATE]" in masked_text
    assert "[PHONE]" not in masked_text

    print("\nPII MASKING TEST: PASSED")

    print("\n" + "=" * 60)
    print("ALL PRIVACY TESTS COMPLETED SUCCESSFULLY")
    print("=" * 60)


if __name__ == "__main__":
    run_privacy_tests()
