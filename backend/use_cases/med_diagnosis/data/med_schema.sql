CREATE TABLE IF NOT EXISTS patient (
    patient_id TEXT PRIMARY KEY,
    mrn TEXT UNIQUE,
    age INTEGER,
    sex TEXT CHECK(sex IN ('M','F','Other')),
    primary_diagnosis TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS provider (
    provider_id TEXT PRIMARY KEY,
    name TEXT,
    specialty TEXT
);

CREATE TABLE IF NOT EXISTS encounter (
    encounter_id TEXT PRIMARY KEY,
    patient_id TEXT REFERENCES patient(patient_id),
    provider_id TEXT REFERENCES provider(provider_id),
    encounter_date TEXT,
    encounter_type TEXT CHECK(encounter_type IN ('Inpatient','Outpatient','Emergency','Telehealth'))
);

CREATE TABLE IF NOT EXISTS diagnosis (
    diagnosis_id TEXT PRIMARY KEY,
    patient_id TEXT REFERENCES patient(patient_id),
    encounter_id TEXT REFERENCES encounter(encounter_id),
    icd10_code TEXT,
    description TEXT,
    diagnosis_date TEXT,
    certainty TEXT CHECK(certainty IN ('Confirmed','Suspected','Ruled Out'))
);

CREATE TABLE IF NOT EXISTS lab_result (
    result_id TEXT PRIMARY KEY,
    patient_id TEXT REFERENCES patient(patient_id),
    encounter_id TEXT REFERENCES encounter(encounter_id),
    test_name TEXT,
    result_value REAL,
    unit TEXT,
    abnormal_flag TEXT CHECK(abnormal_flag IN ('Normal','High','Low','Critical')),
    reference_range TEXT,
    result_date TEXT
);

CREATE TABLE IF NOT EXISTS medication (
    med_id TEXT PRIMARY KEY,
    patient_id TEXT REFERENCES patient(patient_id),
    drug_name TEXT,
    dose TEXT,
    route TEXT CHECK(route IN ('Oral','IV','Subcutaneous','Topical','Inhaled')),
    start_date TEXT,
    end_date TEXT,
    status TEXT CHECK(status IN ('Active','Discontinued','Completed'))
);

CREATE TABLE IF NOT EXISTS vital_sign (
    vital_id TEXT PRIMARY KEY,
    patient_id TEXT REFERENCES patient(patient_id),
    encounter_id TEXT REFERENCES encounter(encounter_id),
    bp_systolic INTEGER,
    bp_diastolic INTEGER,
    heart_rate INTEGER,
    temperature REAL,
    weight_kg REAL,
    recorded_at TEXT
);

CREATE TABLE IF NOT EXISTS symptom (
    symptom_id TEXT PRIMARY KEY,
    patient_id TEXT REFERENCES patient(patient_id),
    encounter_id TEXT REFERENCES encounter(encounter_id),
    name TEXT,
    severity TEXT CHECK(severity IN ('Mild','Moderate','Severe')),
    onset_date TEXT
);
