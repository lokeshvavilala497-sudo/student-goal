# DISHA AI - Discover Your Skills. Explore Your Future.

A Flask + SQLite web app that helps students after 10th class find their interests, try practical skill
challenges, and explore careers and study pathways (Intermediate MPC/BiPC/MEC/CEC, Polytechnic, ITI, vocational).

## Install and run (VS Code + Windows PowerShell)

1. Install Python 3.10 or newer from python.org (tick "Add Python to PATH"). Open the `disha-ai` folder in VS Code.
2. Open the terminal (Ctrl + `) and run:

```powershell
python -m venv venv
# If PowerShell blocks activation, run this once, then retry:
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

3. Open http://127.0.0.1:5000 in your browser. The database (`database/disha.db`) is created automatically on first run,
   with 28 interest questions, 14 skill challenges and two demo students.
4. An internet connection is needed in the browser for Bootstrap, Chart.js and Google Fonts (loaded from CDNs).

## Sample logins (password for both: `Demo@1234`)

| Student | Email | Profile |
|---|---|---|
| Ravi Kumar | ravi.demo@disha.ai | technical and analytical |
| Anitha Reddy | anitha.demo@disha.ai | creative and communication |

Or click "Start your journey" and register your own account.

## Test checklist (3 minutes)

1. Log in as Ravi and open Dashboard, Careers, and a Roadmap. Tick steps and watch progress change.
2. Log in as Anitha. The recommendations are different from Ravi's.
3. Register a new student. Take the Interest test (28 questions, 4 pages), then the Skill challenges (14).
4. Check Dashboard: charts, strengths, learning plan. Retake the test and see recommendations update.
5. Dashboard -> "Create a share code". Log out, open Parents and teachers, enter the code. Only first name and
   summary appear. Turn sharing off and the code stops working.

## Project structure

- `app.py` app factory, CSRF protection, error pages. `config.py` settings. `database/` schema and seed data.
- `routes/` auth, assessment, challenges, career (+ roadmap), dashboard, guardian (parent/teacher view).
- `services/` `assessment_engine.py` (scoring), `recommendation_engine.py` (rule-based; `MLRecommender` is the
  place to plug in a trained model later), `roadmap_generator.py`, `career_data.py` (21 careers/pathways).
- `templates/` and `static/` the interface.

## How recommendations work

Fit = 50% interest match + 35% challenge results + 15% favourite subjects, compared with the weights stored for each
career in `services/career_data.py`. It is a transparent rule-based method, not a prediction of success. To improve it,
edit the weights, or train a model and return the same result format from a new `MLRecommender`
(set `DISHA_RECOMMENDER=ml`; it falls back to rules until a model exists).

## Security notes

Passwords are hashed (Werkzeug). All POST requests need a CSRF token. Pages are login-protected. Login attempts
and share-code guesses are rate limited. Parent/teacher access uses a student-created code that expires in 7 days and
can be switched off. For real deployment: set `DISHA_SECRET_KEY`, `DISHA_DEBUG=0`, `DISHA_HTTPS=1`, use HTTPS and a
production server (for example waitress on Windows), move rate limits to a shared store, and review privacy law for minors.

## Troubleshooting

- `python` not found: reinstall Python with "Add to PATH", or use `py -m venv venv`.
- Activation blocked: run the `Set-ExecutionPolicy` line above.
- `ModuleNotFoundError: flask`: activate the venv first, then `pip install -r requirements.txt`.
- Page has no styles or charts: check your internet connection (CDN files).
- "Request not accepted" (400): the session expired. Refresh the page and try again.
- Port 5000 busy: change `port=5000` at the bottom of `app.py`.
- Start fresh: stop the server and run `flask --app app reset-db`, or delete `database/disha.db`.
