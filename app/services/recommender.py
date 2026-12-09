"""TF-IDF + Cosine Similarity Internship Recommendation Engine with What-If Simulator."""

from collections import defaultdict
from typing import Dict, List, Optional

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models import AttemptAnswer, Internship, QuizAttempt, SavedInternship


def _user_topic_accuracy(user_id: int) -> Dict[str, float]:
    """Return average quiz accuracy (0-100) per topic_tag for a student."""
    rows = (
        AttemptAnswer.query.join(QuizAttempt, AttemptAnswer.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == user_id)
        .all()
    )
    stats = defaultdict(lambda: {"correct": 0, "total": 0})
    for ans in rows:
        key = (ans.topic_tag or "Data Science").strip().lower()
        stats[key]["total"] += 1
        if ans.is_correct:
            stats[key]["correct"] += 1

    return {k: (v["correct"] / v["total"]) * 100.0 for k, v in stats.items() if v["total"] > 0}


def recommend_internships(
    user,
    domain_filter: str = "",
    location_filter: str = "",
    stipend_min: int = 0,
    duration_filter: str = "",
    sort_by: str = "match",
    saved_only: bool = False,
    min_match: int = 0,
    extra_skills: Optional[List[str]] = None,
) -> List[dict]:
    """Rank internships using TF-IDF cosine similarity + quiz mastery + optional What-If extra skills."""
    internships = Internship.query.all()
    if not internships:
        return []

    profile = user.profile
    base_skills_map = {us.skill.name: us.proficiency_level for us in user.user_skills if us.skill}
    sim_skills_map = dict(base_skills_map)

    extra_list = [s.strip() for s in (extra_skills or []) if s and s.strip()]
    for es in extra_list:
        if es.lower() not in {k.lower() for k in sim_skills_map}:
            sim_skills_map[es] = 75

    base_skills_lower = {name.lower(): name for name in base_skills_map}
    sim_skills_lower = {name.lower(): name for name in sim_skills_map}
    topic_accuracy = _user_topic_accuracy(user.id)
    saved_ids = {s.internship_id for s in SavedInternship.query.filter_by(user_id=user.id).all()}

    def _build_student_doc(skills_dict: Dict[str, int]) -> str:
        weighted = []
        for sname, prof in skills_dict.items():
            weighted.extend([sname] * (3 if prof >= 75 else 2))
        strong_topics = [t for t, acc in topic_accuracy.items() if acc >= 70.0]
        doc = " ".join(
            [
                " ".join(weighted),
                profile.interests if profile and profile.interests else "",
                profile.career_goal if profile and profile.career_goal else "",
                profile.preferred_domain if profile and profile.preferred_domain else "",
                profile.preferred_location if profile and profile.preferred_location else "",
                " ".join(strong_topics),
            ]
        ).strip()
        return doc or "Data Science Python SQL Analytics"

    base_student_doc = _build_student_doc(base_skills_map)
    sim_student_doc = _build_student_doc(sim_skills_map)

    records = []
    internship_docs = []
    for intern in internships:
        req_skills = [isk.skill.name for isk in intern.internship_skills if isk.skill and isk.importance == "required"]
        pref_skills = [isk.skill.name for isk in intern.internship_skills if isk.skill and isk.importance != "required"]
        all_skills = req_skills + pref_skills
        doc_text = " ".join(
            [
                intern.title,
                intern.title,
                intern.domain,
                intern.location,
                intern.work_mode,
                intern.description,
                " ".join(all_skills * 2),
            ]
        )
        internship_docs.append(doc_text)
        records.append(
            {
                "internship": intern,
                "req_skills": req_skills,
                "pref_skills": pref_skills,
                "all_skills": all_skills,
            }
        )

    df = pd.DataFrame(records)
    corpus = [base_student_doc, sim_student_doc] + internship_docs
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf_matrix = vectorizer.fit_transform(corpus)
    base_sims = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[2:]).flatten()
    sim_sims = cosine_similarity(tfidf_matrix[1:2], tfidf_matrix[2:]).flatten()
    df["base_tfidf"] = base_sims
    df["sim_tfidf"] = sim_sims

    pref_domain = (profile.preferred_domain or "").strip().lower() if profile else ""
    pref_location = (profile.preferred_location or "").strip().lower() if profile else ""

    def _compute_score(all_skills: List[str], skills_lower_set: dict, tfidf_raw: float, intern: Internship) -> dict:
        matched = [s for s in all_skills if s.lower() in skills_lower_set]
        missing = [s for s in all_skills if s.lower() not in skills_lower_set]
        overlap_pct = (len(matched) / len(all_skills) * 100.0) if all_skills else 50.0
        tfidf_pct = min(100.0, float(tfidf_raw) * 220.0)

        related_scores = [topic_accuracy[s.lower()] for s in all_skills + [intern.domain] if s.lower() in topic_accuracy]
        quiz_pct = sum(related_scores) / len(related_scores) if related_scores else 55.0

        pref_bonus = 0.0
        if pref_domain and pref_domain in intern.domain.lower():
            pref_bonus += 4.0
        if pref_location and (
            pref_location in intern.location.lower()
            or intern.location.lower() == "pan india"
            or intern.work_mode.lower() == "remote"
            or pref_location == "pan india"
        ):
            pref_bonus += 3.0

        score = round(min(99.0, max(8.0, 0.35 * tfidf_pct + 0.45 * overlap_pct + 0.20 * quiz_pct + pref_bonus)), 1)
        return {
            "score": score,
            "matched": matched,
            "missing": missing,
            "overlap_pct": round(overlap_pct, 1),
            "tfidf_pct": round(tfidf_pct, 1),
            "quiz_pct": round(quiz_pct, 1),
        }

    results: List[dict] = []
    for _, row in df.iterrows():
        intern: Internship = row["internship"]
        if domain_filter and intern.domain.lower() != domain_filter.lower():
            continue
        if location_filter and location_filter.lower() != "pan india":
            if (
                location_filter.lower() not in intern.location.lower()
                and intern.location.lower() != "pan india"
            ):
                continue
        if stipend_min and (intern.stipend_amount or 0) < stipend_min:
            continue
        if duration_filter:
            if duration_filter == "short" and (intern.duration_months or 3) > 4:
                continue
            elif duration_filter == "long" and (intern.duration_months or 3) < 5:
                continue
        if saved_only and intern.id not in saved_ids:
            continue

        base_calc = _compute_score(row["all_skills"], base_skills_lower, row["base_tfidf"], intern)
        sim_calc = _compute_score(row["all_skills"], sim_skills_lower, row["sim_tfidf"], intern)

        final_match = sim_calc["score"] if extra_list else base_calc["score"]
        delta = round(sim_calc["score"] - base_calc["score"], 1) if extra_list else 0.0

        if final_match < min_match:
            continue

        results.append(
            {
                "id": intern.id,
                "title": intern.title,
                "company": intern.company,
                "domain": intern.domain,
                "location": intern.location,
                "work_mode": intern.work_mode,
                "stipend": intern.stipend,
                "stipend_amount": intern.stipend_amount or 0,
                "duration": intern.duration,
                "duration_months": intern.duration_months or 3,
                "description": intern.description,
                "apply_url": intern.apply_url,
                "is_saved": intern.id in saved_ids,
                "match_percent": final_match,
                "base_match_percent": base_calc["score"],
                "delta": delta,
                "tfidf_score": sim_calc["tfidf_pct"] if extra_list else base_calc["tfidf_pct"],
                "skill_overlap_score": sim_calc["overlap_pct"] if extra_list else base_calc["overlap_pct"],
                "quiz_readiness": base_calc["quiz_pct"],
                "matched_skills": sim_calc["matched"] if extra_list else base_calc["matched"],
                "missing_skills": sim_calc["missing"] if extra_list else base_calc["missing"],
                "simulated_unlocked_skills": [
                    s for s in sim_calc["matched"] if s.lower() not in base_skills_lower
                ] if extra_list else [],
                "required_skills": row["req_skills"],
                "preferred_skills": row["pref_skills"],
            }
        )

    if sort_by == "stipend":
        results.sort(key=lambda item: (item["stipend_amount"], item["match_percent"]), reverse=True)
    elif sort_by == "duration":
        results.sort(key=lambda item: (item["duration_months"], -item["match_percent"]))
    else:
        results.sort(key=lambda item: (item["match_percent"], len(item["matched_skills"])), reverse=True)

    return results
