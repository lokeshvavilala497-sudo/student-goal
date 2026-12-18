"""Builds a personalised roadmap for a career and a short learning plan for the dashboard."""
from .assessment_engine import SKILL_TIPS, SKILLS, skill_level
from .career_data import CAREER_INDEX


def build_roadmap(career, skills):
    """career: entry from CAREERS. skills: {skill: {...score...}} or None."""
    focus = []
    for sk, weight in sorted(career["skills"].items(), key=lambda kv: -kv[1]):
        if weight >= 1.5:
            score = skills[sk]["score"] if skills and sk in skills else None
            focus.append({"key": sk, "label": SKILLS[sk]["label"], "score": score,
                          "level": skill_level(score) if score is not None else None})

    steps = [
        {"id": "explore-1", "phase": "Explore",
         "text": f"Read about what a {career['name']} does and watch a short 'day in the life' video."},
        {"id": "explore-2", "phase": "Explore",
         "text": "Talk to a teacher, family member or senior student who knows this field. Ask what they enjoy and what is hard."},
        {"id": "explore-3", "phase": "Explore",
         "text": f"Check the eligibility for: {career['courses'][0]}. Confirm it on the official website for your state or institution."},
    ]
    for i, project in enumerate(career["projects"], 1):
        steps.append({"id": f"build-{i}", "phase": "Build", "text": f"Try this beginner project: {project}."})
    added = 0
    for f in focus:
        if added < 2 and (f["score"] is None or f["score"] < 60):
            steps.append({"id": f"skill-{f['key']}", "phase": "Strengthen",
                          "text": f"Practise {f['label'].lower()}. {SKILL_TIPS[f['key']]}"})
            added += 1
    steps.append({"id": "plan-1", "phase": "Plan",
                  "text": "Write down 2 courses or pathways you would consider after 10th and what each one requires."})
    steps.append({"id": "plan-2", "phase": "Plan",
                  "text": "Share this roadmap with a parent or teacher and ask what they think."})

    return {"key": career["key"], "name": career["name"], "category": career["category"],
            "summary": career["summary"], "qualifications": career["qualifications"],
            "courses": career["courses"], "skills_needed": career["skills_needed"],
            "focus_skills": focus, "resources": career["resources"], "projects": career["projects"],
            "jobs": career["jobs"], "eligibility": career["eligibility"], "steps": steps}


def build_learning_plan(skills, recs, limit=4):
    """Pick the skills most worth practising for the student's top suggestions."""
    if not skills or not recs:
        return []
    needed = {}
    for r in recs[:5]:
        career = CAREER_INDEX.get(r["key"])
        if not career:
            continue
        for sk, w in career["skills"].items():
            if w >= 1.5 and sk in skills:
                needed.setdefault(sk, []).append(career["name"])
    plan = []
    for sk in sorted(needed, key=lambda s: (skills[s]["score"], -len(needed[s]))):
        if skills[sk]["score"] < 75:
            plan.append({"title": f"Strengthen {SKILLS[sk]['label'].lower()}", "detail": SKILL_TIPS[sk],
                         "helps": ", ".join(needed[sk][:3])})
    return plan[:limit]
