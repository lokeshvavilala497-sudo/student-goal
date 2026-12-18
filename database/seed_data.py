"""Sample assessment questions, skill challenges and demo students."""
import json

from werkzeug.security import generate_password_hash

# ---------------------------------------------------------------------------
# Interest questions: 4 per category x 7 categories = 28 (rated 1-5)
# ---------------------------------------------------------------------------
QUESTIONS = {
    "technical": [
        "I enjoy taking apart a gadget or an app to see how it works.",
        "I would like to learn how websites, apps or games are made.",
        "I like making a computer do a job automatically.",
        "I enjoy reading or watching videos about new technology such as AI and robots.",
    ],
    "creative": [
        "I enjoy drawing, designing posters, or editing photos and videos.",
        "I like making up stories, songs or characters.",
        "I enjoy thinking of a new look for a logo, a room or a poster.",
        "I like making things that are unique, even when there is no single right answer.",
    ],
    "analytical": [
        "I enjoy solving puzzles, riddles and number games.",
        "I like finding the pattern in a list of numbers or facts.",
        "I like comparing choices carefully before I decide.",
        "When something goes wrong, I enjoy working out why, step by step.",
    ],
    "communication": [
        "I enjoy explaining a topic to friends until they understand it.",
        "I am comfortable speaking in class or taking part in debates.",
        "I like writing articles, speeches or social media posts.",
        "I like helping people who are confused or worried about something.",
    ],
    "business": [
        "I would enjoy planning a small business, like selling snacks at a school fair.",
        "I like keeping track of money, savings and spending.",
        "I enjoy convincing people to try a new idea or product.",
        "I like organising an event and guiding a team.",
    ],
    "scientific": [
        "I enjoy doing experiments in a science lab.",
        "I am curious about how the human body, plants or animals work.",
        "I often ask 'why' and 'how' about nature and then look for the answer.",
        "I like reading about discoveries in space, medicine or the environment.",
    ],
    "practical": [
        "I like fixing things at home, such as a fan, a cycle or a tap.",
        "I enjoy working with tools, machines or electrical wiring.",
        "I learn best by doing something with my hands, not just reading.",
        "I enjoy growing plants, cooking, or building things.",
    ],
}

# ---------------------------------------------------------------------------
# Practical skill challenges (14 = 2 for each of 7 skills)
# type "mcq"   -> one correct answer
# type "ideas" -> open creative activity, scored on the number of distinct ideas
# ---------------------------------------------------------------------------
CHALLENGES = [
    dict(skill="logical", type="mcq", title="Number pattern", context="2, 6, 12, 20, 30, ?",
         prompt="Which number comes next in the pattern?", options=["40", "42", "44", "36"], correct=1,
         explanation="The gaps grow by 2 each time: +4, +6, +8, +10, so the next gap is +12. 30 + 12 = 42.",
         demonstrates="Pattern recognition"),
    dict(skill="math", type="mcq", title="Shopping discount", context="",
         prompt="A shop gives a 20% discount on a bag priced at Rs. 850. How much do you pay?",
         options=["Rs. 630", "Rs. 700", "Rs. 680", "Rs. 720"], correct=2,
         explanation="20% of 850 is 170. 850 - 170 = 680.", demonstrates="Percentages and everyday maths"),
    dict(skill="creative", type="ideas", title="Many uses", context="",
         prompt="List as many different uses as you can for an empty plastic bottle. Write one idea on each line.",
         options=[], correct=None,
         explanation="There is no single right answer. Scoring counts how many different ideas you wrote (up to 5 earns full points).",
         demonstrates="Idea fluency"),
    dict(skill="problem_solving", type="mcq", title="Two jugs", context="You have a 3-litre jug and a 5-litre jug, and plenty of water.",
         prompt="How can you measure exactly 4 litres?",
         options=["Fill the 3L jug twice and pour both into the 5L jug.",
                  "Fill the 5L jug, pour into the 3L jug until full, empty the 3L jug, pour the remaining 2L into it, refill the 5L jug and top up the 3L jug (it needs 1L). 4L is left in the 5L jug.",
                  "Fill the 5L jug and pour out 1L by guessing.",
                  "It cannot be done with these jugs."], correct=1,
         explanation="Working in small, checked steps lets you reach exactly 4L: 5 - 3 = 2, move the 2 across, refill 5, pour 1 more into the 3L jug, leaving 4.",
         demonstrates="Step-by-step planning"),
    dict(skill="programming", type="mcq", title="Loop tracing", context="total = 0\nfor i in range(1, 5):\n    total = total + i\nprint(total)",
         prompt="What does this program print?", options=["15", "10", "4", "6"], correct=1,
         explanation="range(1, 5) gives 1, 2, 3, 4. Adding them gives 1 + 2 + 3 + 4 = 10.", demonstrates="Tracing loops"),
    dict(skill="communication", type="mcq",
         title="Main idea",
         context="Lakshmi's village library had very few books and very few visitors. She asked each friend to bring one old book and made a reading corner under a tree. Within a month, 40 children were coming every evening. Lakshmi says the library did not need money first; it needed people who cared.",
         prompt="What is the main idea of this passage?",
         options=["A library cannot start without a lot of money.", "A small idea supported by people can make a big difference.",
                  "Children do not like reading in buildings.", "Trees are better than libraries."], correct=1,
         explanation="The passage shows a small, low-cost idea growing because people joined in. Money is not the main point.",
         demonstrates="Reading comprehension"),
    dict(skill="scientific", type="mcq", title="Plant experiment",
         context="Two identical plants get the same amount of water. Plant A sits in sunlight. Plant B sits in a dark cupboard. After a week, Plant B is pale and weak.",
         prompt="What does this experiment show best?",
         options=["Plants do not need water.", "Darkness makes plants grow faster.", "Plants need light to grow healthy.", "Plants prefer cupboards."],
         correct=2, explanation="Only the light was different, so the difference in health is linked to light. That is a fair test.",
         demonstrates="Fair-test reasoning"),

    dict(skill="logical", type="mcq", title="Who is second tallest?",
         context="Ravi is taller than Sai. Sai is taller than Mohan. Kiran is shorter than Mohan.",
         prompt="Who is the second tallest?", options=["Ravi", "Sai", "Mohan", "Kiran"], correct=1,
         explanation="Order from tallest: Ravi, Sai, Mohan, Kiran. The second tallest is Sai.", demonstrates="Logical deduction"),
    dict(skill="math", type="mcq", title="Speed and distance", context="",
         prompt="A train travels 180 km in 3 hours. At the same speed, how far will it go in 5 hours?",
         options=["300 km", "270 km", "360 km", "330 km"], correct=0,
         explanation="Speed = 180 / 3 = 60 km per hour. In 5 hours: 60 x 5 = 300 km.", demonstrates="Ratios and speed"),
    dict(skill="creative", type="ideas", title="Less food waste", context="",
         prompt="Your school canteen throws away food every day. Suggest as many ideas as you can to reduce the waste. Write one idea on each line.",
         options=[], correct=None,
         explanation="Creative problem-solving has many good answers. Scoring counts how many different ideas you wrote (up to 5 earns full points).",
         demonstrates="Idea generation for real problems"),
    dict(skill="problem_solving", type="mcq", title="Fixing a crash",
         context="A phone app crashes only when a user uploads a photo.",
         prompt="What should you do first?",
         options=["Rewrite the whole app.", "Try different photos and look for what is common when it crashes.",
                  "Tell users not to upload photos.", "Restart the phone and hope it works."], correct=1,
         explanation="Good problem-solvers narrow down the cause first by testing and comparing, before changing things.",
         demonstrates="Debugging mindset"),
    dict(skill="programming", type="mcq", title="If and else",
         context="x = 7\nif x % 2 == 0:\n    print(\"A\")\nelif x > 5:\n    print(\"B\")\nelse:\n    print(\"C\")",
         prompt="What does this program print?", options=["C", "A", "Nothing is printed", "B"], correct=3,
         explanation="7 % 2 is 1, so the first test fails. The second test, x > 5, is true, so it prints B.", demonstrates="Conditional logic"),
    dict(skill="communication", type="mcq", title="Polite request", context="",
         prompt="Which message is the clearest and most polite way to ask a teacher for extra time on an assignment?",
         options=["Sir, give me more time. I did not finish.",
                  "I will not submit today.",
                  "Good morning, sir. I was unwell for two days and could not finish my assignment. May I please submit it on Friday?",
                  "Assignment is late, okay?"], correct=2,
         explanation="A good message greets, gives a short reason, and makes one clear, polite request.", demonstrates="Clear written communication"),
    dict(skill="scientific", type="mcq", title="Melting ice",
         context="Ice cubes are put in two glasses: one with room-temperature water and one with hot water. The ice melts faster in the hot water.",
         prompt="What is the best explanation?",
         options=["Hot water carries more heat energy to pass to the ice.", "Ice likes hot water.", "Cold water is heavier.", "Hot water has less water in it."],
         correct=0, explanation="Heat flows from the hotter water to the ice. More heat energy means faster melting.", demonstrates="Cause and effect"),
]

# ---------------------------------------------------------------------------
# Demo students (so the dashboard has something to show on first run)
# ---------------------------------------------------------------------------
DEMO_STUDENTS = [
    dict(email="ravi.demo@disha.ai", password="Demo@1234", name="Ravi Kumar", age=15, class_completed="10th",
         location="Hyderabad, Telangana", subjects=["Mathematics", "Physics", "Computer Science"],
         interests=dict(technical=5, analytical=4, scientific=3, creative=2, communication=2, business=2, practical=3),
         skills=dict(logical="both", math="both", creative="first", problem_solving="both",
                     programming="both", communication="none", scientific="first")),
    dict(email="anitha.demo@disha.ai", password="Demo@1234", name="Anitha Reddy", age=15, class_completed="10th",
         location="Warangal, Telangana", subjects=["Art and Drawing", "English", "Languages (Telugu/Hindi)"],
         interests=dict(creative=5, communication=4, business=3, technical=2, analytical=2, scientific=2, practical=3),
         skills=dict(logical="first", math="first", creative="both", problem_solving="first",
                     programming="none", communication="both", scientific="first")),
]


def seed_all(db, with_demo=True):
    if db.execute("SELECT COUNT(*) FROM assessment_questions").fetchone()[0] == 0:
        _seed_questions(db)
    if db.execute("SELECT COUNT(*) FROM skill_challenges").fetchone()[0] == 0:
        _seed_challenges(db)
    if with_demo:
        for student in DEMO_STUDENTS:
            if not db.execute("SELECT 1 FROM users WHERE email = ?", (student["email"],)).fetchone():
                _seed_demo_student(db, student)
    db.commit()


def _seed_questions(db):
    cats = list(QUESTIONS.keys())
    pos = 0
    for i in range(4):  # interleave categories so neighbouring questions differ
        for cat in cats:
            db.execute("INSERT INTO assessment_questions (category, question_text, position) VALUES (?,?,?)",
                       (cat, QUESTIONS[cat][i], pos))
            pos += 1


def _seed_challenges(db):
    for pos, c in enumerate(CHALLENGES):
        db.execute(
            """INSERT INTO skill_challenges (skill_type, title, context, prompt, challenge_type, options_json,
               correct_index, explanation, skills_demonstrated, position) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (c["skill"], c["title"], c["context"], c["prompt"], c["type"], json.dumps(c["options"]),
             c["correct"], c["explanation"], c["demonstrates"], pos))


def _seed_demo_student(db, s):
    from services.assessment_engine import score_challenge, score_interests
    from services.recommendation_engine import generate_and_store

    cur = db.execute("INSERT INTO users (email, password_hash, role) VALUES (?,?, 'student')",
                     (s["email"], generate_password_hash(s["password"])))
    uid = cur.lastrowid
    db.execute(
        """INSERT INTO student_profiles (user_id, full_name, age, class_completed, location, favourite_subjects)
           VALUES (?,?,?,?,?,?)""",
        (uid, s["name"], s["age"], s["class_completed"], s["location"], "|".join(s["subjects"])))

    questions = db.execute("SELECT id, category FROM assessment_questions ORDER BY position").fetchall()
    seen, answers = {}, {}
    for q in questions:
        n = seen.get(q["category"], 0)
        seen[q["category"]] = n + 1
        answers[q["id"]] = max(1, min(5, s["interests"][q["category"]] + [0, 1, 0, -1][n % 4]))
    scores = score_interests(questions, answers)
    top = ",".join(k for k, _ in sorted(scores.items(), key=lambda kv: -kv[1])[:3])
    db.execute("INSERT INTO assessment_results (user_id, answers_json, scores_json, top_categories) VALUES (?,?,?,?)",
               (uid, json.dumps(answers), json.dumps(scores), top))

    seen_skill = {}
    for ch in db.execute("SELECT * FROM skill_challenges ORDER BY position").fetchall():
        mode = s["skills"][ch["skill_type"]]
        n = seen_skill.get(ch["skill_type"], 0)
        seen_skill[ch["skill_type"]] = n + 1
        good = mode == "both" or (mode == "first" and n == 0)
        if ch["challenge_type"] == "ideas":
            answer = ("reuse as a plant pot\nmake a bird feeder\nbuild a small boat model\nmake a pen stand\nmake a watering can"
                      if good else "plant pot")
        else:
            correct = ch["correct_index"]
            answer = str(correct if good else (correct + 1) % len(json.loads(ch["options_json"])))
        result = score_challenge(ch, answer)
        db.execute("""INSERT INTO challenge_results (user_id, challenge_id, answer, score, is_correct)
                      VALUES (?,?,?,?,?)""", (uid, ch["id"], answer, result["score"], int(result["is_correct"])))
    generate_and_store(db, uid)
