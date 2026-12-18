"""Registration, login, logout and the login_required guard."""
import functools
import re
import time

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import get_db
from services.assessment_engine import CLASS_OPTIONS, SUBJECTS

auth_bp = Blueprint("auth", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_FAILS = {}  # "ip|email" -> (count, first_time)  (simple in-memory login throttle)


@auth_bp.before_app_request
def load_user():
    g.user = None
    if request.endpoint == "static":
        return
    uid = session.get("user_id")
    if uid:
        row = get_db().execute(
            """SELECT u.id, u.email, p.full_name, p.age, p.class_completed, p.location, p.favourite_subjects,
                      p.share_code, p.share_enabled, p.share_expires_at
               FROM users u LEFT JOIN student_profiles p ON p.user_id = u.id WHERE u.id = ?""", (uid,)).fetchone()
        if row is None:
            session.clear()
        else:
            g.user = row


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def _safe_next(target):
    return target if target and target.startswith("/") and not target.startswith("//") else None


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("dashboard.dashboard"))
    values, errors = {}, {}
    if request.method == "POST":
        f = request.form
        values = {"full_name": f.get("full_name", "").strip(), "email": f.get("email", "").strip().lower(),
                  "age": f.get("age", "").strip(), "class_completed": f.get("class_completed", ""),
                  "location": f.get("location", "").strip(), "subjects": f.getlist("subjects")}
        pw, pw2 = f.get("password", ""), f.get("confirm_password", "")
        if not 2 <= len(values["full_name"]) <= 60 or any(c.isdigit() for c in values["full_name"]) or "<" in values["full_name"] or ">" in values["full_name"]:
            errors["full_name"] = "Enter your name (2 to 60 letters, no numbers)."
        if not EMAIL_RE.match(values["email"]) or len(values["email"]) > 120:
            errors["email"] = "Enter a valid email address."
        try:
            age = int(values["age"])
            if not 10 <= age <= 25:
                raise ValueError
        except ValueError:
            age = None
            errors["age"] = "Enter your age as a number between 10 and 25."
        if values["class_completed"] not in CLASS_OPTIONS:
            errors["class_completed"] = "Choose the class you completed."
        if not 2 <= len(values["location"]) <= 80:
            errors["location"] = "Enter your town or city (2 to 80 characters)."
        subs = [s for s in values["subjects"] if s in SUBJECTS]
        if not 1 <= len(subs) <= 4:
            errors["subjects"] = "Pick 1 to 4 favourite subjects."
        if len(pw) < 8 or not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
            errors["password"] = "Use at least 8 characters with letters and numbers."
        elif pw != pw2:
            errors["confirm_password"] = "The two passwords do not match."
        db = get_db()
        if "email" not in errors and db.execute("SELECT 1 FROM users WHERE email = ?", (values["email"],)).fetchone():
            errors["email"] = "This email is already registered. Try logging in."
        if not errors:
            cur = db.execute("INSERT INTO users (email, password_hash) VALUES (?,?)",
                             (values["email"], generate_password_hash(pw)))
            db.execute("""INSERT INTO student_profiles (user_id, full_name, age, class_completed, location, favourite_subjects)
                          VALUES (?,?,?,?,?,?)""",
                       (cur.lastrowid, values["full_name"], age, values["class_completed"], values["location"], "|".join(subs)))
            db.commit()
            session.clear()
            session["user_id"] = cur.lastrowid
            session.permanent = True
            flash("Welcome to DISHA AI! Start with the interest test.", "success")
            return redirect(url_for("assessment.index"))
        flash("Please fix the highlighted fields.", "danger")
    return render_template("register.html", values=values, errors=errors, subjects=SUBJECTS, classes=CLASS_OPTIONS)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        key = f"{request.remote_addr}|{email}"
        count, first = _FAILS.get(key, (0, time.time()))
        if time.time() - first > 300:
            count, first = 0, time.time()
        if count >= 5:
            flash("Too many tries. Please wait 5 minutes and try again.", "danger")
            return render_template("login.html", email=email), 429
        row = get_db().execute("SELECT id, password_hash FROM users WHERE email = ?", (email,)).fetchone()
        if row and check_password_hash(row["password_hash"], pw):
            _FAILS.pop(key, None)
            session.clear()
            session["user_id"] = row["id"]
            session.permanent = True
            flash("You are logged in.", "success")
            return redirect(_safe_next(request.args.get("next")) or url_for("dashboard.dashboard"))
        _FAILS[key] = (count + 1, first)
        flash("Email or password is not correct.", "danger")
        return render_template("login.html", email=email), 401
    return render_template("login.html", email="")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))
