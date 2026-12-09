"""Main landing page and gamified progress tracking dashboard blueprint."""

from collections import defaultdict

from flask import Blueprint, render_template
from flask_login import current_user, login_required

from app.models import AttemptAnswer, Internship, QuizAttempt, Resource
from app.services.gamification import (
    get_badge_shelf,
    get_daily_goal_status,
    get_heatmap_data,
    get_level_info,
    get_streak_days,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def landing():
    """Render SDG 4 Quality Education home & landing page."""
    internship_count = Internship.query.count()
    resource_count = Resource.query.count()
    return render_template(
        "landing.html",
        internship_count=internship_count,
        resource_count=resource_count,
    )


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    """Render student progress analytics dashboard with XP, heatmap, badges, and charts."""
    attempts = (
        QuizAttempt.query.filter_by(user_id=current_user.id)
        .order_by(QuizAttempt.created_at.asc())
        .all()
    )

    total_quizzes = len(attempts)
    avg_score = round(sum(float(a.score_percent) for a in attempts) / total_quizzes, 1) if total_quizzes else 0.0
    streak_days = get_streak_days(current_user.id)
    level_info = get_level_info(current_user.xp or 0)
    daily_goal = get_daily_goal_status(current_user)
    heatmap_weeks = get_heatmap_data(current_user.id, weeks=12)
    badge_shelf = get_badge_shelf(current_user.id)

    topic_stats = defaultdict(lambda: {"correct": 0, "total": 0})
    answers = (
        AttemptAnswer.query.join(QuizAttempt, AttemptAnswer.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == current_user.id)
        .all()
    )
    for ans in answers:
        t = ans.topic_tag or "Data Science"
        topic_stats[t]["total"] += 1
        if ans.is_correct:
            topic_stats[t]["correct"] += 1

    topic_accuracy = {
        t: round((v["correct"] / v["total"]) * 100.0, 1)
        for t, v in topic_stats.items()
        if v["total"] > 0
    }

    best_topic = max(topic_accuracy, key=topic_accuracy.get) if topic_accuracy else "—"
    weakest_topic = min(topic_accuracy, key=topic_accuracy.get) if topic_accuracy else "—"

    trend_labels = [a.created_at.strftime("%b %d") for a in attempts[-12:]]
    trend_scores = [round(float(a.score_percent), 1) for a in attempts[-12:]]

    sorted_topics = sorted(topic_accuracy.items(), key=lambda x: x[1], reverse=True)
    topic_labels = [t[0] for t in sorted_topics]
    topic_values = [t[1] for t in sorted_topics]

    user_skills = sorted(
        [(us.skill.name, us.proficiency_level) for us in current_user.user_skills if us.skill],
        key=lambda x: x[1],
        reverse=True,
    )[:8]
    skill_labels = [s[0] for s in user_skills]
    skill_values = [s[1] for s in user_skills]

    profile_completeness = (
        current_user.profile.compute_completeness(len(current_user.user_skills))
        if current_user.profile
        else {"percent": 0, "missing": ["Complete profile"]}
    )

    chart_payload = {
        "trend": {"labels": trend_labels, "scores": trend_scores},
        "topics": {"labels": topic_labels, "values": topic_values},
        "skills": {"labels": skill_labels, "values": skill_values},
    }

    recent_attempts = list(reversed(attempts[-8:]))

    return render_template(
        "dashboard/index.html",
        total_quizzes=total_quizzes,
        avg_score=avg_score,
        best_topic=best_topic,
        best_topic_score=topic_accuracy.get(best_topic, 0),
        weakest_topic=weakest_topic,
        weakest_topic_score=topic_accuracy.get(weakest_topic, 0),
        streak_days=streak_days,
        level_info=level_info,
        daily_goal=daily_goal,
        heatmap_weeks=heatmap_weeks,
        badge_shelf=badge_shelf,
        recent_attempts=recent_attempts,
        chart_payload=chart_payload,
        profile_completeness=profile_completeness,
    )
