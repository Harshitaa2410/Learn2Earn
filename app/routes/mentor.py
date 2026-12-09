"""AI Mentor chat blueprint providing context-aware career & study guidance."""

from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user, login_required

from app.services.mentor import get_mentor_reply

mentor_bp = Blueprint("mentor", __name__, url_prefix="/mentor")


@mentor_bp.route("/chat", methods=["POST"])
@login_required
def chat():
    """Handle floating AI Mentor chat requests via JSON."""
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip()
    result = get_mentor_reply(
        user=current_user,
        user_message=message,
        api_key=current_app.config.get("GEMINI_API_KEY", ""),
        model=current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash"),
    )
    return jsonify(result), 200
