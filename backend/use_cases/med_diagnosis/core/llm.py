from __future__ import annotations
import os
import re
import json


def get_llm_client():
    provider = os.getenv("EMBEDDING_PROVIDER", "hash_fallback")
    if provider == "azure_openai":
        from openai import AzureOpenAI
        return AzureOpenAI(
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", ""),
        )
    return None


def chat_completion(messages: list[dict], model: str = None, temperature: float = 0.0) -> str:
    client = get_llm_client()
    if client is not None:
        deployment = model or os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-4o")
        try:
            resp = client.chat.completions.create(
                model=deployment,
                messages=messages,
                temperature=temperature,
                max_tokens=2048,
            )
            return resp.choices[0].message.content or ""
        except Exception as e:
            return f"LLM error: {e}"

    # No LLM — use rule-based fallback
    return _rule_based_completion(messages)


def _rule_based_completion(messages: list[dict]) -> str:
    """Rule-based SQL generation and answer synthesis without any LLM."""
    system = messages[0]["content"] if messages else ""
    user = messages[-1]["content"] if len(messages) > 1 else (messages[0]["content"] if messages else "")

    # Detect what kind of completion is needed
    if _is_sql_request(system, user):
        return _generate_sql_from_question(user)
    if _is_synthesis_request(system, user):
        return _synthesize_from_context(messages)
    if _is_followup_request(system, user):
        return _generate_followups(user)
    return "No LLM configured. Please set EMBEDDING_PROVIDER=azure_openai in .env for natural language answers."


def _is_sql_request(system: str, user: str) -> bool:
    return "sql" in system.lower() or "SELECT" in user.upper() or "SCHEMA CONTEXT" in user


def _is_synthesis_request(system: str, user: str) -> bool:
    return "clinical data analyst" in system.lower() or ("Results:" in user and "SQL:" in user)


def _is_followup_request(system: str, user: str) -> bool:
    return "follow-up" in system.lower() or "follow up" in system.lower()


def _generate_sql_from_question(user_content: str) -> str:
    """Generate SQL from question using keyword rules — no LLM needed."""
    # Extract the actual question from the user content
    q_match = re.search(r"Question:\s*(.+?)(?:\n|$)", user_content, re.I)
    question = q_match.group(1).strip() if q_match else user_content
    q = question.lower()

    max_rows = 100
    mr_match = re.search(r"LIMIT (\d+)", user_content)
    if mr_match:
        max_rows = int(mr_match.group(1))

    # COUNT queries
    if re.search(r"\bhow many\b", q):
        if "hba1c" in q or "a1c" in q:
            threshold = _extract_number(q, default=9.0)
            return f"SELECT COUNT(*) as count FROM lab_result WHERE LOWER(test_name)='hba1c' AND result_value > {threshold} LIMIT {max_rows};"
        if "diabetes" in q or "diabetic" in q or "t2dm" in q:
            return f"SELECT COUNT(DISTINCT p.patient_id) as count FROM patient p JOIN diagnosis d ON p.patient_id=d.patient_id WHERE LOWER(d.description) LIKE '%diabetes%' AND d.certainty='Confirmed' LIMIT {max_rows};"
        if "metformin" in q:
            return f"SELECT COUNT(*) as count FROM medication WHERE LOWER(drug_name)='metformin' AND status='Active' LIMIT {max_rows};"
        if "prescription" in q or "medication" in q or "active" in q:
            return f"SELECT COUNT(*) as count FROM medication WHERE status='Active' LIMIT {max_rows};"
        if "patient" in q:
            return f"SELECT COUNT(*) as count FROM patient LIMIT {max_rows};"
        return f"SELECT COUNT(*) as count FROM patient LIMIT {max_rows};"

    # Average queries
    if re.search(r"\baverage\b|\bavg\b", q):
        if "hba1c" in q or "a1c" in q:
            if "diabet" in q:
                return (f"SELECT AVG(lr.result_value) as avg_hba1c FROM lab_result lr "
                        f"JOIN patient p ON lr.patient_id=p.patient_id "
                        f"JOIN diagnosis d ON p.patient_id=d.patient_id "
                        f"WHERE LOWER(lr.test_name)='hba1c' AND LOWER(d.description) LIKE '%diabetes%' LIMIT {max_rows};")
            return f"SELECT AVG(result_value) as avg_hba1c FROM lab_result WHERE LOWER(test_name)='hba1c' LIMIT {max_rows};"
        if "age" in q:
            return f"SELECT AVG(age) as avg_age FROM patient LIMIT {max_rows};"

    # List / show queries
    if re.search(r"\blist\b|\bshow\b|\bfind\b|\bwhich\b", q):
        # Abnormal creatinine
        if "creatinine" in q and ("abnormal" in q or "high" in q):
            days = _extract_number(q, default=30)
            return (f"SELECT p.patient_id, p.mrn, lr.result_value, lr.unit, lr.abnormal_flag, lr.result_date "
                    f"FROM lab_result lr JOIN patient p ON lr.patient_id=p.patient_id "
                    f"WHERE LOWER(lr.test_name)='creatinine' AND lr.abnormal_flag IN ('High','Critical') "
                    f"AND lr.result_date >= date('now','-{int(days)} days') "
                    f"ORDER BY lr.result_date DESC LIMIT {max_rows};")
        # Both hypertension and CKD
        if ("hypertension" in q or "htn" in q) and ("kidney" in q or "ckd" in q):
            return (f"SELECT DISTINCT p.patient_id, p.mrn, p.age, p.sex FROM patient p "
                    f"WHERE p.patient_id IN (SELECT patient_id FROM diagnosis WHERE LOWER(description) LIKE '%hypertension%' AND certainty='Confirmed') "
                    f"AND p.patient_id IN (SELECT patient_id FROM diagnosis WHERE LOWER(description) LIKE '%kidney%' AND certainty='Confirmed') "
                    f"LIMIT {max_rows};")
        # Patients with diabetes
        if "diabet" in q and "patient" in q:
            return (f"SELECT p.patient_id, p.mrn, p.age, p.sex, d.icd10_code, d.description "
                    f"FROM patient p JOIN diagnosis d ON p.patient_id=d.patient_id "
                    f"WHERE LOWER(d.description) LIKE '%diabetes%' AND d.certainty='Confirmed' "
                    f"LIMIT {max_rows};")
        # Critical lab results
        if "critical" in q and ("lab" in q or "result" in q):
            return (f"SELECT p.patient_id, p.mrn, lr.test_name, lr.result_value, lr.unit, lr.result_date "
                    f"FROM lab_result lr JOIN patient p ON lr.patient_id=p.patient_id "
                    f"WHERE lr.abnormal_flag='Critical' ORDER BY lr.result_date DESC LIMIT {max_rows};")
        # Medications / prescriptions
        if "metformin" in q:
            return (f"SELECT p.patient_id, p.mrn, m.drug_name, m.dose, m.status "
                    f"FROM medication m JOIN patient p ON m.patient_id=p.patient_id "
                    f"WHERE LOWER(m.drug_name)='metformin' AND m.status='Active' LIMIT {max_rows};")

    # Diagnosis counts by ICD-10
    if ("count" in q or "diagnos" in q) and ("icd" in q or "code" in q or "chapter" in q):
        return (f"SELECT icd10_code, description, COUNT(*) as count "
                f"FROM diagnosis WHERE certainty='Confirmed' "
                f"GROUP BY icd10_code, description ORDER BY count DESC LIMIT {max_rows};")

    # HbA1c above threshold with diabetes
    if ("hba1c" in q or "a1c" in q) and ("above" in q or "greater" in q or ">" in q or "high" in q):
        threshold = _extract_number(q, default=9.0)
        return (f"SELECT p.patient_id, p.mrn, p.age, lr.result_value as hba1c, lr.result_date "
                f"FROM lab_result lr JOIN patient p ON lr.patient_id=p.patient_id "
                f"JOIN diagnosis d ON p.patient_id=d.patient_id "
                f"WHERE LOWER(lr.test_name)='hba1c' AND lr.result_value > {threshold} "
                f"AND LOWER(d.description) LIKE '%diabetes%' "
                f"ORDER BY lr.result_value DESC LIMIT {max_rows};")

    # Default: return patients
    return f"SELECT patient_id, mrn, age, sex, primary_diagnosis FROM patient LIMIT {max_rows};"


def _extract_number(text: str, default: float = 0.0) -> float:
    """Extract first number from text."""
    m = re.search(r"(\d+(?:\.\d+)?)", text)
    return float(m.group(1)) if m else default


def _synthesize_from_context(messages: list[dict]) -> str:
    """Build a natural language answer from SQL + rows without LLM."""
    user_content = messages[-1]["content"] if len(messages) > 1 else ""

    q_match = re.search(r"Question:\s*(.+?)(?:\n|$)", user_content, re.I)
    question = q_match.group(1).strip() if q_match else ""

    sql_match = re.search(r"SQL:\s*(.+?)(?:\nResults:|$)", user_content, re.I | re.S)
    sql = sql_match.group(1).strip() if sql_match else ""

    rows_match = re.search(r"Results:\s*(\[.+?\])", user_content, re.S)
    rows = []
    if rows_match:
        try:
            rows = json.loads(rows_match.group(1))
        except Exception:
            rows = []

    if not rows:
        return "No matching records were found for your query."

    # COUNT result
    if len(rows) == 1 and len(rows[0]) == 1:
        key = list(rows[0].keys())[0]
        val = rows[0][key]
        if "count" in key.lower() or "avg" in key.lower():
            label = "average" if "avg" in key.lower() else "total"
            unit = "%" if "hba1c" in sql.lower() else ""
            return f"The {label} is **{val}{unit}** based on the available clinical data."

    # AVG result
    if len(rows) == 1 and any("avg" in k.lower() for k in rows[0]):
        key = [k for k in rows[0] if "avg" in k.lower()][0]
        return f"The average value is **{round(float(rows[0][key]), 2)}** based on the clinical records."

    # Multiple rows
    col_names = list(rows[0].keys())
    summary = f"Found **{len(rows)} record(s)**"
    if question:
        summary += f" for: _{question}_"
    summary += f"\n\nColumns: {', '.join(col_names)}"

    # Show first few rows as a summary
    preview = []
    for row in rows[:5]:
        preview.append(" | ".join(f"{k}: {v}" for k, v in row.items()))
    summary += "\n\n" + "\n".join(preview)
    if len(rows) > 5:
        summary += f"\n\n...and {len(rows) - 5} more rows."

    return summary


def _generate_followups(user_content: str) -> str:
    """Generate follow-up questions based on the question/answer context."""
    q_match = re.search(r"Q:\s*(.+?)(?:\n|$)", user_content, re.I)
    question = q_match.group(1).lower() if q_match else user_content.lower()

    if "hba1c" in question or "diabetes" in question:
        followups = [
            "What is the average HbA1c for these patients?",
            "Which of these patients are on metformin?",
            "Show their most recent lab results",
        ]
    elif "creatinine" in question or "kidney" in question or "ckd" in question:
        followups = [
            "What medications are these patients on?",
            "Show their eGFR values",
            "Which providers are treating these patients?",
        ]
    elif "medication" in question or "metformin" in question or "prescription" in question:
        followups = [
            "What diagnoses do these patients have?",
            "Show their latest HbA1c results",
            "How many are also on insulin?",
        ]
    else:
        followups = [
            "Show me more details about these patients",
            "Filter results by date range",
            "Which providers are involved?",
        ]
    return json.dumps(followups)
