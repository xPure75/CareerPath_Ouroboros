# CareerPath

## Overview

Career Trends Analyzer is a data analytics project developed for CareerPath Solutions, a career development platform dedicated to helping job seekers make informed career decisions. The application analyzes job posting data to identify the most in-demand skills, tools, and technologies across different career fields.

By transforming raw job descriptions into meaningful insights, the system helps users understand current hiring trends, compare career paths, and identify valuable skills to develop for future opportunities.

## Project Purpose

The purpose of this project is to provide a data-driven view of the job market through text analysis and visualization of job postings. The application supports career planning by highlighting:

Frequently requested technical and professional skills
Popular tools and technologies used in various industries
Differences in skill requirements between job roles
Emerging trends in employment markets

The project aligns with CareerPath Solutions' mission of empowering professionals through accessible career intelligence and informed decision-making.

## Dataset Setup

This project uses the **LinkedIn Job Postings (2023–2024)** dataset from Kaggle.

- **Source:** [Kaggle — `arshkon/linkedin-job-postings`](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings)
- **License:** CC BY-SA 4.0
- **Size:** 123,849 postings (31 columns, ~517 MB)
- **Download date:** 2026-11-11

1. Download the dataset from Kaggle using the link above.
2. Unzip `postings.csv`, rename it, and save it to:
   ```text
   data/raw/linkedin_job_postings_2023-2024.csv
   ```
## Running the web app

The site has two parts: a FastAPI server in `api/` and a React front end in
`web/`. The server reads the summary files in `data/app/` (built by
`src/build_app_data.py`). Until those exist, use the sample data in
`tests/fixtures/app/`.

You need Python 3.11+ and Node.js 20+.

```bash
pip install fastapi uvicorn httpx pytest
cd web && npm install && cd ..
```

**One address (what users see).** Build the front end, then start the server.
It serves the site at http://localhost:8000 and the API under `/api`.

```bash
cd web && npm run build && cd ..
uvicorn api.main:app --reload                                       # reads data/app/
CAREERPATH_DATA_DIR=tests/fixtures/app uvicorn api.main:app --reload  # sample data
```

On Windows PowerShell, set the variable first: `$env:CAREERPATH_DATA_DIR = "tests/fixtures/app"`.

**While working on the pages.** Keep the server running and start the front
end's dev server in a second terminal. It reloads on save at
http://localhost:5173 and forwards `/api` to the server.

```bash
cd web
npm run dev        # every endpoint from the API
npm run dev:mock   # /api/skill-gap and /api/compare from web/mocks/ until they are merged
```

**API.** The response shapes are in `api/models.py`, with a sample of each in
`web/mocks/`. Interactive docs are at http://localhost:8000/docs.

| Endpoint | Ticket | Example |
|---|---|---|
| `GET /api/roles` | CP-71 | |
| `GET /api/skills` | CP-71 | |
| `GET /api/top-skills` | CP-22 | `?role=Data Analyst&n=10` |
| `GET /api/skill-gap` | CP-32 | `?skills=SQL&skills=Python` |
| `GET /api/compare` | CP-92 | `?role_a=Data Analyst&role_b=Data Engineer` |

**Tests.** `python -m pytest` runs the pipeline and endpoint tests.

### Folder layout

```text
api/            FastAPI server: main.py (routes), data.py (loads data/app/), models.py (API contract)
web/            React front end (Vite): src/pages/, src/components/, mocks/
src/            Data pipeline and feature logic (top_skills.py, extract_skills.py, ...)
data/app/       Small summary files the site reads (CP-88)
tests/          pytest tests; tests/fixtures/app/ is sample app data
```
