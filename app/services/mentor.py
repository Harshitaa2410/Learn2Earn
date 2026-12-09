"""AI Career & Study Mentor service using Google Gemini with smart contextual fallback."""

from collections import defaultdict
from typing import Dict

import requests

from app.models import AttemptAnswer, QuizAttempt
from app.services.recommender import recommend_internships
from app.services.skill_gap import analyze_skill_gaps


def _build_student_context(user) -> Dict[str, object]:
    """Gather student profile, skills, weak quiz topics, and top missing internship skills."""
    profile = user.profile
    skills = [us.skill.name for us in user.user_skills if us.skill]

    rows = (
        AttemptAnswer.query.join(QuizAttempt, AttemptAnswer.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == user.id)
        .all()
    )
    stats = defaultdict(lambda: {"correct": 0, "total": 0})
    for ans in rows:
        t = ans.topic_tag or "Data Science"
        stats[t]["total"] += 1
        if ans.is_correct:
            stats[t]["correct"] += 1

    topic_acc = {
        t: round((v["correct"] / v["total"]) * 100.0, 1) for t, v in stats.items() if v["total"] > 0
    }
    weak_topics = sorted(topic_acc.items(), key=lambda x: x[1])[:3]
    strong_topics = sorted(topic_acc.items(), key=lambda x: x[1], reverse=True)[:3]

    recs = recommend_internships(user)
    gaps = analyze_skill_gaps(recs, top_n=5)
    top_gap_names = [g["skill_name"] for g in gaps[:4]]
    top_role = f"{recs[0]['title']} at {recs[0]['company']} ({recs[0]['match_percent']}%)" if recs else "Data Science Intern"

    return {
        "name": user.display_name,
        "domain": profile.preferred_domain if profile else "Data Science",
        "career_goal": profile.career_goal if profile and profile.career_goal else "Data Science / Analytics Intern",
        "skills": skills,
        "weak_topics": weak_topics,
        "strong_topics": strong_topics,
        "top_gaps": top_gap_names,
        "top_role": top_role,
        "xp": user.xp or 0,
        "level": user.level or 1,
    }


def _canned_contextual_reply(question: str, ctx: Dict[str, object]) -> str:
    """Generate an intelligent, personalized reply without an external API key."""
    q_low = question.lower()
    name = ctx["name"]
    weak_list = ctx["weak_topics"]
    weak_str = ", ".join(f"{t} ({acc}%)" for t, acc in weak_list) if weak_list else "none recorded yet"
    strong_str = ", ".join(f"{t} ({acc}%)" for t, acc in ctx["strong_topics"]) if ctx["strong_topics"] else "Python & SQL"
    gaps_str = ", ".join(ctx["top_gaps"]) if ctx["top_gaps"] else "Power BI & Feature Engineering"
    primary_gap = ctx["top_gaps"][0] if ctx["top_gaps"] else (weak_list[0][0] if weak_list else "SQL")

    if any(w in q_low for w in ["next", "learn", "focus", "gap", "roadmap", "skill"]):
        return (
            f"Hi {name}! Based on your target ({ctx['career_goal']}) and top match ({ctx['top_role']}), "
            f"your highest-leverage next skills are **{gaps_str}**. "
            f"Your quiz history shows strong momentum in {strong_str}, while **{weak_str}** could use a quick boost. "
            f"Try clicking **Generate practice quiz** for **{primary_gap}** on the Recommendations page to raise both your readiness score and XP!"
        )

    if any(w in q_low for w in ["weak", "improve", "score", "quiz", "mistake"]):
        return (
            f"Your weakest quiz topics right now are **{weak_str}**. "
            f"A great strategy: open **Upload & Quiz**, review the questions in **Flashcard Mode** first, "
            f"then retake a timed quiz using the **50/50** and **Hint** lifelines only when stuck. "
            f"Scoring 80%+ earns bonus XP and moves you closer to your next level!"
        )

    if any(w in q_low for w in ["interview", "intern", "resume", "apply", "job", "match"]):
        domain_lower = str(ctx["domain"]).lower()
        if any(k in domain_lower for k in ["frontend", "backend", "full stack", "web", "mobile", "ui/ux"]):
            pillars = "(1) core JavaScript/TypeScript & DOM/state patterns, (2) REST API design & database schema modeling, and (3) responsive UI + deployment"
        elif any(k in domain_lower for k in ["cloud", "devops", "security", "sre", "reliability", "database"]):
            pillars = "(1) containerization with Docker/Kubernetes & CI/CD pipelines, (2) Linux networking, monitoring & DB indexing, and (3) security & fault tolerance"
        elif any(k in domain_lower for k in ["generative ai", "llm", "vision", "ar/vr"]):
            pillars = "(1) prompt engineering, RAG & vector search, (2) PyTorch/OpenCV model evaluation, and (3) latency, grounding & guardrails"
        elif any(k in domain_lower for k in ["software", "qa", "test", "game", "blockchain", "embedded", "product"]):
            pillars = "(1) clean data structures & modular architecture, (2) automated testing/debugging workflows, and (3) shipping end-to-end user-focused features"
        else:
            pillars = "(1) SQL joins & window functions, (2) Pandas data cleaning & EDA, and (3) explaining a project metric clearly"
        return (
            f"Right now your strongest internship fit is **{ctx['top_role']}**. "
            f"For {ctx['domain']} interviews, expect 3 pillars: {pillars}. "
            f"Use the **What-If Simulator** on the Recommendations page to see how adding **{primary_gap}** boosts your match % across all roles!"
        )

    return (
        f"Hey {name} (Level {ctx['level']} &bull; {ctx['xp']} XP)! "
        f"You already have solid strengths in **{strong_str}**. "
        f"To unlock more {ctx['domain']} internships like **{ctx['top_role']}**, focus next on **{gaps_str}** and review **{weak_str}**. "
        f"Ask me about what to learn next, interview prep, or improving your weakest topic!"
    )


def get_mentor_reply(user, user_message: str, api_key: str = "", model: str = "gemini-2.5-flash") -> dict:
    """Return AI Mentor response using Gemini API when available, else contextual fallback."""
    ctx = _build_student_context(user)
    clean_q = (user_message or "").strip()[:600]
    if not clean_q:
        clean_q = "What should I learn next?"

    if api_key:
        try:
            prompt = (
                "You are Learn2Earn's encouraging AI Career & Data Science Mentor (SDG 4 Quality Education).\n"
                f"Student context:\n"
                f"- Name: {ctx['name']} (Level {ctx['level']}, {ctx['xp']} XP)\n"
                f"- Career Goal: {ctx['career_goal']} | Domain: {ctx['domain']}\n"
                f"- Current Skills: {', '.join(ctx['skills']) or 'None yet'}\n"
                f"- Strong Quiz Topics: {ctx['strong_topics']}\n"
                f"- Weak Quiz Topics: {ctx['weak_topics']}\n"
                f"- Top Internship Match: {ctx['top_role']}\n"
                f"- Top Missing Skills: {', '.join(ctx['top_gaps'])}\n\n"
                f"Student question: {clean_q}\n\n"
                "Respond concisely in 3-4 actionable sentences referencing their actual weak topics or missing skills."
            )
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            resp = requests.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.6}},
                timeout=20,
            )
            resp.raise_for_status()
            reply_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            if reply_text:
                return {"reply": reply_text, "mode": "gemini"}
        except Exception:
            pass

    return {"reply": _canned_contextual_reply(clean_q, ctx), "mode": "smart_mentor"}
