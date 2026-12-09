"""Quiz blueprint: drag-drop upload, quiz generation, lifelines, flashcards, and evaluation."""

import json
import re
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from app.models import AttemptAnswer, Document, Question, QuizAttempt, db
from app.services.gamification import record_quiz_gamification
from app.services.pdf_parser import clean_extracted_text, extract_text_from_pdf, validate_pdf_upload
from app.services.quiz_generator import build_skill_practice_text, generate_quiz

quiz_bp = Blueprint("quiz", __name__, url_prefix="/quiz")


def _sanitize_title(raw: str, default: str = "Study Notes Quiz") -> str:
    cleaned = re.sub(r"<[^>]+>", "", (raw or "")).strip()
    return cleaned[:240] if cleaned else default


@quiz_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    """Upload a PDF or paste study notes to generate 5-15 MCQs."""
    prefill_topic = request.args.get("skill", "").strip()
    prefill_notes = build_skill_practice_text(prefill_topic) if prefill_topic else ""

    if request.method == "POST":
        title = _sanitize_title(request.form.get("title", ""), default="Data Science Study Quiz")
        notes_text = clean_extracted_text(request.form.get("notes_text", ""))
        pdf_file = request.files.get("pdf_file")
        focus_topic = _sanitize_title(request.form.get("focus_topic", ""), default="")

        try:
            num_questions = max(5, min(15, int(request.form.get("num_questions", 8))))
        except (TypeError, ValueError):
            num_questions = 8

        source_type = "text"
        original_filename = None

        if pdf_file and pdf_file.filename:
            is_valid, err_msg = validate_pdf_upload(pdf_file)
            if not is_valid:
                flash(err_msg, "danger")
                return redirect(url_for("quiz.upload"))
            try:
                extracted = extract_text_from_pdf(pdf_file)
            except ValueError as exc:
                flash(str(exc), "danger")
                return redirect(url_for("quiz.upload"))
            source_type = "pdf"
            original_filename = pdf_file.filename.strip()[:240]
            if title == "Data Science Study Quiz":
                title = original_filename.rsplit(".", 1)[0]
        elif len(notes_text) >= 50:
            extracted = notes_text
        else:
            flash("Please upload a valid PDF (max 10 MB) or paste at least 50 characters of study notes.", "warning")
            return redirect(url_for("quiz.upload"))

        generated_mcqs, mode = generate_quiz(
            text=extracted,
            num_questions=num_questions,
            focus_topic=focus_topic,
            api_key=current_app.config.get("GEMINI_API_KEY", ""),
            model=current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash"),
        )

        if not generated_mcqs:
            flash("Could not generate questions from the provided content. Please provide richer notes.", "danger")
            return redirect(url_for("quiz.upload"))

        topics = sorted({q["topic_tag"] for q in generated_mcqs if q.get("topic_tag")})
        doc = Document(
            user_id=current_user.id,
            title=title,
            source_type=source_type,
            original_filename=original_filename,
            extracted_text=extracted,
            word_count=len(extracted.split()),
            topic_summary=", ".join(topics[:4]) or "Data Science",
        )
        db.session.add(doc)
        db.session.flush()

        for q in generated_mcqs:
            db.session.add(
                Question(
                    document_id=doc.id,
                    question_text=q["question_text"],
                    option_a=q["option_a"],
                    option_b=q["option_b"],
                    option_c=q["option_c"],
                    option_d=q["option_d"],
                    correct_option=q["correct_option"],
                    explanation=q["explanation"],
                    hint=q.get("hint", f"Think about core concepts in {q['topic_tag']}."),
                    difficulty=q["difficulty"],
                    topic_tag=q["topic_tag"],
                )
            )
        db.session.commit()

        engine_label = "Google Gemini AI" if mode == "gemini" else "Smart NLP Quiz Engine"
        flash(f"Generated {len(generated_mcqs)} questions using {engine_label}. Prove it!", "success")
        return redirect(url_for("quiz.take_quiz", doc_id=doc.id))

    user_docs = (
        Document.query.filter_by(user_id=current_user.id)
        .order_by(Document.created_at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "quiz/upload.html",
        documents=user_docs,
        prefill_topic=prefill_topic,
        prefill_notes=prefill_notes,
    )


@quiz_bp.route("/practice/<path:skill_name>", methods=["POST", "GET"])
@login_required
def practice_skill(skill_name: str):
    """Generate a targeted 6-question practice quiz directly for a missing skill."""
    clean_skill = _sanitize_title(skill_name, default="Data Science")[:80]
    study_text = build_skill_practice_text(clean_skill)

    generated_mcqs, mode = generate_quiz(
        text=study_text,
        num_questions=6,
        focus_topic=clean_skill,
        api_key=current_app.config.get("GEMINI_API_KEY", ""),
        model=current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash"),
    )

    doc = Document(
        user_id=current_user.id,
        title=f"{clean_skill} Skill Practice Quiz",
        source_type="skill_practice",
        original_filename=None,
        extracted_text=study_text,
        word_count=len(study_text.split()),
        topic_summary=clean_skill,
    )
    db.session.add(doc)
    db.session.flush()

    for q in generated_mcqs:
        db.session.add(
            Question(
                document_id=doc.id,
                question_text=q["question_text"],
                option_a=q["option_a"],
                option_b=q["option_b"],
                option_c=q["option_c"],
                option_d=q["option_d"],
                correct_option=q["correct_option"],
                explanation=q["explanation"],
                hint=q.get("hint", f"Think about core principles of {clean_skill}."),
                difficulty=q["difficulty"],
                topic_tag=clean_skill,
            )
        )
    db.session.commit()

    engine_label = "Google Gemini AI" if mode == "gemini" else "Smart NLP Quiz Engine"
    flash(f"Created a focused {clean_skill} practice quiz ({engine_label})!", "success")
    return redirect(url_for("quiz.take_quiz", doc_id=doc.id))


@quiz_bp.route("/take/<int:doc_id>", methods=["GET"])
@login_required
def take_quiz(doc_id: int):
    """Render interactive quiz UI with instant feedback, lifelines, timer ring, & shortcuts."""
    doc = Document.query.filter_by(id=doc_id, user_id=current_user.id).first_or_404()
    questions = Question.query.filter_by(document_id=doc.id).order_by(Question.id.asc()).all()
    if not questions:
        flash("This document has no questions yet.", "warning")
        return redirect(url_for("quiz.upload"))

    serialized_questions = [
        {
            "id": q.id,
            "question_text": q.question_text,
            "options": {"A": q.option_a, "B": q.option_b, "C": q.option_c, "D": q.option_d},
            "correct_option": q.correct_option,
            "explanation": q.explanation,
            "hint": q.hint or f"Consider the key {q.topic_tag} principle in the prompt.",
            "difficulty": q.difficulty,
            "topic_tag": q.topic_tag,
        }
        for q in questions
    ]
    return render_template("quiz/take.html", doc=doc, questions=serialized_questions)


@quiz_bp.route("/flashcards/<int:doc_id>", methods=["GET"])
@login_required
def flashcards(doc_id: int):
    """Convert quiz questions into interactive flip-card revision mode."""
    doc = Document.query.filter_by(id=doc_id, user_id=current_user.id).first_or_404()
    questions = Question.query.filter_by(document_id=doc.id).order_by(Question.id.asc()).all()
    if not questions:
        flash("No questions available for flashcards.", "warning")
        return redirect(url_for("quiz.upload"))

    cards = [
        {
            "index": idx + 1,
            "question_text": q.question_text,
            "correct_option": q.correct_option,
            "correct_text": q.options_dict().get(q.correct_option, ""),
            "explanation": q.explanation,
            "topic_tag": q.topic_tag,
            "difficulty": q.difficulty,
        }
        for idx, q in enumerate(questions)
    ]
    return render_template("quiz/flashcards.html", doc=doc, cards=cards)


@quiz_bp.route("/submit/<int:doc_id>", methods=["POST"])
@login_required
def submit_quiz(doc_id: int):
    """Evaluate submitted quiz, persist attempt/answers, award XP & badges, and redirect."""
    doc = Document.query.filter_by(id=doc_id, user_id=current_user.id).first_or_404()
    questions = Question.query.filter_by(document_id=doc.id).order_by(Question.id.asc()).all()
    if not questions:
        flash("No questions found for evaluation.", "danger")
        return redirect(url_for("quiz.upload"))

    try:
        time_taken = max(0, int(request.form.get("time_taken_seconds", 0)))
    except (TypeError, ValueError):
        time_taken = 0

    correct_count = 0
    topic_stats = {}
    answer_rows = []

    for q in questions:
        selected = (request.form.get(f"question_{q.id}", "") or "").strip().upper()
        if selected not in {"A", "B", "C", "D"}:
            selected = None
        is_correct = selected == q.correct_option
        if is_correct:
            correct_count += 1

        topic = q.topic_tag or "Data Science"
        topic_stats.setdefault(topic, {"correct": 0, "total": 0})
        topic_stats[topic]["total"] += 1
        if is_correct:
            topic_stats[topic]["correct"] += 1

        answer_rows.append((q.id, selected, is_correct, topic))

    total_q = len(questions)
    score_pct = round((correct_count / total_q) * 100.0, 2) if total_q else 0.0
    breakdown = {
        t: round((v["correct"] / v["total"]) * 100.0, 1) for t, v in topic_stats.items()
    }

    attempt = QuizAttempt(
        user_id=current_user.id,
        document_id=doc.id,
        title=doc.title,
        total_questions=total_q,
        correct_count=correct_count,
        score_percent=score_pct,
        time_taken_seconds=time_taken,
        topic_breakdown=json.dumps(breakdown),
    )
    db.session.add(attempt)
    db.session.flush()

    for q_id, selected, is_correct, topic in answer_rows:
        db.session.add(
            AttemptAnswer(
                attempt_id=attempt.id,
                question_id=q_id,
                selected_option=selected,
                is_correct=is_correct,
                topic_tag=topic,
            )
        )
    db.session.flush()

    rewards = record_quiz_gamification(current_user, attempt)
    session["last_quiz_rewards"] = {
        "attempt_id": attempt.id,
        "xp_gained": rewards["xp_gained"],
        "new_badges": rewards["new_badges"],
    }

    flash(f"Quiz complete! Earned +{rewards['xp_gained']} XP ({score_pct}%).", "success")
    return redirect(url_for("quiz.result", attempt_id=attempt.id))


@quiz_bp.route("/result/<int:attempt_id>", methods=["GET"])
@login_required
def result(attempt_id: int):
    """Display animated quiz score, confetti trigger, badge unlocks, and question review."""
    attempt = QuizAttempt.query.filter_by(id=attempt_id, user_id=current_user.id).first_or_404()
    answers = AttemptAnswer.query.filter_by(attempt_id=attempt.id).order_by(AttemptAnswer.id.asc()).all()

    try:
        topic_breakdown = json.loads(attempt.topic_breakdown or "{}")
    except json.JSONDecodeError:
        topic_breakdown = {}

    rewards = session.pop("last_quiz_rewards", None)
    if not rewards or rewards.get("attempt_id") != attempt.id:
        rewards = {"xp_gained": 0, "new_badges": []}

    review_items = []
    for ans in answers:
        q = ans.question
        if not q:
            continue
        review_items.append(
            {
                "question_text": q.question_text,
                "options": q.options_dict(),
                "selected_option": ans.selected_option,
                "correct_option": q.correct_option,
                "is_correct": ans.is_correct,
                "explanation": q.explanation,
                "difficulty": q.difficulty,
                "topic_tag": q.topic_tag,
            }
        )

    return render_template(
        "quiz/result.html",
        attempt=attempt,
        topic_breakdown=topic_breakdown,
        review_items=review_items,
        rewards=rewards,
    )
