# Marketing Intelligence Platform

A reproducible growth analytics workspace combining campaign performance, conversion
funnels, first-observed purchase cohorts, a randomized A/B experiment and a transparent
media-budget scenario. Built as an independent portfolio demonstration with **synthetic data only**.

[Live dashboard (after Pages deployment)](https://dutuvalentin16-dev.github.io/marketing-intelligence-platform/) · [Architecture](ARCHITECTURE.md) · [BI import guide](BI_GUIDE.md)

## Business questions

- Which acquisition campaigns generate revenue, purchase sessions and first-observed buyers?
- Where does the conversion funnel lose sessions, and which channels have different efficiency?
- What share of a first-purchase cohort purchases in subsequent complete months?
- What evidence does a fixed-horizon randomized checkout experiment provide?
- How would a paid-search/social allocation change modeled attributed revenue under fixed efficiency?

## Reproducible dataset and methodology

Q1 2026 contains **98,617 simulated sessions**, **3,068 purchase sessions**, **1,991 first-observed buyers**, 6 campaigns, 4 channels and 540 campaign/day rows. Revenue is EUR 417,269.08; measured paid media spend is EUR 64,862.05. These are fixture results, not business achievements. The independent experiment has 2,800 synthetic subjects. No personal data, customer records, real campaign names, real advertising spend or account identifiers are used.

Python generates source sessions and media costs at separate grains. SQLite aggregates campaign/day metrics without multiplying cost across sessions, reconciles monetary and volume totals to the sources, builds month-of-first-purchase cohorts, and calculates the experimental effect. A public renderer accepts only the regenerated canonical fixture, and emits aggregate JSON, a self-contained HTML dashboard and a BI-ready CSV. The browser independently checks eight invariants before displaying the data.

## Architecture

```mermaid
flowchart LR
    A[Synthetic sessions] --> C[SQLite relational model]
    B[Campaign/day media costs] --> C
    C --> D[Campaign marts and cohorts]
    E[Independent randomized trial] --> F[Statistical analysis]
    D --> G[Reconciled aggregate snapshot]
    F --> G
    G --> H[Enterprise dashboard]
    G --> I[Read-only FastAPI]
    G --> J[BI-ready CSV]
    K[Python and Chromium tests] --> L[GitHub Actions Pages release]
    H --> L
```

## Run locally

Python 3.11+; the generator and SQLite pipeline use only the standard library.

```bash
python -m marketing.pipeline
python -m http.server 8000 --directory docs
```

Open `http://localhost:8000` or `docs/index.html`. The dashboard has responsive light/dark themes, scope-aware KPI cards, channel and date filters, campaign search, CSV export, eight reporting views and a scenario input. Cohort, experiment and scenario views are global, with campaign filters disabled. No analytics tracking or real account connections are present; optional Google Fonts have system-font fallbacks.

## API and Docker

```bash
pip install -r requirements-dev.txt
uvicorn marketing.api:app --host 127.0.0.1 --port 8000
```

`/docs` is the OpenAPI interface. Read-only endpoints: `/health`, `/v1/summary`, `/v1/campaigns?channel=Paid%20search&month=2026-01&offset=0&limit=50`, `/v1/cohorts`, `/v1/experiment`. The API serves canonical synthetic aggregates, not raw sessions. It does not expose a live data-ingestion endpoint.

```bash
docker build -t marketing-demo .
docker run --rm -p 127.0.0.1:8000:8000 marketing-demo
```

## Test and release

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m marketing.pipeline
python -m playwright install chromium
python tests/browser_smoke.py
```

The 36 Python/API tests cover source reconciliation, scope, cohort censoring, known statistical cases, canonical-only rendering, tamper rejection and read-only API validation. Chromium tests actual generated HTML at desktop and mobile sizes; both themes, all views, filters, CSV/JSON downloads and budget controls are exercised. CI also rebuilds the snapshot, checks drift, builds the Docker API and generates screenshots before the Pages deployment. Configure Pages source to GitHub Actions for a new repository.

## Limits

This is not a live GA4, Google Ads, Meta Ads, BigQuery or Power BI integration. The CSV can be imported into Power BI or other BI tools; no proprietary report file is included. Marketing attribution is purchase-session credit, not causal contribution or a multi-touch model. ROAS and CAC use measured synthetic paid media cost only; unpaid costs are unknown. Cohorts cover observed purchases, not lifetime behavior. The experiment is synthetic and fixed-horizon. The budget planner assumes constant historical efficiency and cannot identify the best budget or estimate incremental impact. No real business performance claim is made.
