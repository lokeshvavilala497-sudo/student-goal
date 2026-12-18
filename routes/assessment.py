"""Interest assessment (28 questions)."""
import json

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from database.db import get_db
from routes.auth import login_required
from services.assessment_engine import INTEREST_CATEGORIES, LIKERT, interest_level, score_interests, top_interests
from services.recommendation_engine import generate_and_store

assessment_bp = Blueprint("assessment", __name__, url_prefix="/assessment")
PER_PAGE = 7


@assessment_bp.route("/")
@login_required
def index():
    db = get_db()
    latest = db.execute("SELECT * FROM assessment_results WHERE user_id = ? ORDER BY id DESC LIMIT 1", (g.user["id"],)).fetchone()
    if latest and not request.args.get("retake"):
        scores = json.loads(latest["scores_json"])
        rows = [{"key": k, "label": INTEREST_CATEGORIES[k]["label"], "icon": INTEREST_CATEGORIES[k]["icon"],
                 "blurb": INTEREST_CATEGORIES[k]["blurb"], "score": v, "level": interest_level(v)}
                for k, v in sorted(scores.items(), key=lambda kv: -kv[1])]
        chart = {"labels": [INTEREST_CATEGORIES[k]["label"] for k in INTEREST_CATEGORIES],
                 "values": [scores[k] for k in INTEREST_CATEGORIES]}
        return render_template("assessment.html", result=rows, chart=chart, taken=latest["created_at"])
    questions = db.execute("SELECT * FROM assessment_questions ORDER BY position").fetchall()
    pages = [questions[i:i + PER_PAGE] for i in range(0, len(questions), PER_PAGE)]
    return render_template("assessment.html", result=None, pages=pages, per_page=PER_PAGE, likert=LIKERT, total=len(questions))


@assessment_bp.route("/submit", methods=["POST"])
@login_required
def submit():
    db = get_db()
    questions = db.execute("SELECT id, category FROM assessment_questions ORDER BY position").fetchall()
    answers = {}
    for q in questions:
        try:
            val = int(request.form.get(f"q_{q['id']}", ""))
        except ValueError:
            val = 0
        if not 1 <= val <= 5:
            flash("Please answer every question before you finish.", "danger")
            return redirect(url_for("assessment.index", retake=1))
        answers[q["id"]] = val
    scores = score_interests(questions, answers)
    top = ",".join(k for k, _ in top_interests(scores, 3))
    db.execute("INSERT INTO assessment_results (user_id, answers_json, scores_json, top_categories) VALUES (?,?,?,?)",
               (g.user["id"], json.dumps(answers), json.dumps(scores), top))
    db.commit()
    generate_and_store(db, g.user["id"])
    flash("Your interest profile is ready.", "success")
    return redirect(url_for("assessment.index"))
