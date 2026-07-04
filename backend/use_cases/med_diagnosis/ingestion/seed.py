"""
seed.py - Creates med.db with realistic clinical demo data (~500 patients)
Run: python seed.py
"""
import sqlite3
import random
import uuid
import os
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = os.getenv("MED_DB_PATH", os.path.join(os.path.dirname(__file__), "../data/med.db"))
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "../data/med_schema.sql")

random.seed(42)

ICD10_DIAGNOSES = [
    ("E11.9",  "Type 2 diabetes mellitus without complications"),
    ("E11.65", "Type 2 diabetes mellitus with hyperglycemia"),
    ("I10",    "Essential (primary) hypertension"),
    ("N18.3",  "Chronic kidney disease, stage 3"),
    ("N18.4",  "Chronic kidney disease, stage 4"),
    ("I25.10", "Atherosclerotic heart disease of native coronary artery"),
    ("J44.1",  "Chronic obstructive pulmonary disease with acute exacerbation"),
    ("F32.1",  "Major depressive disorder, single episode, moderate"),
    ("M79.3",  "Panniculitis"),
    ("E78.5",  "Hyperlipidemia, unspecified"),
    ("K21.0",  "Gastro-esophageal reflux disease with esophagitis"),
    ("I48.91", "Unspecified atrial fibrillation"),
    ("E03.9",  "Hypothyroidism, unspecified"),
    ("M54.5",  "Low back pain"),
    ("J06.9",  "Acute upper respiratory infection, unspecified"),
]

LAB_TESTS = [
    ("HbA1c",        "%",    4.0,  5.6,  6.5,  10.0, "4.0-5.6%"),
    ("Glucose",       "mg/dL",70,   99,   126,  400,  "70-99 mg/dL"),
    ("Creatinine",    "mg/dL",0.5,  1.1,  1.3,  8.0,  "0.5-1.1 mg/dL"),
    ("eGFR",          "mL/min",15,  90,   60,   120,  ">60 mL/min"),
    ("Potassium",     "mEq/L",3.5,  5.0,  5.1,  7.0,  "3.5-5.0 mEq/L"),
    ("Sodium",        "mEq/L",136,  145,  146,  160,  "136-145 mEq/L"),
    ("Hemoglobin",    "g/dL", 7.0,  12.0, 11.9, 18.0, "12-17 g/dL"),
    ("WBC",           "K/uL", 2.0,  10.0, 10.1, 20.0, "4.5-11.0 K/uL"),
    ("LDL",           "mg/dL",50,   99,   100,  250,  "<100 mg/dL"),
    ("TSH",           "mIU/L",0.4,  4.0,  4.1,  10.0, "0.4-4.0 mIU/L"),
]

MEDICATIONS = [
    ("Metformin",    "500mg",  "Oral"),
    ("Metformin",    "1000mg", "Oral"),
    ("Lisinopril",   "10mg",   "Oral"),
    ("Amlodipine",   "5mg",    "Oral"),
    ("Atorvastatin", "40mg",   "Oral"),
    ("Insulin Glargine", "20 units", "Subcutaneous"),
    ("Empagliflozin","10mg",   "Oral"),
    ("Semaglutide",  "0.5mg",  "Subcutaneous"),
    ("Furosemide",   "40mg",   "Oral"),
    ("Warfarin",     "5mg",    "Oral"),
    ("Levothyroxine","50mcg",  "Oral"),
    ("Omeprazole",   "20mg",   "Oral"),
    ("Albuterol",    "90mcg",  "Inhaled"),
    ("Sertraline",   "50mg",   "Oral"),
]

SPECIALTIES = ["Endocrinology","Cardiology","Nephrology","Internal Medicine","Family Medicine","Pulmonology"]
SYMPTOMS = [
    ("Fatigue","Moderate"), ("Polyuria","Moderate"), ("Polydipsia","Mild"),
    ("Chest pain","Severe"), ("Shortness of breath","Moderate"), ("Headache","Mild"),
    ("Nausea","Mild"), ("Edema","Moderate"), ("Blurred vision","Mild"),
    ("Weight loss","Moderate"),
]


def rand_date(start_days_ago=730, end_days_ago=0):
    days = random.randint(end_days_ago, start_days_ago)
    return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")


def flag(value, normal_low, normal_high):
    if value > normal_high * 1.2:
        return "Critical"
    if value > normal_high:
        return "High"
    if value < normal_low:
        return "Low"
    return "Normal"


def main():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())

    # Providers
    providers = []
    for i in range(20):
        pid = f"PRV-{i+1:03d}"
        providers.append(pid)
        conn.execute("INSERT OR IGNORE INTO provider VALUES (?,?,?)",
                     (pid, f"Dr. Provider {i+1}", random.choice(SPECIALTIES)))

    # Patients
    primary_diags = [d[1] for d in ICD10_DIAGNOSES]
    for i in range(500):
        pat_id = f"P-{i+1:04d}"
        mrn = f"MRN{100000+i}"
        age = random.randint(25, 85)
        sex = random.choice(["M", "F"])
        pdiag = random.choice(primary_diags)
        conn.execute("INSERT OR IGNORE INTO patient VALUES (?,?,?,?,?,datetime('now'))",
                     (pat_id, mrn, age, sex, pdiag))

        # 1-4 encounters
        for _ in range(random.randint(1, 4)):
            enc_id = f"ENC-{uuid.uuid4().hex[:8].upper()}"
            enc_date = rand_date(730, 0)
            enc_type = random.choice(["Inpatient","Outpatient","Emergency","Telehealth"])
            prov = random.choice(providers)
            conn.execute("INSERT OR IGNORE INTO encounter VALUES (?,?,?,?,?)",
                         (enc_id, pat_id, prov, enc_date, enc_type))

            # 1-3 diagnoses
            for diag in random.sample(ICD10_DIAGNOSES, random.randint(1, 3)):
                diag_id = f"DX-{uuid.uuid4().hex[:8].upper()}"
                conn.execute("INSERT OR IGNORE INTO diagnosis VALUES (?,?,?,?,?,?,?)",
                             (diag_id, pat_id, enc_id, diag[0], diag[1],
                              enc_date, random.choice(["Confirmed","Suspected"])))

            # 2-5 lab results
            for lab in random.sample(LAB_TESTS, random.randint(2, 5)):
                name, unit, low, norm_high, abn_thresh, max_val, ref = lab
                val = round(random.uniform(low, max_val), 2)
                res_id = f"LAB-{uuid.uuid4().hex[:8].upper()}"
                conn.execute("INSERT OR IGNORE INTO lab_result VALUES (?,?,?,?,?,?,?,?,?)",
                             (res_id, pat_id, enc_id, name, val, unit,
                              flag(val, low, norm_high), ref, enc_date))

            # 0-2 vitals
            vital_id = f"VIT-{uuid.uuid4().hex[:8].upper()}"
            conn.execute("INSERT OR IGNORE INTO vital_sign VALUES (?,?,?,?,?,?,?,?,?)",
                         (vital_id, pat_id, enc_id,
                          random.randint(100, 180), random.randint(60, 110),
                          random.randint(55, 110), round(random.uniform(36.0, 39.5), 1),
                          round(random.uniform(50, 130), 1), enc_date))

            # 0-2 symptoms
            for sym in random.sample(SYMPTOMS, random.randint(0, 2)):
                sym_id = f"SYM-{uuid.uuid4().hex[:8].upper()}"
                conn.execute("INSERT OR IGNORE INTO symptom VALUES (?,?,?,?,?,?)",
                             (sym_id, pat_id, enc_id, sym[0], sym[1], enc_date))

        # 1-3 medications
        for med in random.sample(MEDICATIONS, random.randint(1, 3)):
            med_id = f"MED-{uuid.uuid4().hex[:8].upper()}"
            start = rand_date(365, 30)
            status = random.choice(["Active","Active","Active","Discontinued","Completed"])
            conn.execute("INSERT OR IGNORE INTO medication VALUES (?,?,?,?,?,?,?,?)",
                         (med_id, pat_id, med[0], med[1], med[2], start, None, status))

    conn.commit()
    conn.close()
    print(f"Seeded {DB_PATH} with 500 patients, encounters, labs, meds, vitals.")


if __name__ == "__main__":
    main()
