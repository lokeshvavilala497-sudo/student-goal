"""Career suggestions, catalogue and roadmaps."""
import json

from flask import Blueprint, abort, g, jsonify, render_template, request

from database.db import get_db
from routes.auth import login_required
from services.assessment_engine import features_from, get_snapshot
from services.career_data import CAREER_INDEX, CAREERS, CATEGORY_ORDER
from services.recommendation_engine import generate_and_store, load_recommendations, rank_all
from services.roadmap_generator import build_roadmap

career_bp = Blueprint("career", __name__)


@career_bp.route("/careers")
@login_required
def careers():
    db = get_db()
    uid = g.user["id"]
    snap = get_snapshot(db, uid)
    recs = load_recommendations(db, uid)
    if not recs and (snap["interests"] or snap["skills"]):
        generate_and_store(db, uid)
        recs = load_recommendations(db, uid)
    cat = request.args.get("category")
    catalogue = [c for c in CAREERS if not cat or c["category"] == cat]
    return render_template("careers.html", careers=[r for r in recs if not r["pathway"]],
                           pathways=[r for r in recs if r["pathway"]], catalogue=catalogue,
                           categories=CATEGORY_ORDER, active=cat, has_interests=bool(snap["interests"]),
                           has_skills=bool(snap["skills"]))


@career_bp.route("/roadmap/<key>")
@login_required
def roadmap(key):
    career = CAREER_INDEX.get(key)
    if not career:
        abort(404)
    db = get_db()
    uid = g.user["id"]
    snap = get_snapshot(db, uid)
    data = build_roadmap(career, snap["skills"])
    ids = [s["id"] for s in data["steps"]]
    row = db.execute("SELECT * FROM learning_roadmaps WHERE user_id = ? AND career_key = ?", (uid, key)).fetchone()
    done = [s for s in json.loads(row["completed_steps_json"]) if s in ids] if row else []
    if row:
        db.execute("UPDATE learning_roadmaps SET roadmap_json = ?, completed_steps_json = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                   (json.dumps(data), json.dumps(done), row["id"]))
    else:
        db.execute("INSERT INTO learning_roadmaps (user_id, career_key, roadmap_json) VALUES (?,?,?)", (uid, key, json.dumps(data)))
    db.commit()
    fit = None
    if snap["interests"] or snap["skills"]:
        fit = next((r for r in rank_all(features_from(snap)) if r["key"] == key), None)
    return render_template("roadmap.html", r=data, done=done, fit=fit, total=len(ids))


@career_bp.route("/roadmap/<key>/toggle", methods=["POST"])
@login_required
def toggle(key):
    db = get_db()
    row = db.execute("SELECT * FROM learning_roadmaps WHERE user_id = ? AND career_key = ?", (g.user["id"], key)).fetchone()
    if not row:
        return jsonify(error="Open the roadmap first."), 404
    data = request.get_json(silent=True) or {}
    step = str(data.get("step_id", ""))
    ids = [s["id"] for s in json.loads(row["roadmap_json"])["steps"]]
    if step not in ids:
        return jsonify(error="Unknown step."), 400
    done = set(json.loads(row["completed_steps_json"]))
    done.add(step) if data.get("done") else done.discard(step)
    db.execute("UPDATE learning_roadmaps SET completed_steps_json = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
               (json.dumps(sorted(done)), row["id"]))
    db.commit()
    return jsonify(completed=len(done), total=len(ids), percent=round(len(done) / len(ids) * 100))
