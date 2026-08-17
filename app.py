import os
from flask import Flask
from flask_login import LoginManager
from models import User
import db as database

login_manager = LoginManager()


def create_app():
    app = Flask(__name__, instance_relative_config=False)
    app.config["SECRET_KEY"] = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-prod")
    app.config["DATABASE"] = os.path.join(app.root_path, "instance", "idsms.db")

    os.makedirs(os.path.join(app.root_path, "instance"), exist_ok=True)

    database.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        return User.get(int(user_id))

    # Custom Jinja2 filters
    @app.template_filter("enumerate")
    def jinja_enumerate(iterable, start=0):
        return enumerate(iterable, start=start)

    from blueprints.auth import auth_bp
    from blueprints.dashboard import dashboard_bp
    from blueprints.patients import patients_bp
    from blueprints.assessments import assessments_bp
    from blueprints.alerts import alerts_bp
    from blueprints.referrals import referrals_bp
    from blueprints.followups import followups_bp
    from blueprints.reports import reports_bp
    from blueprints.users import users_bp
    from blueprints.facilities import facilities_bp
    from blueprints.audit_logs import audit_bp
    from blueprints.profile import profile_bp
    from blueprints.export import export_bp
    from blueprints.my_health import my_health_bp
    from blueprints.admin_approvals import approvals_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(patients_bp)
    app.register_blueprint(assessments_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(referrals_bp)
    app.register_blueprint(followups_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(facilities_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(my_health_bp)
    app.register_blueprint(approvals_bp)

    return app
