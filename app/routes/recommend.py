"""Internship recommendation, What-If Simulator, Skill Gap & Roadmap blueprint."""

from flask import Blueprint, render_template, request
from flask_login import current_user, login_required

from app.models import Internship, Skill
from app.services.recommender import recommend_internships
from app.services.skill_gap import analyze_skill_gaps, build_learning_roadmap

recommend_bp = Blueprint("recommend", __name__, url_prefix="/recommendations")


@recommend_bp.route("/", methods=["GET"])
@login_required
def list_recommendations():
    """Display ranked internships, What-If Simulator, ranked skill gaps, and visual roadmap."""
    domain_filter = request.args.get("domain", "").strip()
    location_filter = request.args.get("location", "").strip()
    try:
        min_match = max(0, min(95, int(request.args.get("min_match", 0) or 0)))
    except ValueError:
        min_match = 0

    all_recs = recommend_internships(current_user)
    filtered_recs = recommend_internships(
        current_user,
        domain_filter=domain_filter,
        location_filter=location_filter,
        min_match=min_match,
    )

    skill_gaps = analyze_skill_gaps(all_recs, top_n=12)
    roadmap = build_learning_roadmap(current_user, all_recs, skill_gaps)

    owned_lower = {us.skill.name.lower() for us in current_user.user_skills if us.skill}
    all_skill_names = [s.name for s in Skill.query.order_by(Skill.name.asc()).all()]
    # Prioritize high-demand missing skills plus popular web/cloud/data skills in What-If Simulator chips
    gap_names = [g["skill_name"] for g in skill_gaps]
    other_missing = [s for s in all_skill_names if s.lower() not in owned_lower and s not in gap_names]
    simulator_skills = (gap_names + other_missing)[:18]

    from app.routes.profile import LOCATION_CHOICES

    domains = sorted({r[0] for r in Internship.query.with_entities(Internship.domain).distinct().all()})
    db_locs = {r[0] for r in Internship.query.with_entities(Internship.location).distinct().all()}
    choice_locs = {c[0] for c in LOCATION_CHOICES}
    merged_locs = db_locs | choice_locs
    pinned = [loc for loc in ("Remote", "Pan India") if loc in merged_locs]
    locations = pinned + sorted(loc for loc in merged_locs if loc not in {"Remote", "Pan India"})

    return render_template(
        "recommend/index.html",
        recommendations=filtered_recs,
        skill_gaps=skill_gaps[:6],
        roadmap=roadmap,
        simulator_skills=simulator_skills,
        domains=domains,
        locations=locations,
        selected_domain=domain_filter,
        selected_location=location_filter,
        selected_min_match=min_match,
    )
