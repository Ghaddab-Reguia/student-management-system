import hmac
import secrets

from flask import Flask, abort, render_template, request, session
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to continue."
login_manager.login_message_category = "error"


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object("config.Config")
    if overrides:
        app.config.update(overrides)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY is not set. Copy .env.example to .env and set a long random value."
        )

    db.init_app(app)
    login_manager.init_app(app)

    from . import models  # noqa: F401  (registers models and the user loader)
    from .cli import register_cli
    from .routes import auth, courses, grades, main, students

    for module in (auth, main, students, courses, grades):
        app.register_blueprint(module.bp)
    register_cli(app)

    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def csrf_protect():
        if app.config["CSRF_ENABLED"] and request.method == "POST":
            expected = session.get("_csrf", "")
            sent = request.form.get("_csrf", "")
            if not expected or not hmac.compare_digest(expected, sent):
                abort(400)

    @app.errorhandler(400)
    def bad_request(_):
        return render_template("error.html", code=400,
                               message="The request could not be verified. Go back, reload the page and try again."), 400

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", code=404, message="That page does not exist."), 404

    return app
