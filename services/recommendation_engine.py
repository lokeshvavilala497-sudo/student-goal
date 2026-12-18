"""Career recommendation engine.

Today this is a transparent, rule-based scorer (no hidden "AI"):

    fit = 50% interest match + 35% skill-challenge match + 15% favourite-subject match

Weights are re-balanced when a part is missing (for example, before the student
has tried the challenges). Scores describe how well a path fits the answers
given so far. They are not predictions of success.

To add a trained model later, subclass BaseRecommender (see MLRecommender),
return the same list of dicts from recommend(), and set DISHA_RECOMMENDER=ml.
"""
import json
import logging

from .assessment_engine import INTEREST_CATEGORIES, SKILLS, features_from, get_snapshot, skill_level
from .career_data import CAREER_INDEX, CAREERS

log = logging.getLogger(__name__)

W_INTEREST, W_SKILL, W_SUBJECT = 0.50, 0.35, 0.15


def tier_for(score):
    return "Strong match" if score >= 70 else "Good match" if score >= 55 else "Worth exploring"


def _clamp(x):
    return max(0.0, min(1.0, x))


def _weighted(weights, values):
    total = sum(weights.values())
    return sum(w * values.get(k, 0) for k, w in weights.items()) / total if total else 0


class BaseRecommender:
    name = "base"

    def recommend(self, features):
        """features = {'interests': {cat: 0-100}, 'skills': {skill: 0-100}, 'subjects': [..]}.
        Return a list of dicts (key, name, category, pathway, score, tier, reasons, growth), best first."""
        raise NotImplementedError


class RuleBasedRecommender(BaseRecommender):
    name = "rules-v1"

    def recommend(self, features):
        interests = features.get("interests") or {}
        skills = features.get("skills") or {}
        subjects = {s.lower() for s in features.get("subjects") or []}

        # Blend each interest with how it compares to the student's own average,
        # so a student who rates everything "5" still gets a useful ranking.
        i_abs = {k: v / 100 for k, v in interests.items()}
        mean = sum(i_abs.values()) / len(i_abs) if i_abs else 0
        i_adj = {k: _clamp(0.6 * v + 0.4 * (0.5 + (v - mean) * 1.5)) for k, v in i_abs.items()}
        s_frac = {k: v / 100 for k, v in skills.items()}

        ranked = []
        for career in CAREERS:
            parts = []
            if interests:
                parts.append((W_INTEREST, _weighted(career["interests"], i_adj)))
            if skills:
                parts.append((W_SKILL, _weighted(career["skills"], s_frac)))
            if subjects:
                wanted = {s.lower() for s in career["subjects"]}
                need = max(1, min(2, len(wanted)))
                parts.append((W_SUBJECT, min(1.0, len(subjects & wanted) / need)))
            if not parts:
                continue
            raw = sum(w * v for w, v in parts) / sum(w for w, _ in parts)
            score = round(raw * 100)
            ranked.append({
                "key": career["key"], "name": career["name"], "category": career["category"],
                "pathway": career["pathway"], "score": score, "tier": tier_for(score),
                "reasons": self._reasons(career, interests, skills, subjects),
                "growth": self._growth(career, skills),
            })
        ranked.sort(key=lambda r: -r["score"])
        return ranked

    @staticmethod
    def _reasons(career, interests, skills, subjects):
        reasons = []
        if interests:
            top = sorted(career["interests"].items(), key=lambda kv: -(kv[1] * interests.get(kv[0], 0)))[:2]
            for cat, _w in top:
                pct = interests.get(cat, 0)
                if pct >= 50:
                    reasons.append(f"Your {INTEREST_CATEGORIES[cat]['label'].lower()} interest scored {pct}%, and this path uses it a lot.")
        if skills:
            top = sorted(career["skills"].items(), key=lambda kv: -(kv[1] * skills.get(kv[0], 0)))[:2]
            for sk, _w in top:
                pct = skills.get(sk)
                if pct is not None and pct >= 50:
                    reasons.append(f"{SKILLS[sk]['label']} is a key skill here, and you showed {skill_level(pct).lower()} results ({pct}%) in the challenges.")
        overlap = [s for s in career["subjects"] if s.lower() in subjects]
        if overlap:
            reasons.append(f"You like {' and '.join(overlap)}, which this path builds on.")
        if not reasons:
            reasons.append("This is a broader option worth exploring. Your current answers show only a partial match.")
        if not skills:
            reasons.append("Try the skill challenges to make this suggestion more accurate.")
        return reasons

    @staticmethod
    def _growth(career, skills):
        out = []
        for sk, w in sorted(career["skills"].items(), key=lambda kv: -kv[1]):
            if w >= 1.5 and skills and skills.get(sk, 0) < 50:
                out.append(f"Practise {SKILLS[sk]['label'].lower()}. It matters a lot in this path.")
        return out[:2]


class MLRecommender(BaseRecommender):
    """Placeholder for a future trained model (for example scikit-learn).

    Suggested steps: collect consented, anonymised outcomes; build a feature vector from
    features['interests'] and features['skills']; train and save a model; load it here and
    return results in the same format as RuleBasedRecommender. Until a model exists, the
    factory below falls back to the rule-based engine.
    """
    name = "ml-placeholder"

    def recommend(self, features):
        raise NotImplementedError("No trained model is installed yet.")


def get_recommender(kind="rules"):
    if kind == "ml":
        try:
            rec = MLRecommender()
            rec.recommend({})  # raises until a model exists
            return rec
        except NotImplementedError:
            log.warning("ML recommender requested but no model is installed; using rule-based engine.")
    return RuleBasedRecommender()


def rank_all(features, kind="rules"):
    return get_recommender(kind).recommend(features)


def pick_top(ranked, max_careers=6, max_pathways=3, per_category=3):
    """Choose a varied shortlist: never more than `per_category` careers from one area."""
    careers, pathways, counts = [], [], {}
    for r in ranked:
        if r["pathway"]:
            if len(pathways) < max_pathways:
                pathways.append(r)
        elif len(careers) < max_careers and counts.get(r["category"], 0) < per_category:
            careers.append(r)
            counts[r["category"]] = counts.get(r["category"], 0) + 1
    return careers + pathways


def category_overview(ranked):
    """Average of the top 3 fits in each area, for the dashboard chart."""
    groups = {}
    for r in ranked:
        groups.setdefault(r["category"], []).append(r["score"])
    return {cat: round(sum(sorted(v, reverse=True)[:3]) / len(sorted(v, reverse=True)[:3])) for cat, v in groups.items()}


def generate_and_store(db, user_id, kind="rules"):
    snap = get_snapshot(db, user_id)
    if not snap["interests"] and not snap["skills"]:
        return []
    picks = pick_top(rank_all(features_from(snap), kind))
    db.execute("DELETE FROM career_recommendations WHERE user_id = ?", (user_id,))
    for i, r in enumerate(picks, 1):
        db.execute(
            """INSERT INTO career_recommendations (user_id, career_key, category, match_score, reasons_json, rank_order)
               VALUES (?,?,?,?,?,?)""",
            (user_id, r["key"], r["category"], r["score"],
             json.dumps({"reasons": r["reasons"], "growth": r["growth"], "tier": r["tier"]}), i))
    db.commit()
    return picks


def load_recommendations(db, user_id):
    rows = db.execute("SELECT * FROM career_recommendations WHERE user_id = ? ORDER BY rank_order", (user_id,)).fetchall()
    out = []
    for row in rows:
        career = CAREER_INDEX.get(row["career_key"])
        if not career:
            continue
        extra = json.loads(row["reasons_json"] or "{}")
        out.append({"key": career["key"], "name": career["name"], "category": career["category"],
                    "icon": career["icon"], "summary": career["summary"], "pathway": career["pathway"],
                    "score": round(row["match_score"]), "tier": extra.get("tier", tier_for(row["match_score"])),
                    "reasons": extra.get("reasons", []), "growth": extra.get("growth", [])})
    return out
