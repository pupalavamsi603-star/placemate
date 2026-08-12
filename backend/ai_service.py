"""Skill-gap analysis service.

Deterministic scoring is the source of truth. A replaceable AI provider only adds
narrative summary + recommendations, and its output is validated before use.
"""

import json
import logging
import os
import re
from typing import Dict, List, Optional

from assessments import ROLE_REQUIREMENTS

logger = logging.getLogger(__name__)

AI_PROVIDER = os.environ.get("AI_PROVIDER", "anthropic")
AI_MODEL = os.environ.get("AI_MODEL", "claude-sonnet-4-6")

READINESS_BANDS = [(80, "READY"), (60, "ALMOST_READY"), (40, "DEVELOPING"), (0, "NOT_READY")]


def readiness_from_score(score: int) -> str:
    for threshold, label in READINESS_BANDS:
        if score >= threshold:
            return label
    return "NOT_READY"


def compute_gaps(target_role: str, skill_levels: Dict[str, float]) -> dict:
    requirements = ROLE_REQUIREMENTS.get(target_role) or next(iter(ROLE_REQUIREMENTS.values()))
    gaps: List[dict] = []
    for skill, required in requirements.items():
        current = round(float(skill_levels.get(skill, 0)), 2)
        gaps.append(
            {
                "skill": skill,
                "current": current,
                "required": required,
                "gap": round(max(0.0, required - current), 2),
            }
        )
    gaps.sort(key=lambda g: g["gap"], reverse=True)
    total_required = sum(g["required"] for g in gaps) or 1
    matched = sum(min(g["current"], g["required"]) for g in gaps)
    skill_match = matched / total_required
    strengths = [g["skill"] for g in gaps if g["gap"] <= 0.5][:5]
    return {"gaps": gaps, "skill_match": round(skill_match, 4), "strengths": strengths}


def profile_completeness(profile: dict) -> float:
    checks = [
        bool(profile.get("roll_number")),
        bool(profile.get("degree")),
        bool(profile.get("graduation_year")),
        profile.get("cgpa") is not None,
        bool(profile.get("target_role")),
        bool(profile.get("headline")),
        len(profile.get("skills") or []) >= 3,
        (profile.get("projects_count") or 0) > 0,
    ]
    return sum(1 for c in checks if c) / len(checks)


def compute_overall(skill_match: float, profile: dict, attempts_count: int) -> int:
    resume_score = 1.0 if profile.get("resume_file_id") else 0.0
    cgpa = profile.get("cgpa")
    cgpa_score = min(max((float(cgpa) - 5) / 5, 0), 1) if cgpa else 0.0
    experience = min((profile.get("projects_count") or 0) * 0.15 + (profile.get("internships_count") or 0) * 0.25, 1.0)
    coverage = min(attempts_count / 2, 1.0)
    score = (
        skill_match * 55
        + profile_completeness(profile) * 12
        + resume_score * 10
        + cgpa_score * 8
        + experience * 8
        + coverage * 7
    )
    return int(round(min(max(score, 0), 100)))


def fallback_narrative(target_role: str, gaps: List[dict], score: int) -> dict:
    weak = [g for g in gaps if g["gap"] > 0][:4]
    recommendations = [
        f"Close the {g['skill']} gap ({g['current']}/{g['required']}) with 2 weeks of focused practice and one project artefact."
        for g in weak
    ] or [f"Maintain momentum with mock interviews for {target_role} and one portfolio project."]
    summary = (
        f"Readiness score {score}/100 for {target_role}. "
        + (f"Highest-impact gaps: {', '.join(g['skill'] for g in weak)}." if weak else "All core requirements are met.")
    )
    return {"summary": summary, "recommendations": recommendations[:5], "provider": "deterministic"}


def _extract_json(text: str) -> Optional[dict]:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


async def ai_narrative(target_role: str, gaps: List[dict], score: int, profile: dict) -> dict:
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        return fallback_narrative(target_role, gaps, score)
    try:
        from emergentintegrations.llm.chat import LlmChat, StreamDone, TextDelta, UserMessage

        chat = LlmChat(
            api_key=api_key,
            session_id=f"skillgap-{profile.get('user_id', 'anon')}",
            system_message=(
                "You are a placement readiness analyst. Respond with STRICT JSON only, shape: "
                '{"summary": string (max 45 words), "recommendations": [3-5 concise actionable strings]}. '
                "Never invent numeric scores; use the numbers given."
            ),
        ).with_model(AI_PROVIDER, AI_MODEL)

        payload = {
            "target_role": target_role,
            "readiness_score": score,
            "skill_gaps": gaps,
            "cgpa": profile.get("cgpa"),
            "projects": profile.get("projects_count"),
            "internships": profile.get("internships_count"),
            "declared_skills": profile.get("skills"),
        }
        buffer = ""
        async for event in chat.stream_message(UserMessage(text=json.dumps(payload))):
            if isinstance(event, TextDelta):
                buffer += event.content
            elif isinstance(event, StreamDone):
                break
        parsed = _extract_json(buffer)
        if not parsed:
            return fallback_narrative(target_role, gaps, score)
        summary = parsed.get("summary")
        recs = parsed.get("recommendations")
        if not isinstance(summary, str) or not isinstance(recs, list) or not recs:
            return fallback_narrative(target_role, gaps, score)
        recs = [str(r).strip() for r in recs if str(r).strip()][:5]
        if not recs:
            return fallback_narrative(target_role, gaps, score)
        return {"summary": summary.strip()[:400], "recommendations": recs, "provider": f"{AI_PROVIDER}/{AI_MODEL}"}
    except Exception as exc:  # provider outage must never block readiness scoring
        logger.warning("AI narrative failed, using deterministic fallback: %s", exc)
        return fallback_narrative(target_role, gaps, score)
