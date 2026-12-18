"""Scoring for the interest assessment and practical skill challenges.

Everything here is transparent arithmetic - no hidden "AI". Results describe
what a student showed in a short activity; they do not measure intelligence
or predict future success.
"""
import json
import re

INTEREST_CATEGORIES = {
    "technical":     {"label": "Technical",     "icon": "bi-cpu",          "color": "#1F5BD6",
                      "blurb": "You like computers, gadgets and how technology works."},
    "creative":      {"label": "Creative",      "icon": "bi-palette",      "color": "#7C5CE6",
                      "blurb": "You like design, art, stories and fresh ideas."},
    "analytical":    {"label": "Analytical",    "icon": "bi-graph-up",     "color": "#0E8F8F",
                      "blurb": "You like puzzles, patterns and careful thinking."},
    "communication": {"label": "Communication", "icon": "bi-chat-dots",    "color": "#E0802D",
                      "blurb": "You like explaining, writing, speaking and helping people."},
    "business":      {"label": "Business",      "icon": "bi-briefcase",    "color": "#B58105",
                      "blurb": "You like planning, money, selling ideas and leading teams."},
    "scientific":    {"label": "Scientific",    "icon": "bi-binoculars",   "color": "#2E9E5B",
                      "blurb": "You like experiments and asking why things happen."},
    "practical":     {"label": "Hands-on",      "icon": "bi-tools",        "color": "#C2493D",
                      "blurb": "You like building, fixing and learning by doing."},
}

SKILLS = {
    "logical":         {"label": "Logical thinking",   "icon": "bi-puzzle"},
    "math":            {"label": "Maths",              "icon": "bi-calculator"},
    "creative":        {"label": "Creative thinking",  "icon": "bi-lightbulb"},
    "problem_solving": {"label": "Problem solving",    "icon": "bi-bullseye"},
    "programming":     {"label": "Programming logic",  "icon": "bi-code-slash"},
    "communication":   {"label": "Communication",      "icon": "bi-chat-quote"},
    "scientific":      {"label": "Scientific reasoning", "icon": "bi-eyedropper"},
}

SKILL_TIPS = {
    "logical": "Try one logic puzzle or Sudoku for 10 minutes a day.",
    "math": "Solve 5 word problems a day. Khan Academy has free levels from basic to advanced.",
    "creative": "Keep a notebook and write 5 ideas a day for any everyday problem.",
    "problem_solving": "Break a big problem into small steps and write the steps down before you start.",
    "programming": "Try Scratch or beginner Python (Code.org, CS50). Trace small programs by hand.",
    "communication": "Read a short article daily and summarise it in 3 sentences, aloud or in writing.",
    "scientific": "In every experiment ask: what changed, and what stayed the same?",
}

SUBJECTS = ["Mathematics", "Physics", "Chemistry", "Biology", "Computer Science", "English",
            "Languages (Telugu/Hindi)", "Social Studies", "Art and Drawing", "Commerce and Economics"]

CLASS_OPTIONS = ["10th", "Intermediate 1st year", "12th / Intermediate 2nd year", "Other"]

LIKERT = [(1, "Not at all"), (2, "A little"), (3, "Somewhat"), (4, "Quite a lot"), (5, "Very much")]


# ---------------------------------------------------------------- interests
def score_interests(questions, answers):
    """questions: rows with id/category. answers: {question_id: 1..5}. Returns {category: 0..100}."""
    totals = {c: [0, 0] for c in INTEREST_CATEGORIES}
    for q in questions:
        totals[q["category"]][0] += answers[q["id"]]
        totals[q["category"]][1] += 1
    scores = {}
    for cat, (total, count) in totals.items():
        mean = total / count if count else 1
        scores[cat] = round((mean - 1) / 4 * 100)
    return scores


def interest_level(pct):
    return "High" if pct >= 70 else "Medium" if pct >= 45 else "Low"


def skill_level(pct):
    return "Strong" if pct >= 75 else "Developing" if pct >= 40 else "Emerging"


def top_interests(scores, n=3):
    return sorted(scores.items(), key=lambda kv: -kv[1])[:n]


# --------------------------------------------------------------- challenges
_BULLET = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s*")


def parse_ideas(text):
    """Split free text into distinct ideas (one per line or separated by ;)."""
    seen, ideas = set(), []
    for raw in re.split(r"[\n;]+", text or ""):
        item = _BULLET.sub("", raw).strip()
        key = item.lower()
        if len(item) >= 4 and any(ch.isalpha() for ch in item) and key not in seen:
            seen.add(key)
            ideas.append(item[:120])
    return ideas[:10]


def score_challenge(ch, answer):
    """Return {'score': 0..1, 'is_correct': bool, 'feedback': str} for one challenge row."""
    if ch["challenge_type"] == "ideas":
        n = len(parse_ideas(answer))
        score = min(n, 5) / 5
        if n == 0:
            feedback = "No ideas were written this time. Even one rough idea is a good start."
        elif n < 3:
            feedback = f"You wrote {n} idea{'s' if n != 1 else ''}. Try pushing for 5 different ones next time."
        else:
            feedback = f"Nice! You wrote {n} different ideas."
        return {"score": score, "is_correct": n >= 3, "feedback": feedback}
    try:
        picked = int(answer)
    except (TypeError, ValueError):
        picked = -1
    ok = picked == ch["correct_index"]
    return {"score": 1.0 if ok else 0.0, "is_correct": ok, "feedback": ch["explanation"]}


def summarize_skills(challenges, results):
    """challenges: rows; results: {challenge_id: row}. Returns {skill: {...}} or None if nothing attempted."""
    if not results:
        return None
    buckets = {}
    for ch in challenges:
        res = results.get(ch["id"])
        if res is None:
            continue
        b = buckets.setdefault(ch["skill_type"], {"scores": [], "right": 0, "demonstrated": []})
        b["scores"].append(res["score"])
        b["right"] += 1 if res["is_correct"] else 0
        if res["score"] >= 0.6 and ch["skills_demonstrated"]:
            b["demonstrated"].append(ch["skills_demonstrated"])
    out = {}
    for skill, b in buckets.items():
        pct = round(sum(b["scores"]) / len(b["scores"]) * 100)
        out[skill] = {"label": SKILLS[skill]["label"], "icon": SKILLS[skill]["icon"], "score": pct,
                      "level": skill_level(pct), "right": b["right"], "total": len(b["scores"]),
                      "demonstrated": b["demonstrated"]}
    return out


def strengths_and_growth(interests, skills):
    strengths, growth = [], []
    if skills:
        for k, v in sorted(skills.items(), key=lambda kv: -kv[1]["score"]):
            if v["score"] >= 75 and len(strengths) < 3:
                strengths.append({"title": v["label"], "detail": f"{v['level']} in your challenges ({v['score']}%)."})
        for k, v in sorted(skills.items(), key=lambda kv: kv[1]["score"]):
            if v["score"] < 60 and len(growth) < 3:
                growth.append({"title": v["label"], "detail": SKILL_TIPS[k]})
    if interests:
        for k, v in top_interests(interests, 2):
            if v >= 60 and len(strengths) < 5:
                strengths.append({"title": f"{INTEREST_CATEGORIES[k]['label']} interest",
                                  "detail": f"{v}% - {INTEREST_CATEGORIES[k]['blurb']}"})
    return strengths, growth


# ----------------------------------------------------------------- snapshot
def get_snapshot(db, user_id):
    """Collect everything we know about a student into one dict."""
    profile = db.execute("SELECT * FROM student_profiles WHERE user_id = ?", (user_id,)).fetchone()
    latest = db.execute("SELECT * FROM assessment_results WHERE user_id = ? ORDER BY id DESC LIMIT 1",
                        (user_id,)).fetchone()
    interests = json.loads(latest["scores_json"]) if latest else None
    challenges = db.execute("SELECT * FROM skill_challenges ORDER BY position").fetchall()
    rows = db.execute("SELECT * FROM challenge_results WHERE user_id = ?", (user_id,)).fetchall()
    results = {r["challenge_id"]: r for r in rows}
    skills = summarize_skills(challenges, results)
    subjects = [s for s in (profile["favourite_subjects"] if profile else "").split("|") if s]
    return {"profile": profile, "interests": interests, "skills": skills, "subjects": subjects,
            "assessment": latest, "challenges": challenges, "results": results}


def features_from(snapshot):
    """The feature dictionary handed to a recommender (rule-based now, ML later)."""
    return {
        "interests": snapshot["interests"] or {},
        "skills": {k: v["score"] for k, v in (snapshot["skills"] or {}).items()},
        "subjects": snapshot["subjects"],
    }
