# B2B Lead Agent

Python-based B2B lead collection and competitor analysis system (FastAPI, SQLAlchemy, SQLite, BeautifulSoup).

## Architecture

```
app/
  core/           # Settings (pydantic-settings)
  db/             # SQLite engine, SessionLocal, get_db dependency
  models/         # SQLAlchemy ORM: Lead, Competitor, AnalysisReport
  schemas/        # Pydantic v2 schemas (Create, Update, Read)
  crud/           # Database CRUD functions + lead scoring helper
  services/       # Scraper (BeautifulSoup), competitor analyzer, report generator
  api/            # FastAPI endpoints (v1) and deps
  main.py         # FastAPI app, CORS, /health, lifespan creates tables
tests/            # pytest tests
```

## Endpoints (`/api/v1`)

- `GET /health` — health check
- `GET /leads` — list leads
- `POST /leads` — create lead
- `GET /leads/{id}` — get lead
- `PUT /leads/{id}` — update lead
- `DELETE /leads/{id}` — delete lead
- `POST /leads/{id}/score` — compute & persist lead score (0–100)
- `POST /leads/scrape` — scrape URL into a lead
- `GET /leads/export` — export leads to CSV
- `GET /competitors` — list competitors
- `POST /competitors` — create competitor
- `GET /competitors/{id}` — get competitor
- `PUT /competitors/{id}` — update competitor
- `DELETE /competitors/{id}` — delete competitor
- `POST /competitors/{id}/analyze` — analyze competitor summary
- `GET /reports` — list analysis reports
- `POST /reports` — create report
- `GET /reports/{id}` — get report
- `POST /reports/from-competitor/{id}` — create SWOT report from competitor
- `POST /reports/compare` — compare competitors (JSON body: array of IDs)
- `POST /scraping/website` — scrape website metadata

## Setup & Run (PowerShell)

```powershell
# Copy environment file
Copy-Item .env.example .env

# Install dependencies
pip install -r requirements.txt

# Run server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Run Tests (PowerShell)

```powershell
cd 'c:\Users\user\Desktop\b2b_lead_agent'
python -m pytest tests/ -v
```
## Live Demo
- Web Dashboard: https://b2b-lead-agent-vbdf.onrender.com
- API Docs (Swagger): https://b2b-lead-agent-vbdf.onrender.com/docs
