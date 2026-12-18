"""Parent and teacher view. Access needs a code that the student creates and can switch off.
Only a first name and summary results are shown; no email, age, location or raw answers."""
import time
from datetime import datetime, timezone

from flask import Blueprint, flash, render_template, request

from database.db import get_db
from routes.dashboard import progress_rows
from services.assessment_engine import INTEREST_CATEGORIES, features_from, get_snapshot, interest_level
from services.recommendation_engine import load_recommendations
from services.roadmap_generator import build_learning_plan

guardian_bp = Blueprint("guardian", __name__, url_prefix="/guardian")
_TRIES = {}


@guardian_bp.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("guardian.html", view=None)
    now = time.time()
    tries = [t for t in _TRIES.get(request.remote_addr, []) if now - t < 600]
    if len(tries) >= 10:
        flash("Too many wrong codes. Please wait 10 minutes.", "danger")
        return render_template("guardian.html", view=None), 429
    code = request.form.get("code", "").strip().upper().replace(" ", "")
    db = get_db()
    row = db.execute("SELECT * FROM student_profiles WHERE share_code = ? AND share_enabled = 1", (code,)).fetchone() if code else None
    if not row or not row["share_expires_at"] or row["share_expires_at"] < datetime.now(timezone.utc).isoformat():
        _TRIES[request.remote_addr] = tries + [now]
        flash("That code is not valid or has expired. Ask the student for a new one.", "danger")
        return render_template("guardian.html", view=None), 404
    uid = row["user_id"]
    snap = get_snapshot(db, uid)
    recs = load_recommendations(db, uid)
    view = {"first_name": row["full_name"].split()[0],
            "interests": [{"label": INTEREST_CATEGORIES[k]["label"], "score": v, "level": interest_level(v)}
                          for k, v in sorted((snap["interests"] or {}).items(), key=lambda kv: -kv[1])],
            "skills": list((snap["skills"] or {}).values()),
            "recs": recs[:4], "plan": build_learning_plan(snap["skills"], recs),
            "progress": progress_rows(db, uid), "expires": row["share_expires_at"][:10]}
    return render_template("guardian.html", view=view)
