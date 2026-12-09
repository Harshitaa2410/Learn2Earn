"""Gamification service: XP, levels, unlockable badges, daily goals, streaks, and 12-week heatmap."""

from datetime import date, datetime, timedelta, timezone
from typing import Dict, List

from app.models import ActivityLog, AttemptAnswer, Badge, QuizAttempt, UserBadge, db

LEVEL_LADDER = [
    (1, 0, "Data Novice"),
    (2, 150, "Query Apprentice"),
    (3, 350, "Data Explorer"),
    (4, 650, "Model Builder"),
    (5, 1050, "Analytics Strategist"),
    (6, 1600, "AI Career Ready"),
]


def get_level_info(xp: int) -> dict:
    """Compute current level, title, and progress toward next level."""
    xp = max(0, int(xp or 0))
    current = LEVEL_LADDER[0]
    next_tier = None

    for idx, tier in enumerate(LEVEL_LADDER):
        if xp >= tier[1]:
            current = tier
            next_tier = LEVEL_LADDER[idx + 1] if idx + 1 < len(LEVEL_LADDER) else None

    lvl, floor_xp, title = current
    if next_tier:
        span = max(1, next_tier[1] - floor_xp)
        progress_pct = min(100, int(round(((xp - floor_xp) / span) * 100)))
        xp_to_next = max(0, next_tier[1] - xp)
        next_xp = next_tier[1]
    else:
        progress_pct = 100
        xp_to_next = 0
        next_xp = floor_xp

    return {
        "level": lvl,
        "title": title,
        "label": f"Level {lvl} - {title}",
        "xp": xp,
        "floor_xp": floor_xp,
        "next_xp": next_xp,
        "xp_to_next": xp_to_next,
        "progress_pct": progress_pct,
    }


def get_streak_days(user_id: int) -> int:
    """Compute consecutive active study days ending today or yesterday."""
    logs = ActivityLog.query.filter_by(user_id=user_id).all()
    if logs:
        dates = sorted({log.activity_date for log in logs}, reverse=True)
    else:
        attempts = QuizAttempt.query.filter_by(user_id=user_id).all()
        dates = sorted({a.created_at.date() for a in attempts}, reverse=True)

    if not dates:
        return 0

    today = datetime.now(timezone.utc).date()
    if dates[0] < today - timedelta(days=1):
        return 0

    date_set = set(dates)
    cursor = dates[0]
    streak = 0
    while cursor in date_set:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def get_daily_goal_status(user) -> dict:
    """Return today's quiz count vs daily goal target."""
    today = datetime.now(timezone.utc).date()
    today_logs = ActivityLog.query.filter_by(user_id=user.id, activity_date=today).all()
    completed = sum(log.quizzes_completed for log in today_logs)
    target = max(1, int(user.daily_goal_target or 1))
    percent = min(100, int(round((completed / target) * 100)))
    return {
        "completed": completed,
        "target": target,
        "percent": percent,
        "achieved": completed >= target,
    }


def get_heatmap_data(user_id: int, weeks: int = 12) -> List[List[dict]]:
    """Build a 12-week (Sunday-Saturday columns) GitHub-style study activity matrix."""
    today = datetime.now(timezone.utc).date()
    total_days = weeks * 7
    start_date = today - timedelta(days=total_days - 1)
    # Align start_date to Monday so columns look tidy
    start_date -= timedelta(days=start_date.weekday())

    logs = ActivityLog.query.filter(
        ActivityLog.user_id == user_id,
        ActivityLog.activity_date >= start_date,
    ).all()

    by_date: Dict[date, dict] = {}
    for log in logs:
        entry = by_date.setdefault(log.activity_date, {"quizzes": 0, "xp": 0})
        entry["quizzes"] += log.quizzes_completed
        entry["xp"] += log.xp_earned

    columns: List[List[dict]] = []
    cursor = start_date
    while cursor <= today:
        week_col: List[dict] = []
        for _ in range(7):
            info = by_date.get(cursor, {"quizzes": 0, "xp": 0})
            q_cnt = info["quizzes"]
            if cursor > today:
                level = -1
            elif q_cnt == 0:
                level = 0
            elif q_cnt == 1:
                level = 1
            elif q_cnt == 2:
                level = 2
            elif q_cnt == 3:
                level = 3
            else:
                level = 4

            week_col.append(
                {
                    "date": cursor.isoformat(),
                    "label": cursor.strftime("%b %d, %Y"),
                    "quizzes": q_cnt,
                    "xp": info["xp"],
                    "level": level,
                }
            )
            cursor += timedelta(days=1)
        columns.append(week_col)

    return columns[-weeks:]


def get_badge_shelf(user_id: int) -> List[dict]:
    """Return all achievement badges with unlocked status for a user."""
    all_badges = Badge.query.order_by(Badge.xp_reward.asc(), Badge.id.asc()).all()
    unlocked_map = {
        ub.badge_id: ub.unlocked_at
        for ub in UserBadge.query.filter_by(user_id=user_id).all()
    }
    shelf = []
    for b in all_badges:
        unlocked_at = unlocked_map.get(b.id)
        shelf.append(
            {
                "id": b.id,
                "slug": b.slug,
                "name": b.name,
                "description": b.description,
                "icon": b.icon,
                "xp_reward": b.xp_reward,
                "unlocked": unlocked_at is not None,
                "unlocked_at": unlocked_at.strftime("%b %d") if unlocked_at else None,
            }
        )
    return shelf


def _topic_correct_counts(user_id: int) -> Dict[str, int]:
    rows = (
        AttemptAnswer.query.join(QuizAttempt, AttemptAnswer.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == user_id, AttemptAnswer.is_correct.is_(True))
        .all()
    )
    counts: Dict[str, int] = {}
    for r in rows:
        key = (r.topic_tag or "").strip().lower()
        counts[key] = counts.get(key, 0) + 1
    return counts


def evaluate_and_unlock_badges(user) -> List[dict]:
    """Check badge criteria for user and unlock any newly qualified badges."""
    already_unlocked = {ub.badge_id for ub in UserBadge.query.filter_by(user_id=user.id).all()}
    attempts = QuizAttempt.query.filter_by(user_id=user.id).all()
    total_quizzes = len(attempts)
    max_score = max((float(a.score_percent) for a in attempts), default=0.0)
    streak = get_streak_days(user.id)
    skill_count = len(user.user_skills)
    topic_correct = _topic_correct_counts(user.id)

    newly_unlocked = []
    for badge in Badge.query.all():
        if badge.id in already_unlocked:
            continue

        earned = False
        ctype = badge.criteria_type
        cval = badge.criteria_value

        if ctype == "total_quizzes" and total_quizzes >= cval:
            earned = True
        elif ctype == "streak_days" and streak >= cval:
            earned = True
        elif ctype == "perfect_score" and max_score >= cval:
            earned = True
        elif ctype == "python_correct" and topic_correct.get("python", 0) >= cval:
            earned = True
        elif ctype == "sql_correct" and topic_correct.get("sql", 0) >= cval:
            earned = True
        elif ctype == "skill_count" and skill_count >= cval:
            earned = True
        elif ctype == "xp_total" and (user.xp or 0) >= cval:
            earned = True

        if earned:
            db.session.add(UserBadge(user_id=user.id, badge_id=badge.id))
            user.xp = (user.xp or 0) + badge.xp_reward
            newly_unlocked.append(
                {
                    "name": badge.name,
                    "description": badge.description,
                    "icon": badge.icon,
                    "xp_reward": badge.xp_reward,
                }
            )

    user.level = get_level_info(user.xp or 0)["level"]
    return newly_unlocked


def record_quiz_gamification(user, attempt: QuizAttempt) -> dict:
    """Award XP, update today's activity log, and unlock badges after quiz submission."""
    score = float(attempt.score_percent or 0)
    xp_gained = 35 + int(attempt.correct_count or 0) * 10
    if score >= 80:
        xp_gained += 25
    if score >= 100:
        xp_gained += 40

    today = datetime.now(timezone.utc).date()
    log = ActivityLog.query.filter_by(user_id=user.id, activity_date=today, activity_type="quiz").first()
    if log:
        log.quizzes_completed += 1
        log.xp_earned += xp_gained
    else:
        db.session.add(
            ActivityLog(
                user_id=user.id,
                activity_date=today,
                activity_type="quiz",
                xp_earned=xp_gained,
                quizzes_completed=1,
            )
        )

    user.xp = (user.xp or 0) + xp_gained
    db.session.flush()

    new_badges = evaluate_and_unlock_badges(user)
    user.level = get_level_info(user.xp or 0)["level"]
    db.session.commit()

    return {
        "xp_gained": xp_gained,
        "new_xp": user.xp,
        "level_info": get_level_info(user.xp),
        "new_badges": new_badges,
    }
