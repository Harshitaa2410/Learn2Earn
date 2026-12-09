"""Flask application factory for Learn2Earn."""

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.exceptions import RequestEntityTooLarge

from app.config import Config
from app.models import User, db

login_manager = LoginManager()
csrf = CSRFProtect()


@login_manager.user_loader
def load_user(user_id: str):
    """Load authenticated user by primary key."""
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def create_app(config_class=Config) -> Flask:
    """Create and configure the Learn2Earn Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to access your learning workspace."
    login_manager.login_message_category = "info"

    from app.routes.api import api_bp
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.mentor import mentor_bp
    from app.routes.profile import profile_bp
    from app.routes.quiz import quiz_bp
    from app.routes.recommend import recommend_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(recommend_bp)
    app.register_blueprint(mentor_bp)
    app.register_blueprint(api_bp)

    @app.context_processor
    def inject_nav_gamification():
        """Expose live XP, level badge, and streak flame to navbar on all pages."""
        if current_user.is_authenticated:
            from app.services.gamification import get_level_info, get_streak_days

            return {
                "nav_level": get_level_info(current_user.xp or 0),
                "nav_streak": get_streak_days(current_user.id),
            }
        return {"nav_level": None, "nav_streak": 0}

    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(_error):
        flash("Uploaded file exceeds the 10 MB limit. Please choose a smaller PDF.", "danger")
        return redirect(request.referrer or url_for("quiz.upload"))

    @app.errorhandler(404)
    def handle_not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def handle_server_error(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    return app
