"""JSON/AJAX API blueprint for live filtering, What-If Simulator, bookmarks, and roadmap."""

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from app.models import Internship, RoadmapProgress, SavedInternship, db
from app.services.gamification import get_daily_goal_status
from app.services.recommender import recommend_internships

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/internships/<int:internship_id>/save", methods=["POST"])
@login_required
def toggle_save_internship(internship_id: int):
    """Bookmark or unbookmark an internship without page reload."""
    internship = db.session.get(Internship, internship_id)
    if not internship:
        return jsonify({"error": "Internship not found"}), 404

    existing = SavedInternship.query.filter_by(
        user_id=current_user.id, internship_id=internship_id
    ).first()

    if existing:
        db.session.delete(existing)
        saved = False
    else:
        db.session.add(SavedInternship(user_id=current_user.id, internship_id=internship_id))
        saved = True

    db.session.commit()
    return jsonify({"saved": saved, "internship_id": internship_id}), 200


@api_bp.route("/recommendations/simulate", methods=["POST"])
@login_required
def simulate_recommendations():
    """Live filter/sort + What-If Skill Simulator endpoint."""
    payload = request.get_json(silent=True) or {}
    domain = str(payload.get("domain", "") or "").strip()
    location = str(payload.get("location", "") or "").strip()
    duration = str(payload.get("duration", "") or "").strip()
    sort_by = str(payload.get("sort_by", "match") or "match").strip()
    saved_only = bool(payload.get("saved_only", False))

    try:
        stipend_min = max(0, int(payload.get("stipend_min", 0) or 0))
    except (TypeError, ValueError):
        stipend_min = 0

    try:
        min_match = max(0, min(95, int(payload.get("min_match", 0) or 0)))
    except (TypeError, ValueError):
        min_match = 0

    extra_skills = payload.get("extra_skills", [])
    if not isinstance(extra_skills, list):
        extra_skills = []
    extra_skills = [str(s).strip()[:80] for s in extra_skills if str(s).strip()]

    recs = recommend_internships(
        user=current_user,
        domain_filter=domain,
        location_filter=location,
        stipend_min=stipend_min,
        duration_filter=duration,
        sort_by=sort_by,
        saved_only=saved_only,
        min_match=min_match,
        extra_skills=extra_skills,
    )

    strong_count = sum(1 for r in recs if r["match_percent"] >= 75.0)
    avg_match = round(sum(r["match_percent"] for r in recs) / len(recs), 1) if recs else 0.0
    avg_delta = round(sum(r["delta"] for r in recs) / len(recs), 1) if recs and extra_skills else 0.0

    return jsonify(
        {
            "recommendations": recs,
            "summary": {
                "count": len(recs),
                "strong_matches": strong_count,
                "avg_match": avg_match,
                "avg_delta": avg_delta,
                "extra_skills": extra_skills,
            },
        }
    ), 200


@api_bp.route("/roadmap/toggle", methods=["POST"])
@login_required
def toggle_roadmap_step():
    """Persist checkable roadmap step state in MySQL."""
    payload = request.get_json(silent=True) or {}
    step_key = str(payload.get("step_key", "")).strip()[:120]
    step_label = str(payload.get("step_label", "")).strip()[:255]
    stage = str(payload.get("stage", "Beginner")).strip()[:40]
    internship_id = payload.get("internship_id")

    if not step_key:
        return jsonify({"error": "Missing step_key"}), 400

    step = RoadmapProgress.query.filter_by(user_id=current_user.id, step_key=step_key).first()
    if step:
        step.is_completed = not step.is_completed
    else:
        step = RoadmapProgress(
            user_id=current_user.id,
            internship_id=int(internship_id) if internship_id else None,
            stage=stage,
            step_key=step_key,
            step_label=step_label or step_key,
            is_completed=True,
        )
        db.session.add(step)

    db.session.commit()
    return jsonify({"step_key": step_key, "is_completed": step.is_completed}), 200


@api_bp.route("/daily-goal", methods=["POST"])
@login_required
def update_daily_goal():
    """Update the student's daily quiz target (1-5)."""
    payload = request.get_json(silent=True) or {}
    try:
        target = max(1, min(5, int(payload.get("target", 1))))
    except (TypeError, ValueError):
        target = 1
    current_user.daily_goal_target = target
    db.session.commit()
    return jsonify(get_daily_goal_status(current_user)), 200
