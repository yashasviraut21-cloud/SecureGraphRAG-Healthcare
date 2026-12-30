import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    import pymupdf as fitz
except ImportError:
    import fitz

from backend.app.core.database import SessionLocal
from backend.app.models.user import User
from backend.app.services.document_service import process_document
from backend.app.services.vector_service import vector_store

SAMPLES = [
    {
        "filename": "synthetic_cardiology_consult.pdf",
        "department": "Cardiology",
        "sensitivity": "RESTRICTED",
        "mrn": "CARD-0042",
        "content": """
SYNTHETIC CLINICAL CONSULTATION NOTE — CARDIOLOGY
Record ID: CARD-0042
Date: 12 November 2026
Patient label: Synthetic Patient B
Age: 58 years | Sex: Male | Medical record number: CARD-0042
Department: Cardiovascular Medicine

1. Clinical History & Reason for Consultation
The patient attended a cardiology follow-up visit presenting with symptoms of dyspnea on exertion and occasional chest pain over the past three weeks. The patient has an established medical history of Hypertension and Type 2 Diabetes. 

2. Physical Examination & Vital Signs
Blood pressure: 146/92 mmHg. Heart rate: 78 bpm. Respiratory rate: 16 breaths/min. Oxygen saturation: 98% on ambient air. No peripheral edema noted.

3. Laboratory & Diagnostic Panel
- Fasting glucose: 135 mg/dL (Reference: 70-99 mg/dL) [ELEVATED]
- HbA1c: 7.8% (Reference: < 5.7%) [ELEVATED]
- Total cholesterol: 210 mg/dL (Reference: < 200 mg/dL)
- LDL cholesterol: 132 mg/dL (Reference: < 100 mg/dL)
- Serum creatinine: 1.05 mg/dL (Reference: 0.7 - 1.3 mg/dL)
- Troponin: 0.01 ng/mL (Reference: < 0.04 ng/mL) [NORMAL]

4. Medical Diagnoses & Pharmacological Plan
The patient is diagnosed with Essential Hypertension and poorly controlled Type 2 Diabetes Mellitus.
Medications prescribed and adjusted:
- Prescribed Metformin 850 mg twice daily with meals.
- Prescribed Lisinopril 20 mg once daily every morning.
- Prescribed Atorvastatin 20 mg once daily at bedtime for hyperlipidemia.
- Advised on lifestyle modification and dietary counseling with a registered dietitian.

5. Clinical Relationships
The patient Synthetic Patient B attended Cardiology Consultation. The patient was diagnosed with Hypertension and Type 2 Diabetes. The physician prescribed Lisinopril and Metformin. Laboratory panel includes Fasting glucose, HbA1c, and Troponin.

DISCLAIMER: Entirely synthetic medical record generated for SecureGraphRAG testing.
"""
    },
    {
        "filename": "clinical_practice_guideline_diabetes.pdf",
        "department": "Endocrinology",
        "sensitivity": "PUBLIC",
        "mrn": None,
        "content": """
CLINICAL PRACTICE GUIDELINE: TYPE 2 DIABETES MANAGEMENT
Document Type: Public Clinical Practice Guideline
Publication Date: October 2026
Issuing Body: National Healthcare Clinical Knowledge Consortium

1. Executive Summary & Purpose
This public guideline provides recommendations for the diagnosis, monitoring, and pharmacological management of adult patients with Type 2 Diabetes Mellitus.

2. Diagnostic Criteria
- Fasting glucose >= 126 mg/dL on two separate occasions.
- Glycated hemoglobin (HbA1c) >= 6.5%.
- Two-hour plasma glucose >= 200 mg/dL during oral glucose tolerance test.

3. First-Line Pharmacotherapy
Metformin remains the standard foundational medication for blood glucose management in type 2 diabetes unless contraindicated due to severe chronic kidney disease (eGFR < 30 mL/min). Metformin acts by decreasing hepatic glucose production and increasing insulin sensitivity.

4. Monitoring & Complication Screening
Patients should undergo HbA1c monitoring every 3 to 6 months. Annual evaluations must include:
- Serum creatinine and eGFR calculation for diabetic nephropathy.
- Comprehensive foot examination for diabetic neuropathy.
- Dilated eye exam for diabetic retinopathy.
- Lipid panel (Total cholesterol, LDL cholesterol, HDL cholesterol, Triglycerides).

DISCLAIMER: Educational medical guideline for research and automated retrieval testing.
"""
    },
    {
        "filename": "oncology_genomic_biopsy_report.pdf",
        "department": "Oncology",
        "sensitivity": "CONFIDENTIAL",
        "mrn": "ONC-9011",
        "content": """
CONFIDENTIAL ONCOLOGY & MOLECULAR PATHOLOGY REPORT
Document Classification: TOP SECRET / CONFIDENTIAL MEDICAL DATA
Record ID: ONC-9011
Date: 15 November 2026
Patient label: Synthetic Patient C
Age: 62 years | Sex: Female | Medical record number: ONC-9011
Access Requirement: High Clearance Medical Personnel Only

1. Specimen & Biopsy Findings
Tissue biopsy obtained from pulmonary lesion via CT-guided core biopsy.
Histopathology confirms Adenocarcinoma of the lung.
Molecular biomarker profiling performed:
- EGFR mutation: Positive (Exon 19 in-frame deletion)
- ALK rearrangement: Negative
- PD-L1 expression: Tumor Proportion Score (TPS) 45%

2. Clinical Staging & Clinical Notes
Clinical Stage: Stage IIIA (cT2a N2 M0).
The patient attended an Multidisciplinary Oncology Review.
Patient reported intermittent dry cough, fatigue, and unintended weight loss of 4 kg over two months.

3. Treatment Plan
Initiation of targeted EGFR tyrosine kinase inhibitor therapy with Osimertinib 80 mg daily.
Concurrent thoracic oncology radiation consultation recommended.

DISCLAIMER: Confidential synthetic research specimen report.
"""
    }
]

def generate_and_ingest_samples():
    print("Generating synthetic healthcare documents...")
    uploads_dir = PROJECT_ROOT / "datasets" / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.role == "ADMINISTRATOR").first()
        admin_id = admin.id if admin else 1

        for s in SAMPLES:
            pdf_path = uploads_dir / s["filename"]
            # Create PDF using PyMuPDF
            doc = fitz.open()
            page = doc.new_page()
            # Write text cleanly into PDF
            page.insert_text((50, 50), s["content"], fontsize=10)
            doc.save(str(pdf_path))
            doc.close()
            print(f"Created PDF: {s['filename']}")

            # Ingest into SecureGraphRAG pipeline
            res = process_document(
                file_bytes=pdf_path.read_bytes(),
                filename=s["filename"],
                owner_id=admin_id,
                department=s["department"],
                sensitivity_level=s["sensitivity"],
                patient_identifier=s["mrn"],
                db=db
            )
            print(f"Ingested '{s['filename']}' -> Sensitivity: {res['sensitivity_level']}, Chunks: {res['total_chunks']}, Nodes: {res['graph_summary']['nodes']}, Edges: {res['graph_summary']['edges']}")

        # Rebuild vector index
        idx_res = vector_store.build_index_from_db()
        print(f"Vector index refreshed with {idx_res['indexed_chunks']} total chunks.")
        print("Sample dataset generation and ingestion complete!")
    finally:
        db.close()

if __name__ == "__main__":
    generate_and_ingest_samples()
