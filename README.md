# Learn2Earn: AI-Powered Learning & Internship Recommendation Platform

> **"Learn it. Prove it. Earn it."**

**Team Vertex** &mdash; Abhay Gupta, Harsh Dwivedi, Harshita Gupta, Mani Kumar Modi  
**Theme:** UN SDG 4 &mdash; Quality Education | **Domain:** Data Science &amp; Data Analytics

---

## Key Features

1. **Authentication & One-Click Demo**: Registration, login, logout (`Flask-Login`), `Werkzeug` password hashing, CSRF protection, and a one-click **Try Demo Account** button (`demo@learn2earn.com` / `demo123`).
2. **Student Profile & Completeness Ring**: Editable academic profile, animated skill tags with autocomplete & proficiency, and an animated circular SVG completeness ring.
3. **Drag-and-Drop PDF / Notes Quiz Generator**: Validates `.pdf` (max 10 MB), extracts text via `pdfplumber` / `PyPDF2`, shows a multi-step animated loader, and generates 5&ndash;15 MCQs with explanations & hints via Google Gemini (`GEMINI_API_KEY`) or built-in TF-IDF NLP fallback.
4. **Interactive Quiz UI & Flashcard Mode**: One question at a time, countdown timer ring, keyboard shortcuts (`1-4` + `Enter`), instant feedback (green/red flash + shake), **Hint** & **50/50** lifelines, confetti on `>=70%` / badge unlocks, and **3D Flashcard Mode**.
5. **Gamified Progress Dashboard**: Animated count-up KPIs, XP & Level bar (`Level 4 - Model Builder`), Daily Goal progress ring, **12-week GitHub-style study activity heatmap**, unlockable **Badge Shelf**, and 3 interactive Chart.js charts (Score Trend, Topic Accuracy Radar/Bar, Skill Proficiency Doughnut).
6. **Internship Engine & Signature What-If Simulator**: 28 seeded Data Science / Analytics internships ranked via `scikit-learn` TF-IDF + cosine similarity blended with quiz mastery, live no-reload filtering/sorting, bookmarking, and the **What-If Simulator** showing real-time match % boosts as you toggle skills to learn.
7. **Skill Gap Roadmap & AI Career Mentor**: Missing skills ranked by how many internships they unlock, free curated courses (YouTube, freeCodeCamp, Coursera, NPTEL, Kaggle Learn), a checkable Beginner &rarr; Intermediate &rarr; Job-ready timeline, 1-click skill practice quiz, and a floating **AI Mentor Chat Widget** on every page.
8. **Polish & Accessibility**: Dark/Light theme toggle (saved in `localStorage`), button ripples, toast notifications, skeleton loaders, AOS scroll animations, Typed.js hero, and a **Guided Demo Tour** button in the navbar.

---

## Local Setup Instructions

### 1. Create MySQL Database & Schema
Ensure MySQL 8.0+ is running locally, then run `schema.sql`:
```bash
mysql -u root -p < schema.sql
```

### 2. Create Virtual Environment & Install Dependencies
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Configure `.env`
Copy `.env.example` to `.env` and fill in your MySQL credentials (`MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE=learn2earn`):
```bash
cp .env.example .env
```

### Demo Mode Without an API Key
If `GEMINI_API_KEY` is left blank in `.env`, Learn2Earn automatically enters **Demo Mode without API key**:
- Quiz generation uses the built-in TF-IDF + NLP question & distractor engine (`app/services/quiz_generator.py`).
- The floating **AI Mentor** uses context-aware smart responses grounded in your actual weak quiz topics and missing internship skills (`app/services/mentor.py`).

### 4. Seed the Database
```bash
python seed.py --reset
```
Seeds 22 skills, 28 internships, 31 free resources, 8 badges, and the demo student (`demo@learn2earn.com` / `demo123`) with ~3 weeks of quiz history, heatmap activity, XP, and saved internships.

### 5. Run the Application
```bash
python run.py
```
Open `http://127.0.0.1:5000` in your browser.

---

## Troubleshooting

- **MySQL Access Denied (`ERROR 1045`)**: Verify `MYSQL_USER` and `MYSQL_PASSWORD` in `.env` and confirm the `MySQL80` service is running.
- **Schema mismatch after pulling updates**: Re-run `python seed.py --reset` (or apply `schema.sql`) so new tables (`badges`, `user_badges`, `activity_log`, `saved_internships`, `roadmap_progress`) are created.
- **PDF upload yields empty text**: Ensure the PDF contains selectable text (not scanned images) and is under 10 MB, or paste notes directly into the *Paste Study Notes* tab.
