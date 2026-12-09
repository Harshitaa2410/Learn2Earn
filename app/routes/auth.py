"""Authentication blueprint: register, login, logout, and demo sign-in."""

import re
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField
from wtforms.validators import DataRequired, Email, EqualTo, Length

from app.models import Profile, User, db

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


class RegisterForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email Address", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )


class LoginForm(FlaskForm):
    email = StringField("Email Address", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])


def _clean_text(value: str) -> str:
    return re.sub(r"<[^>]+>", "", (value or "")).strip()


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new student account and initialize their profile."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard"))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        existing = User.query.filter_by(email=email).first()
        if existing:
            flash("An account with that email already exists. Please sign in.", "warning")
            return redirect(url_for("auth.login"))

        user = User(email=email, role="student")
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        profile = Profile(
            user_id=user.id,
            full_name=_clean_text(form.full_name.data),
            preferred_domain="Data Science",
            preferred_location="Remote",
        )
        db.session.add(profile)
        db.session.commit()

        login_user(user)
        flash("Welcome to Learn2Earn! Complete your profile to unlock tailored internship matches.", "success")
        return redirect(url_for("profile.edit_profile"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing student account."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            flash(f"Welcome back, {user.display_name}!", "success")
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            return redirect(url_for("dashboard.dashboard"))
        flash("Invalid email or password. Please try again.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/demo-login", methods=["POST"])
def demo_login():
    """One-click sign-in into the seeded demo student account for hackathon demos."""
    demo_user = User.query.filter_by(email="demo@learn2earn.com").first()
    if not demo_user:
        flash("Demo account is not seeded yet. Run python seed.py first.", "warning")
        return redirect(url_for("auth.login"))
    login_user(demo_user)
    flash("Signed in as Demo Student (Aarav Sharma) with pre-seeded quiz history.", "info")
    return redirect(url_for("dashboard.dashboard"))


@auth_bp.route("/logout", methods=["POST", "GET"])
@login_required
def logout():
    """Log out the current user."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("dashboard.landing"))
