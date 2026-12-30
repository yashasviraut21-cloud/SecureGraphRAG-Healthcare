import re
from typing import List, Dict, Any, Optional

# Comprehensive Healthcare Ontology Lexicon
MEDICAL_ONTOLOGY = {
    # Diseases / Diagnoses
    "type 2 diabetes": "DISEASE",
    "diabetes mellitus": "DISEASE",
    "diabetes": "DISEASE",
    "hypertension": "DISEASE",
    "high blood pressure": "DISEASE",
    "asthma": "DISEASE",
    "pneumonia": "DISEASE",
    "coronary artery disease": "DISEASE",
    "anemia": "DISEASE",
    "chronic kidney disease": "DISEASE",
    "hyperlipidemia": "DISEASE",
    "heart failure": "DISEASE",
    "osteoarthritis": "DISEASE",
    "diabetic neuropathy": "DISEASE",
    "sepsis": "DISEASE",

    # Symptoms
    "fatigue": "SYMPTOM",
    "tiredness": "SYMPTOM",
    "occasional tiredness": "SYMPTOM",
    "shortness of breath": "SYMPTOM",
    "dyspnea": "SYMPTOM",
    "chest pain": "SYMPTOM",
    "cough": "SYMPTOM",
    "fever": "SYMPTOM",
    "dizziness": "SYMPTOM",
    "headache": "SYMPTOM",
    "nausea": "SYMPTOM",
    "polyuria": "SYMPTOM",
    "polydipsia": "SYMPTOM",
    "blurred vision": "SYMPTOM",
    "joint pain": "SYMPTOM",
    "palpitations": "SYMPTOM",
    "weight loss": "SYMPTOM",

    # Medications
    "metformin": "MEDICATION",
    "lisinopril": "MEDICATION",
    "amlodipine": "MEDICATION",
    "atorvastatin": "MEDICATION",
    "omeprazole": "MEDICATION",
    "albuterol": "MEDICATION",
    "insulin glargine": "MEDICATION",
    "insulin": "MEDICATION",
    "hydrochlorothiazide": "MEDICATION",
    "levothyroxine": "MEDICATION",
    "aspirin": "MEDICATION",
    "losartan": "MEDICATION",
    "gabapentin": "MEDICATION",

    # Laboratory Tests
    "hemoglobin": "LAB_TEST",
    "white blood cell count": "LAB_TEST",
    "wbc": "LAB_TEST",
    "platelets": "LAB_TEST",
    "fasting glucose": "LAB_TEST",
    "glucose": "LAB_TEST",
    "hba1c": "LAB_TEST",
    "serum creatinine": "LAB_TEST",
    "creatinine": "LAB_TEST",
    "egfr": "LAB_TEST",
    "total cholesterol": "LAB_TEST",
    "ldl cholesterol": "LAB_TEST",
    "hdl cholesterol": "LAB_TEST",
    "triglycerides": "LAB_TEST",
    "potassium": "LAB_TEST",
    "sodium": "LAB_TEST",
    "troponin": "LAB_TEST",

    # Medical Records / Panels
    "laboratory panel": "MEDICAL_RECORD",
    "clinical notes": "MEDICAL_RECORD",
    "laboratory results": "MEDICAL_RECORD",
    "vital signs": "MEDICAL_RECORD",
    "discharge summary": "MEDICAL_RECORD",
    "health summary": "MEDICAL_RECORD",

    # Clinical Events
    "health review": "CLINICAL_EVENT",
    "routine health review": "CLINICAL_EVENT",
    "consultation": "CLINICAL_EVENT",
    "emergency admission": "CLINICAL_EVENT",
    "follow-up visit": "CLINICAL_EVENT",
    "annual physical": "CLINICAL_EVENT",

    # Treatments
    "lifestyle modification": "TREATMENT",
    "dietary counseling": "TREATMENT",
    "insulin therapy": "TREATMENT",
    "physical therapy": "TREATMENT",
    "oxygen therapy": "TREATMENT"
}

# Known clinical drug-disease treatment mappings for inferring relationships
TREATMENT_MAPPINGS = {
    "metformin": "type 2 diabetes",
    "lisinopril": "hypertension",
    "amlodipine": "hypertension",
    "atorvastatin": "hyperlipidemia",
    "albuterol": "asthma",
    "insulin": "type 2 diabetes",
    "insulin glargine": "type 2 diabetes"
}

def extract_entities(text: str, chunk_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Extract medical entities from text using rule-based ontology matching and regex patterns.
    """
    entities = []
    seen = set()

    # 1. Patient Identifiers (PII)
    patient_patterns = [
        r"Patient label:\s*(.*?)(?=\s+Age|\s*,|\n|$)",
        r"Patient Name:\s*(.*?)(?=\s+DOB|\s*,|\n|$)",
        r"Patient:\s*([A-Za-z\s]+?)(?=\s+Age|\s*,|\n|$)",
        r"\bSynthetic Patient\s+[A-Za-z0-9]+\b"
    ]
    for pattern in patient_patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            grp_idx = 1 if match.groups() else 0
            name = match.group(grp_idx).strip()
            if name and len(name) > 2 and name.lower() not in seen:
                entities.append({
                    "name": name,
                    "type": "PATIENT",
                    "is_pii": True,
                    "confidence": 0.95,
                    "chunk_id": chunk_id,
                    "start_char": match.start(grp_idx),
                    "end_char": match.end(grp_idx)
                })
                seen.add(name.lower())

    # 2. Medical Record Numbers (MRN)
    mrn_patterns = [
        r"Medical record number:\s*([A-Za-z0-9-]+)",
        r"Record ID:\s*([A-Za-z0-9-]+)",
        r"MRN:\s*([A-Za-z0-9-]+)"
    ]
    for pattern in mrn_patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            mrn = match.group(1).strip()
            if mrn and mrn.lower() not in seen:
                entities.append({
                    "name": mrn,
                    "type": "MEDICAL_RECORD",
                    "is_pii": True,
                    "confidence": 0.98,
                    "chunk_id": chunk_id,
                    "start_char": match.start(1),
                    "end_char": match.end(1)
                })
                seen.add(mrn.lower())

    # 3. Lab Result Values linked to tests
    lab_value_pattern = r"(Hemoglobin|White blood cell count|Platelets|Fasting glucose|Glucose|HbA1c|Creatinine|eGFR)\s*[:\s]\s*([0-9.]+\s*(?:g/dL|mg/dL|x\s*10\^9/L|mmol/L|mEq/L|%|bpm|mmHg|IU/L)?)"
    for match in re.finditer(lab_value_pattern, text, re.IGNORECASE):
        test_name = match.group(1).strip()
        result_val = match.group(2).strip()
        val_key = f"{test_name}_{result_val}".lower()
        if val_key not in seen:
            entities.append({
                "name": result_val,
                "type": "LAB_RESULT",
                "is_pii": False,
                "confidence": 0.90,
                "chunk_id": chunk_id,
                "start_char": match.start(2),
                "end_char": match.end(2)
            })
            seen.add(val_key)

    # 4. Ontology Lexicon Search
    # Sort terms by length descending to match compound terms before single words
    sorted_terms = sorted(MEDICAL_ONTOLOGY.keys(), key=len, reverse=True)
    for term in sorted_terms:
        pattern = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
        for match in pattern.finditer(text):
            canonical_name = term.title()
            # Standardize medical acronyms
            if canonical_name.lower() in ["wbc", "egfr", "hba1c", "ldl cholesterol", "hdl cholesterol"]:
                canonical_name = term.upper()
            
            key = canonical_name.lower()
            if key not in seen:
                entities.append({
                    "name": canonical_name,
                    "type": MEDICAL_ONTOLOGY[term],
                    "is_pii": False,
                    "confidence": 0.92,
                    "chunk_id": chunk_id,
                    "start_char": match.start(),
                    "end_char": match.end()
                })
                seen.add(key)

    return entities

def extract_relationships(text: str, entities: List[Dict[str, Any]], chunk_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Extract relationships between detected medical entities based on linguistic patterns and medical heuristics.
    """
    relationships = []
    seen_rel = set()
    lower_text = text.lower()

    def add_rel(source: str, relation: str, target: str, confidence: float = 0.90, is_inferred: bool = False):
        key = (source.lower(), relation.upper(), target.lower())
        if key not in seen_rel and source.lower() != target.lower():
            relationships.append({
                "source": source,
                "relation": relation.upper(),
                "target": target,
                "confidence": confidence,
                "is_inferred": is_inferred,
                "chunk_id": chunk_id
            })
            seen_rel.add(key)

    patients = [e for e in entities if e["type"] == "PATIENT"]
    events = [e for e in entities if e["type"] == "CLINICAL_EVENT"]
    lab_tests = [e for e in entities if e["type"] == "LAB_TEST"]
    lab_results = [e for e in entities if e["type"] == "LAB_RESULT"]
    symptoms = [e for e in entities if e["type"] == "SYMPTOM"]
    diseases = [e for e in entities if e["type"] == "DISEASE"]
    medications = [e for e in entities if e["type"] == "MEDICATION"]
    records = [e for e in entities if e["type"] == "MEDICAL_RECORD"]
    treatments = [e for e in entities if e["type"] == "TREATMENT"]

    # 1. Patient -> ATTENDED -> Clinical Event
    if patients and events:
        for p in patients:
            for ev in events:
                if ev["name"].lower() in lower_text:
                    add_rel(p["name"], "ATTENDED", ev["name"], confidence=0.92, is_inferred=False)

    # 2. Patient -> HAS_SYMPTOM -> Symptom
    symptom_triggers = ["reported", "complained of", "presents with", "experienced", "symptoms of", "history of"]
    for p in patients:
        for s in symptoms:
            for trigger in symptom_triggers:
                if trigger in lower_text and s["name"].lower() in lower_text:
                    add_rel(p["name"], "HAS_SYMPTOM", s["name"], confidence=0.88, is_inferred=False)
                    break

    # 3. Patient -> DIAGNOSED_WITH -> Disease
    diag_triggers = ["diagnosed with", "diagnosis of", "condition:", "history of", "suffering from"]
    for p in patients:
        for d in diseases:
            for trigger in diag_triggers:
                if trigger in lower_text and d["name"].lower() in lower_text:
                    add_rel(p["name"], "DIAGNOSED_WITH", d["name"], confidence=0.90, is_inferred=False)
                    break

    # 4. Patient -> PRESCRIBED -> Medication
    med_triggers = ["prescribed", "started on", "medication:", "taking", "dosage", "administered"]
    for p in patients:
        for m in medications:
            for trigger in med_triggers:
                if trigger in lower_text and m["name"].lower() in lower_text:
                    add_rel(p["name"], "PRESCRIBED", m["name"], confidence=0.89, is_inferred=False)
                    break

    # 5. Clinical Event -> CONTAINS -> Medical Record
    if events:
        for ev in events:
            for rec in records:
                if rec["name"].lower() in lower_text:
                    add_rel(ev["name"], "CONTAINS", rec["name"], confidence=0.85, is_inferred=False)

    # 6. Medical Record / Laboratory Panel -> INCLUDES -> Lab Tests
    for rec in records:
        if "panel" in rec["name"].lower() or "result" in rec["name"].lower():
            for test in lab_tests:
                add_rel(rec["name"], "INCLUDES", test["name"], confidence=0.91, is_inferred=False)

    # 7. Lab Test -> HAS_RESULT -> Lab Result
    for test in lab_tests:
        # Check if lab test and result occur closely in text
        pattern = re.compile(re.escape(test["name"]) + r"\s*[:\s]\s*([0-9.]+\s*[A-Za-z0-9/%^]+)", re.IGNORECASE)
        match = pattern.search(text)
        if match:
            result_val = match.group(1).strip()
            add_rel(test["name"], "HAS_RESULT", result_val, confidence=0.93, is_inferred=False)

    # 8. Domain Inferred Relationships: Medication TREATS Disease
    for m in medications:
        disease_treated = TREATMENT_MAPPINGS.get(m["name"].lower())
        if disease_treated:
            for d in diseases:
                if d["name"].lower() == disease_treated:
                    add_rel(m["name"], "TREATS", d["name"], confidence=0.95, is_inferred=True)

    return relationships

def process_entities(text: str, chunk_id: Optional[str] = None) -> Dict[str, Any]:
    """
    High-level entry point to extract both entities and relationships with metadata.
    """
    entities = extract_entities(text, chunk_id=chunk_id)
    relationships = extract_relationships(text, entities, chunk_id=chunk_id)

    return {
        "total_entities": len(entities),
        "total_relationships": len(relationships),
        "entities": entities,
        "relationships": relationships
    }
