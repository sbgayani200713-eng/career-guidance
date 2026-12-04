"""
Gemini AI integration + transparent rule-based fallback for CareerPath.

All AI outputs are clearly tagged as AI-generated recommendations (never absolute
truth) and always separated from verified official Indian/Telangana education facts.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from config import Config

logger = logging.getLogger(__name__)

QUIZ_DISCLAIMER = (
    "Important: A short career quiz cannot definitively determine your future. "
    "Use these suggestions as a starting point to explore subjects, talk with "
    "parents, teachers, and school counsellors, and verify admissions on official portals."
)

VERIFIED_PORTALS_REFERENCE = [
    {"name": "TGBIE (Telangana Intermediate)", "url": "https://tgbie.cgg.gov.in"},
    {"name": "TG POLYCET (Polytechnic)", "url": "https://tgpolycet.nic.in"},
    {"name": "TS ITI Admissions (DET)", "url": "https://iti.telangana.gov.in"},
    {"name": "Telangana ePASS Scholarships", "url": "https://telanganaepass.cgg.gov.in"},
    {"name": "National Scholarship Portal (NSP)", "url": "https://scholarships.gov.in"},
]


def _build_gemini_client():
    """Return an initialized google.genai Client if configured, else None."""
    if not Config.is_gemini_configured():
        return None
    try:
        from google import genai  # type: ignore

        return genai.Client(api_key=Config.GEMINI_API_KEY)
    except Exception as exc:
        logger.warning("Failed to initialize Gemini client: %s", exc)
        return None


def _rule_based_assessment(profile: dict[str, Any]) -> dict[str, Any]:
    """Deterministic, unbiased guidance engine used when Gemini API is unavailable."""
    subjects = {s.lower() for s in profile["favorite_subjects"]}
    interests = {i.lower() for i in profile["interests"]}
    strengths = {s.lower() for s in profile["strengths"]}
    work_style = profile["work_style"]
    fin = profile["financial_preference"]

    scores: dict[str, int] = {
        "MPC": 0,
        "BiPC": 0,
        "MEC": 0,
        "CEC": 0,
        "HEC": 0,
        "Polytechnic Diploma": 0,
        "ITI & Vocational": 0,
    }

    # Subject signals
    if "mathematics" in subjects:
        scores["MPC"] += 4
        scores["MEC"] += 3
        scores["Polytechnic Diploma"] += 3
    if "physics / chemistry" in subjects or "science" in subjects:
        scores["MPC"] += 3
        scores["BiPC"] += 3
        scores["Polytechnic Diploma"] += 2
    if "biology" in subjects:
        scores["BiPC"] += 5
    if "social studies / history / civics" in subjects:
        scores["HEC"] += 4
        scores["CEC"] += 3
    if "english / languages" in subjects:
        scores["HEC"] += 3
        scores["CEC"] += 2
    if "computer / coding" in subjects:
        scores["MPC"] += 3
        scores["Polytechnic Diploma"] += 3
        scores["MEC"] += 2
    if "drawing / art / craft" in subjects:
        scores["HEC"] += 2
        scores["Polytechnic Diploma"] += 2
        scores["ITI & Vocational"] += 2

    # Interest signals
    if "technology & coding" in interests or "machines & building things" in interests:
        scores["MPC"] += 3
        scores["Polytechnic Diploma"] += 4
        scores["ITI & Vocational"] += 2
    if "healthcare & helping people" in interests or "nature & agriculture" in interests:
        scores["BiPC"] += 4
    if "business, finance & numbers" in interests:
        scores["MEC"] += 4
        scores["CEC"] += 4
    if "law, society & public service" in interests:
        scores["HEC"] += 4
        scores["CEC"] += 3
    if "design, media & creativity" in interests:
        scores["HEC"] += 3
        scores["CEC"] += 2
        scores["MPC"] += 1
    if "hands-on trade & quick job skills" in interests:
        scores["ITI & Vocational"] += 5
        scores["Polytechnic Diploma"] += 4

    # Work style signals
    if work_style == "analytical_problem_solving":
        scores["MPC"] += 3
        scores["MEC"] += 2
    elif work_style == "hands_on_practical":
        scores["Polytechnic Diploma"] += 4
        scores["ITI & Vocational"] += 4
    elif work_style == "creative_design":
        scores["HEC"] += 2
        scores["CEC"] += 2
        scores["MPC"] += 1
    elif work_style == "people_helping_social":
        scores["BiPC"] += 3
        scores["HEC"] += 3
    elif work_style == "organized_business_leadership":
        scores["MEC"] += 3
        scores["CEC"] += 3

    # Financial & duration preference
    if fin == "low_cost_early_earning":
        scores["ITI & Vocational"] += 4
        scores["Polytechnic Diploma"] += 4
    elif fin == "govt_scholarship_supported":
        scores["Polytechnic Diploma"] += 2
        scores["MPC"] += 1
        scores["BiPC"] += 1
        scores["CEC"] += 1
        scores["HEC"] += 1

    # Tie-breaker strength boost
    if "practical tool & lab skills" in strengths:
        scores["Polytechnic Diploma"] += 2
        scores["ITI & Vocational"] += 2
    if "numerical & logical reasoning" in strengths:
        scores["MPC"] += 2
        scores["MEC"] += 2
    if "memory & life-science observation" in strengths:
        scores["BiPC"] += 2
    if "communication, writing & debate" in strengths:
        scores["HEC"] += 2
        scores["CEC"] += 2
    if "visual creativity & imagination" in strengths:
        scores["HEC"] += 1
        scores["CEC"] += 1
        scores["Polytechnic Diploma"] += 1
    if "organizing people & planning" in strengths:
        scores["MEC"] += 2
        scores["CEC"] += 2

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:3]

    pathway_meta = {
        "MPC": {
            "next_steps": "Join 2-year Intermediate MPC (TGBIE/CBSE) and build steady concepts for JEE Main / TG EAPCET / UCEED / BCA.",
            "careers": ["Software & AI Technology", "Engineering (Civil/Mech/EEE/ECE)", "Architecture & Product Design"],
        },
        "BiPC": {
            "next_steps": "Join 2-year Intermediate BiPC and prepare thoughtfully for NEET-UG (Medical) or TG EAPCET (Agriculture & Pharmacy).",
            "careers": ["Medicine (MBBS/BDS/AYUSH) & Pharmacy", "Agricultural & Veterinary Sciences", "Biotechnology & Nursing"],
        },
        "MEC": {
            "next_steps": "Join Intermediate MEC to keep both Commerce (B.Com, CA, BBA) and Maths-linked degrees (Economics, BCA) open via DOST.",
            "careers": ["Chartered Accountancy & Finance", "Business Analytics & Economics", "Software / BCA"],
        },
        "CEC": {
            "next_steps": "Join Intermediate CEC to focus on Accountancy, Economics, and Civics for B.Com, BBA, CA, or 5-year Law (CLAT).",
            "careers": ["Commerce, Banking & CA/CS", "Corporate & Civil Law (CLAT)", "Management & Public Administration"],
        },
        "HEC": {
            "next_steps": "Join Intermediate HEC to build strong depth in Polity, History, and Economics for Law (CLAT), Civil Services, Media, or Design.",
            "careers": ["Law & Judiciary (CLAT / TG LAWCET)", "Civil Services (UPSC / TGPSC)", "Journalism, Psychology & Design"],
        },
        "Polytechnic Diploma": {
            "next_steps": "Appear for TG POLYCET (Mathematics mandatory in 10th) for a 3-year practical Engineering Diploma, with job readiness or ECET B.Tech entry later.",
            "careers": ["Junior Engineer & Technical Specialist", "Lateral-Entry B.Tech via ECET", "Electronics & Computer Engineering"],
        },
        "ITI & Vocational": {
            "next_steps": "Apply through TS ITI merit admissions (iti.telangana.gov.in) or TGBIE Vocational for 1–2 year hands-on trades and apprenticeships.",
            "careers": ["Skilled Technician (Electrician/CNC/ATC)", "Railway & PSU Apprentice", "Self-Employment & Technical Entrepreneurship"],
        },
    }

    recommended_pathways = []
    recommended_careers = []
    seen_careers: set[str] = set()

    for code, _score in ranked:
        meta = pathway_meta[code]
        recommended_pathways.append(
            {
                "pathway": code,
                "why_it_fits": (
                    f"Aligns with your selected subjects ({', '.join(profile['favorite_subjects'][:2])}), "
                    f"interests ({', '.join(profile['interests'][:2])}), and working style."
                ),
                "next_steps": meta["next_steps"],
            }
        )
        for c in meta["careers"]:
            if c not in seen_careers and len(recommended_careers) < 4:
                seen_careers.add(c)
                recommended_careers.append(
                    {
                        "career": c,
                        "reason": f"Accessible through the {code} pathway based on your strengths and interests.",
                    }
                )

    fin_note = (
        "Because affordability or earlier job readiness matters to you, compare Government Junior Colleges, "
        "Government Polytechnics (via TG POLYCET), and Government ITIs first, and check eligibility for "
        "Telangana ePASS Post-Matric Scholarship and Central NSP/AICTE Pragati/Saksham schemes."
    )

    name_prefix = f"Hi {profile['student_name']}, here" if profile.get("student_name") else "Here"
    return {
        "summary": (
            f"{name_prefix} are personalized post-10th pathways tailored to your interests in "
            f"{', '.join(profile['interests'][:3])} and your favourite subjects "
            f"({', '.join(profile['favorite_subjects'][:3])})."
        ),
        "disclaimer": QUIZ_DISCLAIMER,
        "recommended_pathways": recommended_pathways,
        "recommended_careers": recommended_careers,
        "financial_and_scholarship_note": fin_note,
        "verified_portals_to_check": VERIFIED_PORTALS_REFERENCE,
    }


def generate_career_assessment(profile: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """
    Generate structured career assessment recommendations.
    Returns (result_dict, generation_mode) where mode is 'gemini_ai' or 'rule_based_fallback'.
    """
    client = _build_gemini_client()
    if client is None:
        return _rule_based_assessment(profile), "rule_based_fallback"

    prompt = f"""
You are a senior, unbiased Indian educational career counsellor guiding a student who has completed Class 10 (SSC) in India (Region: {profile['state_region']}).

Student Profile:
- Name: {profile.get('student_name') or 'Student'}
- Interests: {', '.join(profile['interests'])}
- Favourite Subjects: {', '.join(profile['favorite_subjects'])}
- Self-identified Strengths: {', '.join(profile['strengths'])}
- Preferred Working Style: {profile['work_style']}
- Financial & Duration Preference: {profile['financial_preference']}
- Student's Ambition / Note: {profile.get('ambition_note') or 'Exploring options'}

Strict Rules:
1. Be encouraging, practical, simple to read for a 15-16 year old, and completely unbiased (value Intermediate MPC/BiPC/MEC/CEC/HEC, Polytechnic Diploma, and ITI/Vocational equally when appropriate).
2. Include Telangana-specific context (e.g., TGBIE, TG POLYCET, TS ITI, DOST, TG EAPCET, Telangana ePASS) naturally if relevant to {profile['state_region']} or India.
3. NEVER invent college fees, cutoff marks, or fake scholarships.
4. Explicitly state that a short quiz does NOT definitively determine their future.

Return ONLY valid JSON (no markdown fences) matching this exact schema:
{{
  "summary": "2-3 sentence friendly summary",
  "disclaimer": "Clear reminder that a short quiz does not decide their future",
  "recommended_pathways": [
    {{
      "pathway": "MPC / BiPC / MEC / CEC / HEC / Polytechnic Diploma / ITI & Vocational",
      "why_it_fits": "Specific reason tied to student's profile",
      "next_steps": "Concrete post-10th steps and official exams/portals to check"
    }}
  ],
  "recommended_careers": [
    {{
      "career": "Career field title",
      "reason": "Why it suits them and how it connects to the pathway"
    }}
  ],
  "financial_and_scholarship_note": "Practical advice regarding government colleges, ePASS/NSP/AICTE scholarships without inventing numbers"
}}
"""
    try:
        response = client.models.generate_content(
            model=Config.GEMINI_MODEL,
            contents=prompt,
        )
        raw_text = (response.text or "").strip()
        if raw_text.startswith("```"):
            raw_text = raw_text.strip("`")
            if raw_text.lower().startswith("json"):
                raw_text = raw_text[4:].strip()
        parsed = json.loads(raw_text)

        # Normalize & guarantee required fields
        result = {
            "summary": str(parsed.get("summary") or "Here are balanced post-10th options to explore."),
            "disclaimer": str(parsed.get("disclaimer") or QUIZ_DISCLAIMER),
            "recommended_pathways": parsed.get("recommended_pathways", [])[:3],
            "recommended_careers": parsed.get("recommended_careers", [])[:4],
            "financial_and_scholarship_note": str(
                parsed.get("financial_and_scholarship_note")
                or "Check Government Junior Colleges, Polytechnics, Telangana ePASS, and NSP for financial support."
            ),
            "verified_portals_to_check": VERIFIED_PORTALS_REFERENCE,
        }
        if not result["recommended_pathways"]:
            return _rule_based_assessment(profile), "rule_based_fallback"
        return result, "gemini_ai"
    except Exception as exc:
        logger.warning("Gemini assessment failed, falling back to rule-based engine: %s", exc)
        return _rule_based_assessment(profile), "rule_based_fallback"


def _rule_based_chat_reply(message: str) -> str:
    """Helpful, verified-portal-grounded fallback reply when Gemini API is unavailable."""
    q = message.lower()

    if any(k in q for k in ("polycet", "polytechnic", "diploma")):
        return (
            "A **Polytechnic Diploma** is a 3-year practical course you can join right after Class 10.\n\n"
            "**Verified Facts:**\n"
            "- In Telangana, admissions happen through **TG POLYCET** (conducted by SBTET Telangana: https://tgpolycet.nic.in).\n"
            "- Mathematics in Class 10 is mandatory for Engineering/Technology diplomas (Biology/Physics/Chemistry for D.Pharm).\n"
            "- After your 3-year diploma, you can apply for technician/Junior Engineer jobs OR join **2nd-year B.Tech** directly via **TG ECET**.\n\n"
            "*Guidance Note: Add your `GEMINI_API_KEY` in `.env` to unlock full conversational AI responses.*"
        )

    if any(k in q for k in ("iti", "vocational", "quick job", "trade")):
        return (
            "**ITI & Vocational Courses** focus on hands-on skills and faster job readiness (1 to 2 years after Class 10).\n\n"
            "**Verified Facts:**\n"
            "- In Telangana, Government ITI / ATC admissions are **merit-based on Class 10 (SSC) marks** with no entrance exam (portal: https://iti.telangana.gov.in).\n"
            "- Popular trades include Electrician, Fitter, COPA (Computer Operator), Electronics Mechanic, and modern ATC trades.\n"
            "- You can also do apprenticeships or later enter Polytechnic 2nd year for eligible 2-year trades.\n\n"
            "*Guidance Note: Configure `GEMINI_API_KEY` in `.env` for live Gemini AI chat.*"
        )

    if any(k in q for k in ("scholarship", "epass", "fee", "money", "nsp", "pragati")):
        return (
            "Several **verified Government & CSR scholarships** support post-10th students in India and Telangana:\n\n"
            "- **Telangana ePASS Post-Matric Scholarship** (https://telanganaepass.cgg.gov.in): Supports eligible SC, ST, BC, EBC, Minority, and PWD students in Intermediate, ITI, Polytechnic, Degree, and Professional courses (min 75% attendance required).\n"
            "- **National Scholarship Portal (NSP)** (https://scholarships.gov.in): Hosts **NMMSS** continuation (Classes 11–12), **AICTE Pragati** (₹50,000/yr for girl students in Technical Diploma/Degree), and **AICTE Saksham** (₹50,000/yr for specially-abled students).\n"
            "- Check the **Scholarship Finder** page on CareerPath for full eligibility details and official links."
        )

    if any(k in q for k in ("mpc", "bipc", "mec", "cec", "hec", "stream", "10th", "choose")):
        return (
            "Choosing after Class 10 depends on what subjects you enjoy and what kind of work excites you:\n\n"
            "- **MPC (Maths, Physics, Chemistry):** Engineering, Technology, Architecture, Defence (NDA), Design.\n"
            "- **BiPC (Biology, Physics, Chemistry):** Medicine (NEET-UG), Pharmacy, Nursing, Agriculture & Veterinary.\n"
            "- **MEC / CEC (Commerce & Economics):** Chartered Accountancy (CA), B.Com, BBA, Finance, Law (CLAT); MEC keeps Maths-based degrees like BCA open.\n"
            "- **HEC (History, Economics, Civics):** Law (CLAT), Civil Services foundation, Journalism, Humanities.\n"
            "- **Polytechnic (3 yrs) / ITI (1–2 yrs):** Practical engineering or skilled trade paths right after 10th.\n\n"
            "Try our **AI Career Assessment** to match your interests and strengths!"
        )

    if any(k in q for k in ("law", "clat", "nalsar", "doctor", "neet", "jee", "design", "nid", "nift")):
        return (
            "Here are verified national/Telangana pathways for major careers:\n\n"
            "- **Law:** Any 10+2 stream (HEC/CEC popular) -> **CLAT** (https://consortiumofnlus.ac.in) for NLUs like **NALSAR Hyderabad**, or **TG LAWCET** for state law colleges.\n"
            "- **Medicine:** 10+2 **BiPC** -> **NEET-UG** (https://neet.nta.nic.in) + **KNRUHS** counselling in Telangana.\n"
            "- **Engineering:** 10+2 **MPC** -> **JEE Main** / **TG EAPCET** (or Polytechnic Diploma + **TG ECET**).\n"
            "- **Design:** Any 10+2 stream -> **NID DAT** (https://admissions.nid.edu), **NIFTEE** (NIFT Hyderabad), or **UCEED** (IIT Hyderabad B.Des).\n\n"
            "*Note: Live Gemini AI is currently in offline fallback mode because `GEMINI_API_KEY` is not configured.*"
        )

    return (
        "Thank you for your question! As a Class 10 student in India, you can explore **Intermediate streams** (MPC, BiPC, MEC, CEC, HEC), "
        "**3-year Polytechnic Diplomas** (via TG POLYCET in Telangana), or **1–2 year ITI/Vocational courses**.\n\n"
        "You can ask me specific questions like:\n"
        "- *'What is the difference between MPC and Polytechnic?'*\n"
        "- *'Which scholarships are available in Telangana after 10th?'*\n"
        "- *'What careers can I choose without Mathematics?'*\n\n"
        "*Note: Currently running in verified offline guidance mode. Set `GEMINI_API_KEY` in `.env` to enable full Gemini AI responses.*"
    )


def generate_chat_reply(message: str, history: list[dict[str, str]]) -> tuple[str, str]:
    """
    Generate a simple-English, unbiased career guidance reply.
    Returns (reply_text, generation_mode).
    """
    client = _build_gemini_client()
    if client is None:
        return _rule_based_chat_reply(message), "rule_based_fallback"

    history_block = ""
    if history:
        formatted = [f"{'Student' if h['role'] == 'user' else 'Counselor'}: {h['content']}" for h in history]
        history_block = "Recent conversation:\n" + "\n".join(formatted) + "\n\n"

    prompt = f"""
You are CareerPath AI, a warm, unbiased educational career guidance assistant for students who have completed Class 10 in India (with special familiarity with Telangana pathways like TGBIE, TG POLYCET, TS ITI, DOST, TG EAPCET, KNRUHS, and Telangana ePASS).

Guidelines:
1. Answer in clear, simple English that a 15-16 year old student and their parents can easily understand.
2. Be unbiased: never push only Engineering or Medicine. Respect Polytechnic, ITI, Commerce, Humanities, Law, Design, Agriculture, and Government job paths equally.
3. Never invent college fees, cutoff ranks, seat counts, or scholarship deadlines. If asked for exact current fees/dates, direct the student to official portals (tgbie.cgg.gov.in, tgpolycet.nic.in, iti.telangana.gov.in, dost.cgg.gov.in, eapcet.tgche.ac.in, telanganaepass.cgg.gov.in, scholarships.gov.in).
4. Briefly separate verified portal facts from general advice when helpful, and keep answers concise (around 120–220 words) using short bullet points.

{history_block}Student's Question: {message}
"""
    try:
        response = client.models.generate_content(
            model=Config.GEMINI_MODEL,
            contents=prompt,
        )
        reply = (response.text or "").strip()
        if not reply:
            return _rule_based_chat_reply(message), "rule_based_fallback"
        return reply, "gemini_ai"
    except Exception as exc:
        logger.warning("Gemini chat failed, falling back to rule-based reply: %s", exc)
        return _rule_based_chat_reply(message), "rule_based_fallback"
