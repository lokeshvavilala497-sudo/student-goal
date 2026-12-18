"""DISHA AI - Discover Your Skills. Explore Your Future."""
import secrets

import click
from flask import Flask, abort, render_template, request, session

from config import Config
from database.db import close_db, init_db


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.teardown_appcontext(close_db)

    from routes.assessment import assessment_bp
    from routes.auth import auth_bp
    from routes.career import career_bp
    from routes.challenges import challenges_bp
    from routes.dashboard import dashboard_bp
    from routes.guardian import guardian_bp
    for bp in (auth_bp, assessment_bp, challenges_bp, career_bp, dashboard_bp, guardian_bp):
        app.register_blueprint(bp)

    @app.route("/")
    def index():
        return render_template("index.html")

    # ---- CSRF protection for every POST (forms send csrf_token, fetch sends X-CSRFToken)
    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def csrf_protect():
        if request.method == "POST":
            sent = request.form.get("csrf_token") or request.headers.get("X-CSRFToken", "")
            if not session.get("_csrf") or not secrets.compare_digest(session["_csrf"], sent):
                abort(400)

    @app.after_request
    def secure_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    messages = {400: ("Request not accepted", "Your session may have expired. Go back, refresh the page and try again."),
                404: ("Page not found", "We could not find that page. Check the address or go back home."),
                413: ("Too much data", "That request was too large."),
                500: ("Something went wrong", "An unexpected error happened on our side. Please try again.")}

    def handle(err):
        code = getattr(err, "code", 500)
        title, text = messages.get(code, messages[500])
        return render_template("error.html", code=code, title=title, text=text), code

    for c in messages:
        app.register_error_handler(c, handle)

    @app.cli.command("reset-db")
    def reset_db():
        """Delete and recreate the database with sample data."""
        init_db(app, reset=True)
        click.echo("Database reset.")

    init_db(app)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=Config.DEBUG, port=5000)
