"""REST API endpoints for CareerPath."""

from flask import Blueprint, jsonify, request

from config import Config
from database.db import (
    check_db_health,
    get_careers,
    get_college_filters,
    get_colleges,
    get_pathways,
    get_scholarships,
    save_assessment_session,
    save_chat_log,
)
from services.gemini_service import generate_career_assessment, generate_chat_reply
from services.validation import clean_text, validate_assessment_payload, validate_chat_payload

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.get("/health")
def health():
    """Return service status including MySQL and Gemini API readiness."""
    db_status = check_db_health()
    return jsonify(
        {
            "status": "ok",
            "mysql": db_status,
            "gemini_configured": Config.is_gemini_configured(),
            "gemini_model": Config.GEMINI_MODEL,
        }
    )


@api_bp.get("/pathways")
def list_pathways():
    """List verified post-10th education pathways with optional filtering."""
    category = clean_text(request.args.get("category", "all"), 50)
    search = clean_text(request.args.get("q", ""), 100)
    data = get_pathways(category=category, search=search)
    return jsonify({"success": True, **data})


@api_bp.get("/careers")
def list_careers():
    """List verified career exploration tracks with optional domain/keyword filters."""
    domain = clean_text(request.args.get("domain", "all"), 50)
    search = clean_text(request.args.get("q", ""), 100)
    data = get_careers(domain=domain, search=search)
    return jsonify({"success": True, **data})


@api_bp.get("/colleges")
def list_colleges():
    """List verified colleges with state, district, course, and keyword filters."""
    state = clean_text(request.args.get("state", "all"), 80)
    district = clean_text(request.args.get("district", "all"), 80)
    course = clean_text(request.args.get("course", "all"), 80)
    search = clean_text(request.args.get("q", ""), 100)
    data = get_colleges(state=state, district=district, course=course, search=search)
    filters = get_college_filters()
    return jsonify({"success": True, **data, "filters": filters})


@api_bp.get("/scholarships")
def list_scholarships():
    """List verified government and private scholarships."""
    provider_type = clean_text(request.args.get("provider_type", "all"), 80)
    search = clean_text(request.args.get("q", ""), 100)
    data = get_scholarships(provider_type=provider_type, search=search)
    return jsonify({"success": True, **data})


@api_bp.post("/assessment")
def submit_assessment():
    """Validate quiz responses, generate AI guidance, and store session in MySQL."""
    payload = request.get_json(silent=True)
    cleaned, error = validate_assessment_payload(payload)
    if error or cleaned is None:
        return jsonify({"success": False, "error": error or "Invalid input."}), 400

    recommendations, mode = generate_career_assessment(cleaned)
    saved = save_assessment_session(cleaned, recommendations, mode)

    return jsonify(
        {
            "success": True,
            "generation_mode": mode,
            "is_ai_generated": True,
            "saved_to_db": saved,
            "profile": {
                "student_name": cleaned["student_name"],
                "state_region": cleaned["state_region"],
            },
            "recommendations": recommendations,
        }
    )


@api_bp.post("/chat")
def chat_endpoint():
    """Answer student career questions in simple English via Gemini AI or fallback."""
    payload = request.get_json(silent=True)
    cleaned, error = validate_chat_payload(payload)
    if error or cleaned is None:
        return jsonify({"success": False, "error": error or "Invalid input."}), 400

    reply, mode = generate_chat_reply(cleaned["message"], cleaned["history"])
    saved = save_chat_log(cleaned["session_token"], cleaned["message"], reply, mode)

    return jsonify(
        {
            "success": True,
            "reply": reply,
            "generation_mode": mode,
            "is_ai_generated": True,
            "saved_to_db": saved,
        }
    )
