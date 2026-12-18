"""Practical skill challenges."""
import json

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from database.db import get_db
from routes.auth import login_required
from services.assessment_engine import SKILLS, parse_ideas, score_challenge, summarize_skills
from services.recommendation_engine import generate_and_store

challenges_bp = Blueprint("challenges", __name__, url_prefix="/challenges")


@challenges_bp.route("/")
@login_required
def index():
    db = get_db()
    challenges = db.execute("SELECT * FROM skill_challenges ORDER BY position").fetchall()
    rows = db.execute("SELECT * FROM challenge_results WHERE user_id = ?", (g.user["id"],)).fetchall()
    results = {r["challenge_id"]: r for r in rows}
    if results and not request.args.get("retake"):
        details = []
        for ch in challenges:
            res = results.get(ch["id"])
            if not res:
                continue
            options = json.loads(ch["options_json"])
            fb = score_challenge(ch, res["answer"])
            d = {"title": ch["title"], "skill": SKILLS[ch["skill_type"]]["label"], "context": ch["context"],
                 "prompt": ch["prompt"], "type": ch["challenge_type"], "score": round(res["score"] * 100),
                 "is_correct": bool(res["is_correct"]), "feedback": fb["feedback"], "explanation": ch["explanation"],
                 "demonstrates": ch["skills_demonstrated"] if res["score"] >= 0.6 else ""}
            if ch["challenge_type"] == "ideas":
                d["your"], d["correct"] = parse_ideas(res["answer"]), None
            else:
                idx = int(res["answer"]) if res["answer"].lstrip("-").isdigit() else -1
                d["your"] = options[idx] if 0 <= idx < len(options) else "(no answer)"
                d["correct"] = options[ch["correct_index"]]
            details.append(d)
        skills = summarize_skills(challenges, results)
        chart = {"labels": [v["label"] for v in skills.values()], "values": [v["score"] for v in skills.values()]}
        return render_template("challenges.html", details=details, skills=skills, chart=chart)
    items = [{"ch": c, "options": json.loads(c["options_json"]), "skill": SKILLS[c["skill_type"]]["label"]} for c in challenges]
    return render_template("challenges.html", details=None, items=items)


@challenges_bp.route("/submit", methods=["POST"])
@login_required
def submit():
    db = get_db()
    challenges = db.execute("SELECT * FROM skill_challenges ORDER BY position").fetchall()
    scored = []
    for ch in challenges:
        raw = request.form.get(f"c_{ch['id']}", "").strip()[:1000]
        if ch["challenge_type"] == "mcq":
            options = json.loads(ch["options_json"])
            if not raw.isdigit() or int(raw) >= len(options):
                flash("Please answer every multiple-choice challenge.", "danger")
                return redirect(url_for("challenges.index", retake=1))
        res = score_challenge(ch, raw)
        scored.append((ch["id"], raw, res))
    db.execute("DELETE FROM challenge_results WHERE user_id = ?", (g.user["id"],))
    for cid, raw, res in scored:
        db.execute("INSERT INTO challenge_results (user_id, challenge_id, answer, score, is_correct) VALUES (?,?,?,?,?)",
                   (g.user["id"], cid, raw, res["score"], int(res["is_correct"])))
    db.commit()
    generate_and_store(db, g.user["id"])
    flash("Challenges complete. See your results below.", "success")
    return redirect(url_for("challenges.index"))
