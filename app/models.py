"""SQLAlchemy ORM models matching schema.sql (16 tables) for Learn2Earn."""

from datetime import datetime, timezone
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


def utcnow():
    """Return naive UTC datetime for consistent MySQL storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Registered student user account with XP, level, and daily study goal."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="student")
    xp = db.Column(db.Integer, nullable=False, default=0)
    level = db.Column(db.Integer, nullable=False, default=1)
    daily_goal_target = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    profile = db.relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    user_skills = db.relationship("UserSkill", back_populates="user", cascade="all, delete-orphan")
    documents = db.relationship("Document", back_populates="user", cascade="all, delete-orphan")
    quiz_attempts = db.relationship("QuizAttempt", back_populates="user", cascade="all, delete-orphan")
    user_badges = db.relationship("UserBadge", back_populates="user", cascade="all, delete-orphan")
    activity_logs = db.relationship("ActivityLog", back_populates="user", cascade="all, delete-orphan")
    saved_internships = db.relationship("SavedInternship", back_populates="user", cascade="all, delete-orphan")
    roadmap_steps = db.relationship("RoadmapProgress", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def display_name(self) -> str:
        if self.profile and self.profile.full_name:
            return self.profile.full_name
        return self.email.split("@")[0].title()


class Profile(db.Model):
    """Student academic, interest, and career goal profile."""

    __tablename__ = "profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    full_name = db.Column(db.String(150), nullable=False, default="")
    education = db.Column(db.String(255), nullable=False, default="")
    interests = db.Column(db.Text, nullable=True)
    career_goal = db.Column(db.String(255), nullable=False, default="")
    preferred_domain = db.Column(db.String(120), nullable=False, default="Data Science")
    preferred_location = db.Column(db.String(120), nullable=False, default="Remote")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="profile")

    def compute_completeness(self, skill_count: int = 0) -> dict:
        """Compute profile completeness percentage and missing field checklist."""
        checks = [
            ("Full Name", bool(self.full_name and self.full_name.strip())),
            ("Education", bool(self.education and self.education.strip())),
            ("Skills (at least 3)", skill_count >= 3),
            ("Interests", bool(self.interests and self.interests.strip())),
            ("Career Goal", bool(self.career_goal and self.career_goal.strip())),
            ("Preferred Domain", bool(self.preferred_domain and self.preferred_domain.strip())),
            ("Preferred Location", bool(self.preferred_location and self.preferred_location.strip())),
        ]
        completed = sum(1 for _, ok in checks if ok)
        percent = int(round((completed / len(checks)) * 100))
        missing = [label for label, ok in checks if not ok]
        return {"percent": percent, "completed": completed, "total": len(checks), "missing": missing}


class Skill(db.Model):
    """Canonical skill taxonomy shared across users, internships, and resources."""

    __tablename__ = "skills"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, default="Data Science")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user_skills = db.relationship("UserSkill", back_populates="skill", cascade="all, delete-orphan")
    internship_skills = db.relationship("InternshipSkill", back_populates="skill", cascade="all, delete-orphan")
    resources = db.relationship("Resource", back_populates="skill", cascade="all, delete-orphan")


class UserSkill(db.Model):
    """Many-to-many link between a student and their skills with proficiency."""

    __tablename__ = "user_skills"
    __table_args__ = (db.UniqueConstraint("user_id", "skill_id", name="uq_user_skill"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    proficiency_level = db.Column(db.Integer, nullable=False, default=65)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="user_skills")
    skill = db.relationship("Skill", back_populates="user_skills")


class Document(db.Model):
    """Uploaded PDF or pasted study notes used to generate quizzes."""

    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    source_type = db.Column(db.String(20), nullable=False, default="text")
    original_filename = db.Column(db.String(255), nullable=True)
    extracted_text = db.Column(db.Text(length=4294967295), nullable=False)
    word_count = db.Column(db.Integer, nullable=False, default=0)
    topic_summary = db.Column(db.String(255), nullable=False, default="Data Science")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", back_populates="documents")
    questions = db.relationship("Question", back_populates="document", cascade="all, delete-orphan")
    quiz_attempts = db.relationship("QuizAttempt", back_populates="document", cascade="all, delete-orphan")


class Question(db.Model):
    """Generated multiple-choice question tied to a study document."""

    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(500), nullable=False)
    option_b = db.Column(db.String(500), nullable=False)
    option_c = db.Column(db.String(500), nullable=False)
    option_d = db.Column(db.String(500), nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)
    explanation = db.Column(db.Text, nullable=False)
    hint = db.Column(db.Text, nullable=True)
    difficulty = db.Column(db.String(20), nullable=False, default="Medium")
    topic_tag = db.Column(db.String(100), nullable=False, default="Data Science", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    document = db.relationship("Document", back_populates="questions")
    attempt_answers = db.relationship("AttemptAnswer", back_populates="question", cascade="all, delete-orphan")

    def options_dict(self) -> dict:
        return {"A": self.option_a, "B": self.option_b, "C": self.option_c, "D": self.option_d}


class QuizAttempt(db.Model):
    """Recorded quiz submission with score and per-topic breakdown."""

    __tablename__ = "quiz_attempts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    total_questions = db.Column(db.Integer, nullable=False)
    correct_count = db.Column(db.Integer, nullable=False)
    score_percent = db.Column(db.Numeric(5, 2), nullable=False)
    time_taken_seconds = db.Column(db.Integer, nullable=False, default=0)
    topic_breakdown = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", back_populates="quiz_attempts")
    document = db.relationship("Document", back_populates="quiz_attempts")
    answers = db.relationship("AttemptAnswer", back_populates="attempt", cascade="all, delete-orphan")


class AttemptAnswer(db.Model):
    """Per-question response recorded for a quiz attempt."""

    __tablename__ = "attempt_answers"

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    selected_option = db.Column(db.String(1), nullable=True)
    is_correct = db.Column(db.Boolean, nullable=False, default=False)
    topic_tag = db.Column(db.String(100), nullable=False, default="Data Science", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    attempt = db.relationship("QuizAttempt", back_populates="answers")
    question = db.relationship("Question", back_populates="attempt_answers")


class Internship(db.Model):
    """Seeded internship opportunity in Data Science & Data Analytics."""

    __tablename__ = "internships"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(150), nullable=False)
    domain = db.Column(db.String(100), nullable=False, index=True)
    location = db.Column(db.String(120), nullable=False, index=True)
    work_mode = db.Column(db.String(50), nullable=False, default="Hybrid")
    stipend = db.Column(db.String(80), nullable=False)
    stipend_amount = db.Column(db.Integer, nullable=False, default=0, index=True)
    duration = db.Column(db.String(60), nullable=False)
    duration_months = db.Column(db.Integer, nullable=False, default=3)
    description = db.Column(db.Text, nullable=False)
    apply_url = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    internship_skills = db.relationship("InternshipSkill", back_populates="internship", cascade="all, delete-orphan")
    saved_by = db.relationship("SavedInternship", back_populates="internship", cascade="all, delete-orphan")


class InternshipSkill(db.Model):
    """Skills required or preferred by an internship."""

    __tablename__ = "internship_skills"
    __table_args__ = (db.UniqueConstraint("internship_id", "skill_id", name="uq_internship_skill"),)

    id = db.Column(db.Integer, primary_key=True)
    internship_id = db.Column(
        db.Integer, db.ForeignKey("internships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    importance = db.Column(db.String(20), nullable=False, default="required")

    internship = db.relationship("Internship", back_populates="internship_skills")
    skill = db.relationship("Skill", back_populates="internship_skills")


class Resource(db.Model):
    """Free learning resource mapped to a skill for gap closure."""

    __tablename__ = "resources"

    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    provider = db.Column(db.String(100), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    resource_type = db.Column(db.String(50), nullable=False, default="Course")
    duration_hint = db.Column(db.String(60), nullable=False, default="Self-paced")
    is_free = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    skill = db.relationship("Skill", back_populates="resources")


class Badge(db.Model):
    """Unlockable gamification achievement badge."""

    __tablename__ = "badges"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    icon = db.Column(db.String(80), nullable=False, default="bi-award-fill")
    xp_reward = db.Column(db.Integer, nullable=False, default=50)
    criteria_type = db.Column(db.String(60), nullable=False)
    criteria_value = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user_badges = db.relationship("UserBadge", back_populates="badge", cascade="all, delete-orphan")


class UserBadge(db.Model):
    """Achievement badges unlocked by a student."""

    __tablename__ = "user_badges"
    __table_args__ = (db.UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    badge_id = db.Column(db.Integer, db.ForeignKey("badges.id", ondelete="CASCADE"), nullable=False, index=True)
    unlocked_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="user_badges")
    badge = db.relationship("Badge", back_populates="user_badges")


class ActivityLog(db.Model):
    """Daily learning activity entries for 12-week heatmap, streaks, and daily goals."""

    __tablename__ = "activity_log"
    __table_args__ = (
        db.UniqueConstraint("user_id", "activity_date", "activity_type", name="uq_user_activity_date_type"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_date = db.Column(db.Date, nullable=False, index=True)
    activity_type = db.Column(db.String(60), nullable=False, default="quiz")
    xp_earned = db.Column(db.Integer, nullable=False, default=25)
    quizzes_completed = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="activity_logs")


class SavedInternship(db.Model):
    """Bookmarked internships saved by a student."""

    __tablename__ = "saved_internships"
    __table_args__ = (db.UniqueConstraint("user_id", "internship_id", name="uq_saved_internship"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    internship_id = db.Column(
        db.Integer, db.ForeignKey("internships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="saved_internships")
    internship = db.relationship("Internship", back_populates="saved_by")


class RoadmapProgress(db.Model):
    """Checkable learning roadmap milestones persisted per student."""

    __tablename__ = "roadmap_progress"
    __table_args__ = (db.UniqueConstraint("user_id", "step_key", name="uq_roadmap_user_step"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    internship_id = db.Column(db.Integer, db.ForeignKey("internships.id", ondelete="SET NULL"), nullable=True)
    stage = db.Column(db.String(40), nullable=False, default="Beginner")
    step_key = db.Column(db.String(120), nullable=False)
    step_label = db.Column(db.String(255), nullable=False)
    is_completed = db.Column(db.Boolean, nullable=False, default=False)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="roadmap_steps")
