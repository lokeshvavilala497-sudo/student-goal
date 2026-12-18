"""Student dashboard and parent/teacher sharing controls."""
import json
import secrets
from datetime import datetime, timedelta, timezone

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from database.db import get_db
from routes.auth import login_required
from services.assessment_engine import INTEREST_CATEGORIES, features_from, get_snapshot, strengths_and_growth
from services.career_data import CAREER_INDEX
from services.recommendation_engine import category_overview, load_recommendations, rank_all
from services.roadmap_generator import build_learning_plan

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def progress_rows(db, uid):
    out = []
    for r in db.execute("SELECT * FROM learning_roadmaps WHERE user_id = ? ORDER BY updated_at DESC", (uid,)).fetchall():
        career = CAREER_INDEX.get(r["career_key"])
        if not career:
            continue
        total = len(json.loads(r["roadmap_json"]).get("steps", []))
        done = len(json.loads(r["completed_steps_json"]))
        out.append({"key": career["key"], "name": career["name"], "done": done, "total": total,
                    "percent": round(done / total * 100) if total else 0})
    return out


@dashboard_bp.route("/")
@login_required
def dashboard():
    db = get_db()
    uid = g.user["id"]
    snap = get_snapshot(db, uid)
    recs = load_recommendations(db, uid)
    ranked = rank_all(features_from(snap)) if (snap["interests"] or snap["skills"]) else []
    overview = category_overview(ranked)
    strengths, growth = strengths_and_growth(snap["interests"], snap["skills"])
    progress = progress_rows(db, uid)
    journey = [
        {"label": "Interest test", "done": bool(snap["interests"]), "url": url_for("assessment.index"), "cta": "Take the test"},
        {"label": "Skill challenges", "done": bool(snap["skills"]), "url": url_for("challenges.index"), "cta": "Try the challenges"},
        {"label": "Explore a career", "done": any(p["done"] for p in progress), "url": url_for("career.careers"), "cta": "See careers"},
    ]
    charts = {
        "interests": {"labels": [INTEREST_CATEGORIES[k]["label"] for k in INTEREST_CATEGORIES],
                      "values": [(snap["interests"] or {}).get(k, 0) for k in INTEREST_CATEGORIES]} if snap["interests"] else None,
        "skills": {"labels": [v["label"] for v in snap["skills"].values()], "values": [v["score"] for v in snap["skills"].values()]} if snap["skills"] else None,
        "areas": {"labels": list(overview.keys()), "values": list(overview.values())} if overview else None,
    }
    expires = g.user["share_expires_at"]
    share_active = bool(g.user["share_enabled"] and g.user["share_code"] and expires and expires > datetime.now(timezone.utc).isoformat())
    return render_template("dashboard.html", snap=snap, recs=recs[:5], strengths=strengths, growth=growth, progress=progress,
                           journey=journey, charts=charts, plan=build_learning_plan(snap["skills"], recs),
                           subjects=snap["subjects"], share_active=share_active,
                           interest_meta=INTEREST_CATEGORIES,
                           top_interests=sorted((snap["interests"] or {}).items(), key=lambda kv: -kv[1])[:3])


@dashboard_bp.route("/share", methods=["POST"])
@login_required
def share():
    db = get_db()
    if request.form.get("action") == "enable":
        code = "".join(secrets.choice(_ALPHABET) for _ in range(8))
        expires = (datetime.now(timezone.utc) + timedelta(days=current_app.config["SHARE_CODE_DAYS"])).isoformat()
        db.execute("UPDATE student_profiles SET share_code = ?, share_enabled = 1, share_expires_at = ? WHERE user_id = ?",
                   (code, expires, g.user["id"]))
        flash("Share code created. It stops working after 7 days or when you turn sharing off.", "success")
    else:
        db.execute("UPDATE student_profiles SET share_code = NULL, share_enabled = 0, share_expires_at = NULL WHERE user_id = ?", (g.user["id"],))
        flash("Sharing is turned off. The old code no longer works.", "info")
    db.commit()
    return redirect(url_for("dashboard.dashboard") + "#share")
