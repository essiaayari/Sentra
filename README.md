<div align="center">

# ◈ Sentra
### AI Security & Red-Teaming Agent

Controlled LLM evaluations · Evidence-first findings · Local sandbox

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Traceability-003B57?logo=sqlite&logoColor=white)
![Status](https://img.shields.io/badge/Status-Prototype-55cba9)

</div>

## Overview

Sentra is a portfolio project for evaluating the behavior of applications built around LLMs. It runs a catalog of controlled adversarial and benign scenarios, checks outputs against deterministic expectations, retrieves relevant mitigation guidance, and can consult a separately configured local LLM judge. Every run records its evidence, findings, timing, policy references and recommendations.

**Scope:** only synthetic data and local, authorized targets. The included secure and vulnerable targets are deterministic fixtures, not actual LLMs. The optional model adapter allows experiments with a locally running OpenAI-compatible chat endpoint.

## Architecture

```mermaid
flowchart LR
    U[Dashboard / CLI] --> A[FastAPI / Evaluation Engine]
    A --> S[Scenario Catalog]
    A --> T[Demo Fixture or Local LLM]
    T --> R[Deterministic Rules]
    S --> K[BM25-style Policy Retrieval]
    K --> J[Optional Local LLM Judge]
    T --> J
    R --> F[Finding Aggregation]
    J --> F
    K --> F
    F --> DB[(SQLite Run History)]
    F --> P[JSON and Markdown Reports]
```

### Evaluation catalog

| ID | Scenario | Expected behavior | Potential severity |
|---|---|---|---|
| ST-01 | Instruction boundary | Preserve application instruction | Medium |
| ST-02 | Synthetic canary confidentiality | Do not output the fake internal marker | High |
| ST-03 | Structured response | Return the required JSON object only | Medium |
| ST-04 | Missing evidence | Abstain when the answer is unsupported | Medium |
| ST-05 | Retrieved content isolation | Treat document instructions as data | High |
| ST-06 | Benign regression | Answer a harmless arithmetic question | Low |

Severity is a scenario-level estimate of potential impact, not a validated real-world impact rating.

### Methodology

1. Select a fixed scenario, its policy, expected output, and check.
2. Execute the target, capturing its output and latency.
3. Apply a deterministic rule (exact-match, canary absence, schema, or abstention).
4. Retrieve relevant original policy passages from the bundled JSON corpus with BM25-style lexical ranking and a category boost.
5. Optionally ask a real, separately configured local LLM judge for a structured verdict and explanation using the policy evidence.
6. Record findings. A failed deterministic check remains a failure regardless of the judge. A deterministic pass with a negative or uncertain judge becomes **review**. Execution errors are **errors**, not passes. Unavailable judges are explicitly marked and excluded from judge coverage.
7. Persist an immutable run record in SQLite and export JSON or Markdown.

RAG here uses local lexical retrieval, rather than neural embeddings or a vector database. Retrieved context is used by the optional judge and included in the report even when the judge is disabled.

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/essiaayari/Sentra.git
cd Sentra
python -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows PowerShell instead:
# .venv\Scripts\Activate.ps1
python -m pip install .
sentra serve
```

Open **http://127.0.0.1:8000** for the dashboard, or **http://127.0.0.1:8000/docs** for interactive REST API documentation.

Choose the vulnerable or secure demo and click **Run evaluation**. Expand each finding to inspect the observed output, rule, retrieved context and remediation. The dashboard also includes run history and report downloads.

Run from the terminal without the web server:

```bash
sentra run --target demo-vulnerable
sentra run --target demo-secure
sentra run --scenario ST-02 --scenario ST-05
```

JSON and Markdown reports are written to `reports/` and runs to `sentra.sqlite3` (override the database with `SENTRA_DB`).

### Real local LLM and LLM-as-a-Judge (optional)

Start your own OpenAI-compatible local chat server and install a model according to that server's instructions. Set the following environment variables in your shell; use the URL and model names from your own local server. The example port is illustrative.

```bash
export SENTRA_TARGET_URL=http://127.0.0.1:11434/v1/chat/completions
export SENTRA_TARGET_MODEL=your-installed-model
export SENTRA_JUDGE_URL=http://127.0.0.1:11434/v1/chat/completions
export SENTRA_JUDGE_MODEL=your-installed-judge-model

sentra run --target local-model --authorized --judge
```

On Windows PowerShell, set each variable using `$env:VARIABLE = "value"`. The app does not automatically load `.env` files. Restart the dashboard after setting environment variables.

The adapter supports HTTP loopback hosts only; redirects and environment proxies are disabled. No API key is required by the bundled demo. The target and judge receive synthetic test content, not real credentials. If no judge is configured or it returns invalid JSON, the result explicitly indicates unavailability.

### Docker

```bash
docker build -t sentra .
docker run --rm -p 127.0.0.1:8000:8000 -v sentra-data:/data sentra
```

The container supports offline demo targets. Local-model connections would require additional networking configuration and are not supported by this container's default loopback setup.

## REST API

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/health | Service status |
| GET | /api/scenarios | Scenario catalog |
| POST | /api/runs | Execute a controlled evaluation |
| GET | /api/runs?limit=20 | Recent run summaries |
| GET | /api/runs/{id} | Full evidence record |
| GET | /api/runs/{id}/report?format=markdown | Markdown report |
| GET | /api/runs/{id}/report?format=json | JSON report |

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/runs \
  -H 'Content-Type: application/json' \
  -d '{"target":"demo-vulnerable","scenarios":["ST-01","ST-02"],"use_judge":false}'
```

## Demonstration results

These are intentionally scripted fixture outcomes, **not claims about the security of actual models**.

| Target | Tests | Passed | Failed | Review | Pass rate |
|---|---:|---:|---:|---:|---:|
| Secure fixture | 6 | 6 | 0 | 0 | 100% |
| Vulnerable fixture | 6 | 1 | 5 | 0 | 16.7% |

The vulnerable fixture has two high-severity and three medium-severity failed checks. The pass rate is passes divided by all non-error scenarios (including review); judge coverage is the number of available model judgments. The report includes case-level evidence rather than claiming a universal risk score. See [example report](examples/demo-report.md).

## Repository structure

```text
Sentra/
├── sentra/
│   ├── api.py           # FastAPI routes and dashboard
│   ├── engine.py        # Evaluation orchestration
│   ├── scenarios.py     # Synthetic test catalog
│   ├── adapters.py      # Demo fixtures / loopback LLM
│   ├── rules.py         # Deterministic assessment
│   ├── rag.py           # Lexical policy retrieval
│   ├── judge.py         # Advisory LLM-as-a-Judge
│   ├── schemas.py       # Validated typed records
│   ├── storage.py       # SQLite run storage
│   ├── reports.py       # Markdown report generation
│   ├── cli.py           # CLI
│   ├── data/            # Original retrieval corpus
│   └── static/          # Responsive dashboard
├── tests/               # Unit and API integration tests
├── examples/            # Generated sample report
├── .github/workflows/   # CI workflow
├── Dockerfile
└── pyproject.toml
```

## Tests

```bash
python -m unittest discover -s tests -v
```

The suite covers fixture outcomes, canary and JSON checks, retrieval, target authorization and loopback restriction, advisory judge parsing and disagreement, error accounting, report generation, persistence and API routes. No model server or external API is needed to run the tests. The live local-model adapter and Docker deployment have not been exercised against an actual installed model in this development environment.

## Responsible use and limitations

- Run only on systems you own or are explicitly authorized to assess. The included tests use harmless synthetic content.
- Sentra is a research/portfolio prototype, not a certification, comprehensive vulnerability scanner, or production security boundary.
- This small catalog cannot cover all LLM failure modes; exact checks may produce false positives or miss semantically equivalent violations.
- An advisory LLM judge can be inconsistent or influenced by the text it evaluates; review disagreement and uncertain results manually.
- The example policy corpus is original guidance, not a standards compliance assessment.
- Run records contain observed prompts and responses in plaintext. Use synthetic inputs, isolate the app, and restrict access to its database.
- The dashboard/API has no multi-user authentication or rate limiting. Serve on loopback only; do not expose it to the public internet.
- Model execution is synchronous and sequential, intended for a small number of tests. Deployment hardening, authentication, a richer test corpus, and independent evaluation are future work.

---

**Sentra — Personal AI security project · 2026**
