"""Skill gap analysis & 3-stage learning roadmap service."""

from collections import defaultdict
from typing import Dict, List

from app.models import Resource, RoadmapProgress, Skill


def analyze_skill_gaps(recommendations: List[dict], top_n: int = 10) -> List[dict]:
    """Identify missing skills ranked by how many internships they unlock across top matches."""
    pool = recommendations[:top_n] if top_n else recommendations
    if not pool:
        return []

    gap_counter = defaultdict(lambda: {"count": 0, "internships": [], "is_required": False})
    for intern in pool:
        req_set = set(intern.get("required_skills", []))
        for skill_name in intern.get("missing_skills", []):
            entry = gap_counter[skill_name]
            entry["count"] += 1
            entry["internships"].append(f"{intern['title']} @ {intern['company']}")
            if skill_name in req_set:
                entry["is_required"] = True

    if not gap_counter:
        return []

    skills_by_name = {s.name: s for s in Skill.query.filter(Skill.name.in_(list(gap_counter.keys()))).all()}
    gaps: List[dict] = []

    for skill_name, meta in gap_counter.items():
        skill_obj = skills_by_name.get(skill_name)
        resources = []
        if skill_obj:
            res_rows = Resource.query.filter_by(skill_id=skill_obj.id).all()
            resources = [
                {
                    "title": r.title,
                    "provider": r.provider,
                    "url": r.url,
                    "resource_type": r.resource_type,
                    "duration_hint": r.duration_hint,
                }
                for r in res_rows
            ]

        gaps.append(
            {
                "skill_name": skill_name,
                "category": skill_obj.category if skill_obj else "Data Science",
                "demand_count": meta["count"],
                "top_total": len(pool),
                "is_required": meta["is_required"],
                "needed_by": meta["internships"][:3],
                "resources": resources,
            }
        )

    gaps.sort(key=lambda g: (g["demand_count"], g["is_required"]), reverse=True)
    return gaps


def build_learning_roadmap(user, recommendations: List[dict], gaps: List[dict]) -> dict:
    """Build a Beginner -> Intermediate -> Job-ready visual roadmap synced with MySQL progress."""
    target_role = recommendations[0] if recommendations else None
    top_gap_1 = gaps[0]["skill_name"] if len(gaps) > 0 else "Feature Engineering"
    top_gap_2 = gaps[1]["skill_name"] if len(gaps) > 1 else "Power BI"

    default_steps = [
        ("Beginner", "foundation_profile", "Complete student profile & core Python/SQL skill tags"),
        ("Beginner", "foundation_quiz", "Score 70%+ on a foundational Data Science or SQL quiz"),
        ("Intermediate", f"gap_study_{top_gap_1.lower().replace(' ', '_')}", f"Study free resources & practice quiz for {top_gap_1}"),
        ("Intermediate", f"gap_study_{top_gap_2.lower().replace(' ', '_')}", f"Build hands-on proficiency in {top_gap_2}"),
        ("Job-ready", "simulator_target", "Use What-If Simulator to reach 85%+ match on top internship"),
        ("Job-ready", "apply_ready", f"Apply to target role: {target_role['title']} @ {target_role['company']}" if target_role else "Apply to top-matched Data Science internship"),
    ]

    saved_steps: Dict[str, RoadmapProgress] = {
        rp.step_key: rp for rp in RoadmapProgress.query.filter_by(user_id=user.id).all()
    }

    stages = {"Beginner": [], "Intermediate": [], "Job-ready": []}
    completed_count = 0

    for stage, key, label in default_steps:
        saved = saved_steps.get(key)
        # Auto-mark foundational profile if 85%+ complete and not explicitly overridden
        is_done = saved.is_completed if saved else False
        if is_done:
            completed_count += 1
        stages[stage].append(
            {
                "stage": stage,
                "step_key": key,
                "step_label": label,
                "is_completed": is_done,
                "internship_id": target_role["id"] if target_role else None,
            }
        )

    total = len(default_steps)
    percent = int(round((completed_count / total) * 100)) if total else 0
    return {
        "target_role": target_role,
        "stages": stages,
        "completed": completed_count,
        "total": total,
        "percent": percent,
    }
