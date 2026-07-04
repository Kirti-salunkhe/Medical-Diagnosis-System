"""
harvest.py - Reads med.db + med_metadata.yaml -> harvested.json
Run: python harvest.py
"""
import sqlite3
import json
import yaml
import os
from pathlib import Path

DB_PATH = os.getenv("MED_DB_PATH", os.path.join(os.path.dirname(__file__), "../data/med.db"))
META_PATH = os.path.join(os.path.dirname(__file__), "../data/med_metadata.yaml")
OUT_PATH = os.path.join(os.path.dirname(__file__), "../data/harvested.json")

TABLE_DESCRIPTIONS = {
    "patient": "Stores demographic and primary diagnosis information for each patient.",
    "encounter": "Clinical encounters including inpatient, outpatient, emergency, and telehealth visits.",
    "diagnosis": "ICD-10 coded diagnoses linked to patients and encounters.",
    "lab_result": "Laboratory test results with values, units, reference ranges, and abnormal flags.",
    "medication": "Prescribed medications with dosage, route, and status.",
    "vital_sign": "Vital signs recorded during encounters including BP, heart rate, temperature.",
    "symptom": "Patient-reported and clinician-observed symptoms with severity.",
    "provider": "Healthcare providers with specialty information.",
}

COLUMN_DESCRIPTIONS = {
    "patient.patient_id": "Unique patient identifier",
    "patient.mrn": "Medical Record Number",
    "patient.age": "Patient age in years",
    "patient.sex": "Patient biological sex [enum: M, F, Other]",
    "patient.primary_diagnosis": "Primary diagnosis description",
    "encounter.encounter_type": "Type of clinical encounter [enum: Inpatient, Outpatient, Emergency, Telehealth]",
    "encounter.encounter_date": "Date of the encounter (YYYY-MM-DD)",
    "diagnosis.icd10_code": "ICD-10 diagnosis code (e.g. E11.9)",
    "diagnosis.certainty": "Diagnostic certainty [enum: Confirmed, Suspected, Ruled Out]",
    "lab_result.test_name": "Name of the laboratory test (e.g. HbA1c, Glucose, Creatinine)",
    "lab_result.result_value": "Numeric result value",
    "lab_result.unit": "Unit of measurement (e.g. %, mg/dL, mEq/L)",
    "lab_result.abnormal_flag": "Abnormality flag [enum: Normal, High, Low, Critical]",
    "lab_result.reference_range": "Normal reference range for the test",
    "medication.drug_name": "Generic or brand name of the medication",
    "medication.status": "Prescription status [enum: Active, Discontinued, Completed]",
    "medication.route": "Route of administration [enum: Oral, IV, Subcutaneous, Topical, Inhaled]",
    "vital_sign.bp_systolic": "Systolic blood pressure in mmHg",
    "vital_sign.bp_diastolic": "Diastolic blood pressure in mmHg",
    "symptom.severity": "Symptom severity [enum: Mild, Moderate, Severe]",
}

BUSINESS_TERMS = [
    {"term": "HbA1c", "fullName": "Glycated Hemoglobin A1c", "definition": "Blood test measuring average blood glucose over 2-3 months. Values >6.5% indicate diabetes.", "aliases": ["A1C", "glycated hemoglobin", "hemoglobin a1c"]},
    {"term": "eGFR", "fullName": "Estimated Glomerular Filtration Rate", "definition": "Measure of kidney function. <60 mL/min indicates CKD.", "aliases": ["glomerular filtration rate", "kidney function"]},
    {"term": "T2DM", "fullName": "Type 2 Diabetes Mellitus", "definition": "Metabolic disorder characterized by insulin resistance and hyperglycemia. ICD-10: E11.", "aliases": ["type 2 diabetes", "diabetes mellitus type 2", "DM2"]},
    {"term": "HTN", "fullName": "Hypertension", "definition": "Persistently elevated blood pressure ≥130/80 mmHg. ICD-10: I10.", "aliases": ["high blood pressure", "hypertension"]},
    {"term": "CKD", "fullName": "Chronic Kidney Disease", "definition": "Progressive loss of kidney function. Staged 1-5 by eGFR. ICD-10: N18.", "aliases": ["chronic kidney disease", "renal insufficiency"]},
    {"term": "MI", "fullName": "Myocardial Infarction", "definition": "Heart attack caused by blocked coronary artery. ICD-10: I21.", "aliases": ["heart attack", "myocardial infarction", "cardiac infarction"]},
    {"term": "LDL", "fullName": "Low-Density Lipoprotein", "definition": "Bad cholesterol. Target <100 mg/dL for high-risk patients.", "aliases": ["bad cholesterol", "LDL cholesterol"]},
    {"term": "BMI", "fullName": "Body Mass Index", "definition": "Weight/height² measure. Obesity defined as BMI ≥30.", "aliases": ["body mass index"]},
]

JOIN_EDGES = [
    {"from_table": "encounter", "to_table": "patient", "from_col": "patient_id", "to_col": "patient_id"},
    {"from_table": "diagnosis", "to_table": "patient", "from_col": "patient_id", "to_col": "patient_id"},
    {"from_table": "diagnosis", "to_table": "encounter", "from_col": "encounter_id", "to_col": "encounter_id"},
    {"from_table": "lab_result", "to_table": "patient", "from_col": "patient_id", "to_col": "patient_id"},
    {"from_table": "lab_result", "to_table": "encounter", "from_col": "encounter_id", "to_col": "encounter_id"},
    {"from_table": "medication", "to_table": "patient", "from_col": "patient_id", "to_col": "patient_id"},
    {"from_table": "vital_sign", "to_table": "patient", "from_col": "patient_id", "to_col": "patient_id"},
    {"from_table": "vital_sign", "to_table": "encounter", "from_col": "encounter_id", "to_col": "encounter_id"},
    {"from_table": "symptom", "to_table": "patient", "from_col": "patient_id", "to_col": "patient_id"},
    {"from_table": "encounter", "to_table": "provider", "from_col": "provider_id", "to_col": "provider_id"},
]


def harvest():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    tables = []
    columns = []

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    table_names = [r[0] for r in cursor.fetchall()]

    for tname in table_names:
        tables.append({
            "tableName": tname,
            "description": TABLE_DESCRIPTIONS.get(tname, f"Table {tname}"),
            "schemaName": "main",
            "seed_batch_id": "med_demo_v1",
        })
        cursor.execute(f"PRAGMA table_info({tname})")
        for col in cursor.fetchall():
            col_name = col[1]
            col_type = col[2]
            key = f"{tname}.{col_name}"
            desc = COLUMN_DESCRIPTIONS.get(key, f"{col_name} column in {tname}")
            enum_vals = []
            if "[enum:" in desc:
                import re
                m = re.search(r"\[enum: ([^\]]+)\]", desc)
                if m:
                    enum_vals = [v.strip() for v in m.group(1).split(",")]
            columns.append({
                "columnName": col_name,
                "tableName": tname,
                "dataType": col_type,
                "description": desc,
                "enumValues": enum_vals,
                "businessAliases": [],
                "seed_batch_id": "med_demo_v1",
            })

    conn.close()

    harvested = {
        "tables": tables,
        "columns": columns,
        "business_terms": BUSINESS_TERMS,
        "join_edges": JOIN_EDGES,
        "views": [],
        "seed_batch_id": "med_demo_v1",
    }

    with open(OUT_PATH, "w") as f:
        json.dump(harvested, f, indent=2)
    print(f"Harvested {len(tables)} tables, {len(columns)} columns, {len(BUSINESS_TERMS)} terms -> {OUT_PATH}")


if __name__ == "__main__":
    harvest()
