# OpsDesk – AI-assisted full-stack engineering portfolio prototype

A local business-support ticket queue. Demonstrates a browser frontend, Python/FastAPI REST backend, typed request/response contracts and generated OpenAPI docs, SQLite persistence, and a small local text classifier implemented using scikit-learn. The classifier uses only 28 synthetic example texts and its score is not a calibrated confidence estimate. Suggestions never automatically determine the stored category; the user confirms or overrides it.

**Attribution and status:** This initial educational prototype was generated with ChatGPT in collaboration with Venkatesh Panta as a code sample for study, testing, and extension. It is not an independently completed prior project, client deployment, or production system. Run it, inspect the code, and make your own changes before presenting your personal contribution. It does not claim military, defense, or operational deployment experience.

## Run locally

Requires Python 3.10 or newer. In a terminal, enter the unzipped project root and run:

    python -m venv .venv
    source .venv/bin/activate
    # Windows PowerShell: .venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m unittest discover -s tests -v
    python -m uvicorn api:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000 in your browser; API documentation is at http://127.0.0.1:8000/docs. Use synthetic test data, not personal or customer information.

## Architecture

- UI: semantic HTML, responsive CSS, and browser JavaScript using fetch and safe text rendering.
- API: FastAPI, Pydantic validation, REST/JSON, OpenAPI schema, documented create/list/update endpoints.
- Data: SQLite schema with constrained values and parameterized queries.
- ML component: TF-IDF + logistic regression trained on a tiny, synthetic dataset at startup.
- Review: user selects a final category; no model suggestion is saved until a human makes that choice.
- QA: ten automated test scenarios cover API contracts, UI availability, invalid inputs, persistence, state transitions, human override, and parameterized-query behavior.

## Scope and limitations

No authentication, authorization, encryption at rest, cloud deployment, real customer data, or production monitoring. The default server binds to localhost; do not expose it publicly. The UI counts at most the 200 most recently loaded tickets; model scores are illustrative and the synthetic training data do not establish real-world accuracy. Tests do not establish production security or model performance. The API and static assets are tested automatically, but full browser interaction still needs manual verification.

## Interview preparation

1. Explain the request path from static/app.js through api.py to SQLite.
2. Use /docs to try valid and invalid create requests and explain HTTP status codes.
3. Add a category with tests and update both API boundaries and UI; document the change.
4. Expand or improve the synthetic examples, set aside a test split and evaluate the classifier before claiming accuracy.
5. Explain why human review is required, why database parameters matter, and how you would add authentication and deployment configuration for production.
6. Commit your own changes to a Git repository and document what AI generated, what you verified, and what you modified.

## Optional browser smoke test

Install Playwright and its Chromium browser, then run the optional browser test:

    python -m pip install playwright
    python -m playwright install chromium
    python tests/browser_smoke.py

This test covers suggestion, creation, resolution, filtering, reopening, and mobile width. It was included but could not be executed in the initial workspace because the browser binary was unavailable. All 10 API/model tests passed and the JavaScript syntax check passed.
