# PharmaLead AI

An end-to-end local prototype for pharmaceutical and life sciences lead qualification, assignment and opportunity acceleration. It is designed for a hackathon demo and uses synthetic sample records only.

## Run locally

Requirements: Python 3.10+; no third-party Python packages are required.

1. Run `start.bat` on Windows, or `python server.py` from this folder.
2. Open [http://localhost:8000](http://localhost:8000).
3. The first launch writes eight synthetic sample leads to `data/leads.json`. Changes persist in that local file.

The service binds to `127.0.0.1` and is intended for local demonstration, not public hosting.

## Deploy to Render

`render.yaml` prepares a Python web service on Render. The app binds to Render's `PORT` on `0.0.0.0` and requires HTTP Basic Authentication on the hosted service. To deploy:

1. Push this project to a GitHub repository you control.
2. In Render, choose **New > Blueprint**, connect that repository and apply `render.yaml`.
3. Set the prompted `APP_PASSWORD` secret in Render. The username is `sales`; change `APP_USERNAME` in the service environment if desired. Keep the password private.
4. Wait for the deploy to complete, then visit the generated `onrender.com` address and sign in with the configured credentials.

The included Blueprint uses Render's free web service and does not attach persistent storage. The demo data file can be lost when the service restarts or redeploys. Use a database or persistent storage before relying on saved leads. The project does not implement user accounts or role-based authorization, so Basic Authentication is a shared demo gate, not production identity management. Render's deployment and storage behavior is described in its [web service](https://render.com/docs/web-services) and [filesystem](https://render.com/docs/deploys#ephemeral-filesystem) documentation.

## What the prototype demonstrates

- Omnichannel lead entry and CSV import, with field normalization and duplicate checks by email or organization plus city.
- Explainable 100-point qualification across organization fit (20), estimated opportunity (20), purchase intent (25), engagement (20), territory coverage (15), plus a consent hold (-10).
- Priority bands: High (75+), Medium (50-74), Low (under 50).
- Assignment recommendations based on territory, product expertise, segment, representative workload and availability, with alternatives and rationale.
- Opportunity stages, next-best-action suggestions, stalled-opportunity detection and pipeline reporting.
- Consent-aware promotional outreach hold, consent revocation and an auditable lead activity trail.
- Manager dashboard, team workload view, source analytics and in-app CSV import.

## Important model and compliance boundaries

Qualification is an explicit, deterministic heuristic for explainability. It is **not a trained conversion model**, calibrated probability, clinical decision tool or validated prediction of business outcomes. The prototype does not infer sensitive health information, prescribe treatment, or send communications. Next-best-action copy is a suggestion for a human reviewer. Promotional outreach is held while consent is missing. Only synthetic demo data is seeded; use no real patient or personal data.

This local demo does not implement identity verification, OAuth, production RBAC, encryption at rest, external CRM integrations, robust jurisdiction-specific privacy controls, deliverability, or deployment hardening. Do not expose it to a network or use it as a production CRM without those controls.

## Architecture

```text
Browser UI (HTML / CSS / JavaScript)
            │ JSON over same-origin HTTP
            ▼
Python standard-library HTTP API (server.py)
       ├── Qualification and assignment rules
       ├── CSV import and duplicate detection
       ├── Analytics and audit events
       └── Local JSON persistence (data/leads.json)
```

The interface is a single-page app with Overview, Lead intelligence, Opportunities, Sales team, Analytics and Activity & audit screens. A lead detail panel shows score factors, assignment fit, alternatives, next action, stage, consent status and notes.

## API summary

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/leads` | List lead records |
| GET | `/api/lead/{id}` | Lead profile plus assignment and next-action recommendations |
| POST | `/api/leads` | Capture a lead, score it, check duplicates |
| POST | `/api/import` | Import CSV text, skip duplicate emails |
| PATCH | `/api/leads/{id}` | Update stage, consent, owner or notes |
| POST | `/api/leads/{id}/assign` | Assign to a named representative or recommended representative |
| GET | `/api/reps` | Representative territory and capacity data |
| GET | `/api/analytics` | Funnel, pipeline, sources and stalled items |
| GET | `/api/audit` | Lead activity events |
| GET | `/api/meta` | Funnel stages and scoring disclaimer |

For a sample CSV format, see `sample-leads.csv`.

## Repository and demo submission checklist

- Source, local setup and architecture: included in this folder.
- Backend/frontend and schema: backend in `server.py`, frontend in `index.html`, `styles.css`, `app.js`; data schema described below.
- Dataset: synthetic records in `server.py`; no external dataset used.
- Secrets: no credentials or API keys are needed.
- Screenshots/video and GitHub publication: add these when the team is ready to submit. The repository must be pushed and connected by its owner; this project has not been published.

### Data record shape

Each lead JSON object has `id`, `name`, `contact`, `email`, `phone`, `type`, `specialty`, `city`, `product`, `source`, `intent`, `engagement`, `value` (INR), `stage`, `consent` (boolean), `notes`, `created`, `owner`, `score`, `priority`, `reasons`, and `activity` fields.

## Project structure

```text
server.py           Local HTTP server, API, scoring and assignment logic
index.html          App shell and navigation
styles.css          Responsive visual design
app.js              Dashboard, lead workflows and client-side rendering
data/leads.json     Created on first run; local mutable demo data
sample-leads.csv    Import example using synthetic contacts
start.bat           Windows launcher
```
