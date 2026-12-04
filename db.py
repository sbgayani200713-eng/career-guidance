"""MySQL database layer with connection pooling, schema setup, and safe read fallback."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import mysql.connector
from mysql.connector import Error as MySQLError
from mysql.connector import pooling

from config import Config
from database.verified_seed import CAREERS, COLLEGES, PATHWAYS, SCHOLARSHIPS

logger = logging.getLogger(__name__)

_pool: pooling.MySQLConnectionPool | None = None


def _get_pool() -> pooling.MySQLConnectionPool:
    """Create or return the singleton MySQL connection pool."""
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="careerpath_pool",
            pool_size=5,
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            charset="utf8mb4",
            use_unicode=True,
            connection_timeout=4,
        )
    return _pool


def check_db_health() -> dict[str, Any]:
    """Check whether MySQL is reachable and initialized."""
    try:
        conn = _get_pool().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            return {"connected": True, "database": Config.MYSQL_DATABASE, "error": None}
        finally:
            conn.close()
    except MySQLError as exc:
        return {"connected": False, "database": Config.MYSQL_DATABASE, "error": str(exc)}


def init_db() -> None:
    """Create database & tables from schema.sql and upsert verified seed records."""
    schema_path = Path(__file__).resolve().parent / "schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")

    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        charset="utf8mb4",
        use_unicode=True,
    )
    try:
        cursor = conn.cursor()
        for statement in [s.strip() for s in schema_sql.split(";") if s.strip()]:
            cursor.execute(statement)
        conn.commit()

        # Upsert Pathways
        pathway_sql = """
            INSERT INTO pathways (
                slug, code, name, category, duration, eligibility, core_subjects,
                further_study_options, entrance_exams, telangana_notes,
                official_portal_name, official_portal_url, is_verified
            ) VALUES (
                %(slug)s, %(code)s, %(name)s, %(category)s, %(duration)s, %(eligibility)s, %(core_subjects)s,
                %(further_study_options)s, %(entrance_exams)s, %(telangana_notes)s,
                %(official_portal_name)s, %(official_portal_url)s, TRUE
            )
            ON DUPLICATE KEY UPDATE
                code=VALUES(code), name=VALUES(name), category=VALUES(category),
                duration=VALUES(duration), eligibility=VALUES(eligibility),
                core_subjects=VALUES(core_subjects), further_study_options=VALUES(further_study_options),
                entrance_exams=VALUES(entrance_exams), telangana_notes=VALUES(telangana_notes),
                official_portal_name=VALUES(official_portal_name), official_portal_url=VALUES(official_portal_url)
        """
        for row in PATHWAYS:
            cursor.execute(pathway_sql, row)

        # Upsert Careers
        career_sql = """
            INSERT INTO careers (
                slug, title, domain, recommended_10th_pathway, qualifications,
                key_skills, entrance_exams, career_opportunities, telangana_pathway_note,
                official_source_name, official_source_url, is_verified
            ) VALUES (
                %(slug)s, %(title)s, %(domain)s, %(recommended_10th_pathway)s, %(qualifications)s,
                %(key_skills)s, %(entrance_exams)s, %(career_opportunities)s, %(telangana_pathway_note)s,
                %(official_source_name)s, %(official_source_url)s, TRUE
            )
            ON DUPLICATE KEY UPDATE
                title=VALUES(title), domain=VALUES(domain),
                recommended_10th_pathway=VALUES(recommended_10th_pathway),
                qualifications=VALUES(qualifications), key_skills=VALUES(key_skills),
                entrance_exams=VALUES(entrance_exams), career_opportunities=VALUES(career_opportunities),
                telangana_pathway_note=VALUES(telangana_pathway_note),
                official_source_name=VALUES(official_source_name), official_source_url=VALUES(official_source_url)
        """
        for row in CAREERS:
            cursor.execute(career_sql, row)

        # Refresh Colleges & Scholarships cleanly if empty to avoid duplicates
        cursor.execute("SELECT COUNT(*) FROM colleges")
        if cursor.fetchone()[0] == 0:
            college_sql = """
                INSERT INTO colleges (
                    name, state, district, institution_type, course_stream,
                    courses_offered, eligibility, admission_mode, fee_information,
                    telangana_highlight, official_website, admission_portal_url,
                    verification_source, is_verified
                ) VALUES (
                    %(name)s, %(state)s, %(district)s, %(institution_type)s, %(course_stream)s,
                    %(courses_offered)s, %(eligibility)s, %(admission_mode)s, %(fee_information)s,
                    %(telangana_highlight)s, %(official_website)s, %(admission_portal_url)s,
                    %(verification_source)s, TRUE
                )
            """
            for row in COLLEGES:
                cursor.execute(college_sql, row)

        cursor.execute("SELECT COUNT(*) FROM scholarships")
        if cursor.fetchone()[0] == 0:
            scholarship_sql = """
                INSERT INTO scholarships (
                    name, provider_type, provider_name, education_level,
                    eligibility_summary, income_limit, benefit_summary,
                    application_window, official_portal_name, official_url, is_verified
                ) VALUES (
                    %(name)s, %(provider_type)s, %(provider_name)s, %(education_level)s,
                    %(eligibility_summary)s, %(income_limit)s, %(benefit_summary)s,
                    %(application_window)s, %(official_portal_name)s, %(official_url)s, TRUE
                )
            """
            for row in SCHOLARSHIPS:
                cursor.execute(scholarship_sql, row)

        conn.commit()
        cursor.close()
    finally:
        conn.close()


def _fetch_all(query: str, params: tuple[Any, ...] = ()) -> tuple[list[dict[str, Any]], bool]:
    """Execute a SELECT query on MySQL; returns (rows, from_mysql)."""
    conn = _get_pool().get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cursor.close()
        return rows, True
    finally:
        conn.close()


def get_pathways(category: str | None = None, search: str | None = None) -> dict[str, Any]:
    """Fetch education pathways filtered by category or search term."""
    clauses = []
    params: list[Any] = []
    if category and category.lower() != "all":
        clauses.append("category = %s")
        params.append(category)
    if search:
        like = f"%{search}%"
        clauses.append("(name LIKE %s OR code LIKE %s OR core_subjects LIKE %s OR further_study_options LIKE %s)")
        params.extend([like, like, like, like])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    try:
        rows, _ = _fetch_all(f"SELECT * FROM pathways {where} ORDER BY id ASC", tuple(params))
        return {"items": rows, "source": "mysql"}
    except MySQLError as exc:
        logger.warning("MySQL unavailable for pathways, using verified fallback: %s", exc)
        filtered = []
        q = (search or "").lower()
        for item in PATHWAYS:
            if category and category.lower() != "all" and item["category"] != category:
                continue
            if q and q not in f"{item['name']} {item['code']} {item['core_subjects']} {item['further_study_options']}".lower():
                continue
            filtered.append({**item, "is_verified": True})
        return {"items": filtered, "source": "verified_local_fallback"}


def get_careers(domain: str | None = None, search: str | None = None) -> dict[str, Any]:
    """Fetch career entries filtered by domain or search term."""
    clauses = []
    params: list[Any] = []
    if domain and domain.lower() != "all":
        clauses.append("domain = %s")
        params.append(domain)
    if search:
        like = f"%{search}%"
        clauses.append("(title LIKE %s OR domain LIKE %s OR key_skills LIKE %s OR career_opportunities LIKE %s OR entrance_exams LIKE %s)")
        params.extend([like, like, like, like, like])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    try:
        rows, _ = _fetch_all(f"SELECT * FROM careers {where} ORDER BY id ASC", tuple(params))
        return {"items": rows, "source": "mysql"}
    except MySQLError as exc:
        logger.warning("MySQL unavailable for careers, using verified fallback: %s", exc)
        filtered = []
        q = (search or "").lower()
        for item in CAREERS:
            if domain and domain.lower() != "all" and item["domain"] != domain:
                continue
            if q and q not in f"{item['title']} {item['domain']} {item['key_skills']} {item['career_opportunities']} {item['entrance_exams']}".lower():
                continue
            filtered.append({**item, "is_verified": True})
        return {"items": filtered, "source": "verified_local_fallback"}


def get_colleges(
    state: str | None = None,
    district: str | None = None,
    course: str | None = None,
    search: str | None = None,
) -> dict[str, Any]:
    """Fetch colleges filtered by state, district, course stream, or keyword."""
    clauses = []
    params: list[Any] = []
    if state and state.lower() != "all":
        clauses.append("state = %s")
        params.append(state)
    if district and district.lower() != "all":
        clauses.append("district = %s")
        params.append(district)
    if course and course.lower() != "all":
        clauses.append("course_stream LIKE %s")
        params.append(f"%{course}%")
    if search:
        like = f"%{search}%"
        clauses.append("(name LIKE %s OR courses_offered LIKE %s OR admission_mode LIKE %s OR district LIKE %s)")
        params.extend([like, like, like, like])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    try:
        rows, _ = _fetch_all(
            f"SELECT * FROM colleges {where} ORDER BY telangana_highlight DESC, id ASC",
            tuple(params),
        )
        return {"items": rows, "source": "mysql"}
    except MySQLError as exc:
        logger.warning("MySQL unavailable for colleges, using verified fallback: %s", exc)
        filtered = []
        q = (search or "").lower()
        c = (course or "").lower()
        for item in COLLEGES:
            if state and state.lower() != "all" and item["state"] != state:
                continue
            if district and district.lower() != "all" and item["district"] != district:
                continue
            if c and c != "all" and c not in item["course_stream"].lower():
                continue
            if q and q not in f"{item['name']} {item['courses_offered']} {item['admission_mode']} {item['district']}".lower():
                continue
            filtered.append({**item, "is_verified": True})
        return {"items": filtered, "source": "verified_local_fallback"}


def get_college_filters() -> dict[str, Any]:
    """Return distinct states, districts by state, and course streams for filters."""
    result = get_colleges()
    items = result["items"]
    states = sorted({row["state"] for row in items})
    districts_by_state: dict[str, list[str]] = {}
    streams = sorted({row["course_stream"] for row in items})
    for row in items:
        districts_by_state.setdefault(row["state"], [])
        if row["district"] not in districts_by_state[row["state"]]:
            districts_by_state[row["state"]].append(row["district"])
    for state_key in districts_by_state:
        districts_by_state[state_key].sort()
    return {
        "states": states,
        "districts_by_state": districts_by_state,
        "course_streams": streams,
        "source": result["source"],
    }


def get_scholarships(provider_type: str | None = None, search: str | None = None) -> dict[str, Any]:
    """Fetch verified scholarships filtered by provider type or keyword."""
    clauses = []
    params: list[Any] = []
    if provider_type and provider_type.lower() != "all":
        clauses.append("provider_type = %s")
        params.append(provider_type)
    if search:
        like = f"%{search}%"
        clauses.append("(name LIKE %s OR education_level LIKE %s OR eligibility_summary LIKE %s OR provider_name LIKE %s)")
        params.extend([like, like, like, like])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    try:
        rows, _ = _fetch_all(f"SELECT * FROM scholarships {where} ORDER BY id ASC", tuple(params))
        return {"items": rows, "source": "mysql"}
    except MySQLError as exc:
        logger.warning("MySQL unavailable for scholarships, using verified fallback: %s", exc)
        filtered = []
        q = (search or "").lower()
        for item in SCHOLARSHIPS:
            if provider_type and provider_type.lower() != "all" and item["provider_type"] != provider_type:
                continue
            if q and q not in f"{item['name']} {item['education_level']} {item['eligibility_summary']} {item['provider_name']}".lower():
                continue
            filtered.append({**item, "is_verified": True})
        return {"items": filtered, "source": "verified_local_fallback"}


def save_assessment_session(payload: dict[str, Any], result: dict[str, Any], mode: str) -> bool:
    """Persist an AI career assessment session to MySQL if available."""
    try:
        conn = _get_pool().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO assessment_sessions (
                    student_name, state_region, interests_json, favorite_subjects_json,
                    strengths_json, work_style, financial_preference, ambition_note,
                    ai_recommendations_json, generation_mode
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    payload.get("student_name") or None,
                    payload.get("state_region", "Telangana"),
                    json.dumps(payload.get("interests", [])),
                    json.dumps(payload.get("favorite_subjects", [])),
                    json.dumps(payload.get("strengths", [])),
                    payload.get("work_style", ""),
                    payload.get("financial_preference", ""),
                    payload.get("ambition_note") or None,
                    json.dumps(result),
                    mode,
                ),
            )
            conn.commit()
            cursor.close()
            return True
        finally:
            conn.close()
    except MySQLError as exc:
        logger.warning("Could not persist assessment session to MySQL: %s", exc)
        return False


def save_chat_log(session_token: str, user_message: str, bot_reply: str, mode: str) -> bool:
    """Persist a chatbot Q&A turn to MySQL if available."""
    try:
        conn = _get_pool().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO chat_logs (session_token, user_message, bot_reply, generation_mode)
                VALUES (%s, %s, %s, %s)
                """,
                (session_token, user_message, bot_reply, mode),
            )
            conn.commit()
            cursor.close()
            return True
        finally:
            conn.close()
    except MySQLError as exc:
        logger.warning("Could not persist chat log to MySQL: %s", exc)
        return False
