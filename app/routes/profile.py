"""Student profile blueprint: editable profile, skill tags, completeness ring, badge check."""

import json
import re
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length

from app.models import Profile, Skill, UserSkill, db
from app.services.gamification import evaluate_and_unlock_badges

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")

DOMAIN_CHOICES = [
    ("Full Stack Development", "Full Stack Development"),
    ("Frontend Development", "Frontend Development"),
    ("Backend Development", "Backend Development"),
    ("Web Development", "Web Development"),
    ("Software Engineering", "Software Engineering"),
    ("Generative AI & LLM Engineering", "Generative AI & LLM Engineering"),
    ("Data Science", "Data Science"),
    ("Data Analytics", "Data Analytics"),
    ("Machine Learning", "Machine Learning"),
    ("Business Intelligence", "Business Intelligence"),
    ("Product Analytics", "Product Analytics"),
    ("NLP & AI", "NLP & AI"),
    ("Data Engineering", "Data Engineering"),
    ("Mobile App Development", "Mobile App Development"),
    ("Cloud & DevOps", "Cloud & DevOps"),
    ("Site Reliability Engineering (SRE)", "Site Reliability Engineering (SRE)"),
    ("Cybersecurity", "Cybersecurity"),
    ("QA & Test Automation", "QA & Test Automation"),
    ("UI/UX Design", "UI/UX Design"),
    ("Database Administration", "Database Administration"),
    ("AR/VR & Computer Vision", "AR/VR & Computer Vision"),
    ("Game Development", "Game Development"),
    ("Blockchain & Web3", "Blockchain & Web3"),
    ("Embedded Systems & IoT", "Embedded Systems & IoT"),
    ("Product Management (Tech)", "Product Management (Tech)"),
]

LOCATION_CHOICES = [
    ("Remote", "Remote"),
    ("Pan India", "Pan India"),
    ("Bengaluru", "Bengaluru, Karnataka"),
    ("Mumbai", "Mumbai, Maharashtra"),
    ("Delhi NCR", "Delhi NCR"),
    ("Gurugram", "Gurugram, Haryana"),
    ("Noida", "Noida, Uttar Pradesh"),
    ("Hyderabad", "Hyderabad, Telangana"),
    ("Pune", "Pune, Maharashtra"),
    ("Chennai", "Chennai, Tamil Nadu"),
    ("Kolkata", "Kolkata, West Bengal"),
    ("Ahmedabad", "Ahmedabad, Gujarat"),
    ("Jaipur", "Jaipur, Rajasthan"),
    ("Chandigarh", "Chandigarh"),
    ("Mohali", "Mohali, Punjab"),
    ("Indore", "Indore, Madhya Pradesh"),
    ("Bhopal", "Bhopal, Madhya Pradesh"),
    ("Lucknow", "Lucknow, Uttar Pradesh"),
    ("Kanpur", "Kanpur, Uttar Pradesh"),
    ("Varanasi", "Varanasi, Uttar Pradesh"),
    ("Prayagraj", "Prayagraj, Uttar Pradesh"),
    ("Agra", "Agra, Uttar Pradesh"),
    ("Patna", "Patna, Bihar"),
    ("Ranchi", "Ranchi, Jharkhand"),
    ("Jamshedpur", "Jamshedpur, Jharkhand"),
    ("Dhanbad", "Dhanbad, Jharkhand"),
    ("Bhubaneswar", "Bhubaneswar, Odisha"),
    ("Cuttack", "Cuttack, Odisha"),
    ("Guwahati", "Guwahati, Assam"),
    ("Kochi", "Kochi, Kerala"),
    ("Thiruvananthapuram", "Thiruvananthapuram, Kerala"),
    ("Kozhikode", "Kozhikode, Kerala"),
    ("Coimbatore", "Coimbatore, Tamil Nadu"),
    ("Madurai", "Madurai, Tamil Nadu"),
    ("Tiruchirappalli", "Tiruchirappalli, Tamil Nadu"),
    ("Salem", "Salem, Tamil Nadu"),
    ("Visakhapatnam", "Visakhapatnam, Andhra Pradesh"),
    ("Vijayawada", "Vijayawada, Andhra Pradesh"),
    ("Tirupati", "Tirupati, Andhra Pradesh"),
    ("Warangal", "Warangal, Telangana"),
    ("Mysuru", "Mysuru, Karnataka"),
    ("Mangaluru", "Mangaluru, Karnataka"),
    ("Hubballi-Dharwad", "Hubballi-Dharwad, Karnataka"),
    ("Nagpur", "Nagpur, Maharashtra"),
    ("Nashik", "Nashik, Maharashtra"),
    ("Aurangabad", "Aurangabad, Maharashtra"),
    ("Surat", "Surat, Gujarat"),
    ("Vadodara", "Vadodara, Gujarat"),
    ("Rajkot", "Rajkot, Gujarat"),
    ("Gandhinagar", "Gandhinagar, Gujarat"),
    ("Udaipur", "Udaipur, Rajasthan"),
    ("Jodhpur", "Jodhpur, Rajasthan"),
    ("Kota", "Kota, Rajasthan"),
    ("Dehradun", "Dehradun, Uttarakhand"),
    ("Shimla", "Shimla, Himachal Pradesh"),
    ("Jammu", "Jammu, J&K"),
    ("Srinagar", "Srinagar, J&K"),
    ("Amritsar", "Amritsar, Punjab"),
    ("Ludhiana", "Ludhiana, Punjab"),
    ("Raipur", "Raipur, Chhattisgarh"),
    ("Panaji (Goa)", "Panaji, Goa"),
    ("Puducherry", "Puducherry"),
    ("Shillong", "Shillong, Meghalaya"),
    ("Agartala", "Agartala, Tripura"),
    ("Imphal", "Imphal, Manipur"),
    ("Gangtok", "Gangtok, Sikkim"),
    ("Itanagar", "Itanagar, Arunachal Pradesh"),
    ("Aizawl", "Aizawl, Mizoram"),
    ("Kohima", "Kohima, Nagaland"),
    ("Siliguri", "Siliguri, West Bengal"),
]


class ProfileForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=150)])
    education = StringField("Education / Degree", validators=[Length(max=255)])
    interests = TextAreaField("Learning Interests", validators=[Length(max=1000)])
    career_goal = StringField("Career Goal", validators=[Length(max=255)])
    preferred_domain = SelectField("Preferred Domain", choices=DOMAIN_CHOICES)
    preferred_location = SelectField("Preferred Location", choices=LOCATION_CHOICES)


def _sanitize(text: str) -> str:
    return re.sub(r"<[^>]+>", "", (text or "")).strip()


@profile_bp.route("/", methods=["GET", "POST"])
@login_required
def edit_profile():
    """Display and update student profile, skills tags, and circular completeness meter."""
    profile = current_user.profile
    if not profile:
        profile = Profile(user_id=current_user.id, full_name=current_user.display_name)
        db.session.add(profile)
        db.session.commit()

    form = ProfileForm(obj=profile)
    all_skills = Skill.query.order_by(Skill.name.asc()).all()

    if form.validate_on_submit():
        profile.full_name = _sanitize(form.full_name.data)
        profile.education = _sanitize(form.education.data)
        profile.interests = _sanitize(form.interests.data)
        profile.career_goal = _sanitize(form.career_goal.data)
        profile.preferred_domain = form.preferred_domain.data
        profile.preferred_location = form.preferred_location.data

        raw_skills_json = request.form.get("skills_payload", "[]")
        try:
            parsed_skills = json.loads(raw_skills_json)
        except json.JSONDecodeError:
            parsed_skills = []

        UserSkill.query.filter_by(user_id=current_user.id).delete()
        seen_ids = set()
        for item in parsed_skills:
            if isinstance(item, dict):
                raw_name = _sanitize(str(item.get("name", "")))[:80]
                try:
                    proficiency = max(20, min(100, int(item.get("proficiency", 65))))
                except (TypeError, ValueError):
                    proficiency = 65
            else:
                raw_name = _sanitize(str(item))[:80]
                proficiency = 65

            if not raw_name:
                continue

            skill = Skill.query.filter(Skill.name.ilike(raw_name)).first()
            if not skill:
                skill = Skill(name=raw_name, category="Custom")
                db.session.add(skill)
                db.session.flush()

            if skill.id not in seen_ids:
                seen_ids.add(skill.id)
                db.session.add(
                    UserSkill(
                        user_id=current_user.id,
                        skill_id=skill.id,
                        proficiency_level=proficiency,
                    )
                )

        db.session.flush()
        new_badges = evaluate_and_unlock_badges(current_user)
        db.session.commit()

        flash("Profile and skills updated successfully! Recommendations refreshed.", "success")
        for b in new_badges:
            flash(f"Badge Unlocked: {b['name']} (+{b['xp_reward']} XP)!", "info")
        return redirect(url_for("profile.edit_profile"))

    current_skills = [
        {"name": us.skill.name, "proficiency": us.proficiency_level, "category": us.skill.category}
        for us in current_user.user_skills
        if us.skill
    ]
    completeness = profile.compute_completeness(skill_count=len(current_skills))

    return render_template(
        "profile/edit.html",
        form=form,
        profile=profile,
        completeness=completeness,
        current_skills=current_skills,
        available_skills=[s.name for s in all_skills],
    )
