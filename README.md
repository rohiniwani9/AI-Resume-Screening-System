# ResumeScreen AI

An AI-powered resume screening system that automatically analyzes, scores, and ranks candidates against a job description using NLP techniques.

---

## Features

- **Single & Bulk Screening** — Upload 1 to 50 resumes at once (PDF or DOCX)
- **NLP-based Analysis** — Extracts name, email, location, education, and certifications automatically
- **Skill Matching** — Fuzzy matching with synonym support for 50+ skills (e.g. ReactJS = React.js = React)
- **TF-IDF Scoring** — Cosine similarity between resume and job description
- **Weighted Scoring** — Skills 50% | JD Relevance 30% | Education 20%
- **Candidate Ranking** — Bulk results sorted by score with rank assigned
- **Hire/Reject Decision** — Highly Suitable / Moderately Suitable / Not Suitable
- **Screening History** — All results stored and searchable with full detail view
- **Resume Download** — Download original uploaded resume from the history

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI |
| NLP | NLTK, rapidfuzz, TF-IDF (custom) |
| File Parsing | pypdf, python-docx |
| Database | MySQL, SQLAlchemy ORM |
| Frontend | HTML, CSS, Vanilla JavaScript |
| Async | asyncio, ThreadPoolExecutor |

---

## How It Works

1. Enter a job title, job description, and required skills
2. Upload one or more resumes (PDF/DOCX)
3. The system extracts text and runs the NLP pipeline:
   - Matches required skills using fuzzy matching + synonym map
   - Computes TF-IDF cosine similarity with the job description
   - Detects education level and certifications
4. A weighted score (0–100) is calculated and a hire/reject decision is made
5. Results are displayed ranked by score and saved to history

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/screen` | Screen a single resume |
| POST | `/api/screen/bulk` | Screen up to 50 resumes |
| GET | `/api/results` | Get screening history |
| GET | `/api/results/{id}` | Get single result detail |
| GET | `/api/results/{id}/download` | Download original resume |
| DELETE | `/api/results/{id}` | Delete a result |
