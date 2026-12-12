# Incident Log Analyzer for On-Call Engineers

An SRE-oriented web application that compresses noisy server logs before sending evidence to an Anthropic language model. The output is a chronological incident timeline, ranked hypotheses and a practical debugging checklist. It is designed to support, not replace, engineering judgment.

## Architecture

```text
Browser (HTML / CSS / JS)
       | JSON or multipart
       v
FastAPI -> input validation / size limit / rate limit
       |
       v
Parser -> normalized signatures -> severity/count ranking
       |                          first/last timestamps
       v
Compact JSON -> token measurement -> Anthropic API
       |                              |
       +-------- validated response <-+
                       |
                       v
             Timeline / causes / steps / stats
```

## Quick start

Use Python 3.11 and a terminal in the repository root.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` locally with an Anthropic API key and an exact model ID available to your account. Never commit this file. Load it before running either server or evaluation:

```bash
set -a; source .env; set +a
python -m uvicorn backend.app.main:app --port 8000
```

In a second terminal, from the repository root:

```bash
python -m http.server 8001 --directory frontend
```

Open http://localhost:8001, select a sample or upload a file, and click Analyze incident. Clear the service field to include every service. The backend URL is editable on the page. API docs: http://localhost:8000/docs. Health: http://localhost:8000/health.

## Generate and test

```bash
python -m backend.scripts.generate_logs
python -m pytest -q
python -m backend.scripts.evaluate
```

The generator uses seed 42 and creates eight synthetic incidents in `backend/data/incidents/`. The evaluator writes `results.md` and tests the top-ranked and top-three hypotheses using keyword matching. It uses all services and the full time window for comparability. It does not count mock answers as predictions.

## API example

```bash
curl http://localhost:8000/analyze -H 'Content-Type: application/json' \
  -d '{"logs":"2026-12-02 10:14:03 ERROR payments-api: pool exhausted","service":"payments-api","window":"1h","top_n":15}'
curl http://localhost:8000/analyze -F file=@backend/data/incidents/incident_01.log -F window=all
```

## Results

| Metric | Observed result |
|---|---:|
| Generated incidents (Z) | 8 |
| Physical log lines | 48,721 |
| Mean UTF-8 byte reduction | 99.53% |
| Mean cl100k_base token reduction (X) | Not measured |
| Correct live top-ranked cause (Y) | Not measured |
| Live evaluations completed | 0 |
| Local pytest suite | 16 passed (mocked tokenizer and LLM for API tests) |

See [results.md](results.md) for per-incident results. Dependency downloads were blocked by DNS/network restrictions in the execution environment, and no Anthropic key was available. The local server returned HTTP 200 for health and HTTP 503 with a clear missing-tokenizer message for analysis. The successful analysis path was exercised with mocks. Python 3.13 was available locally; Python 3.11 is targeted by Docker and CI, not locally verified. No live accuracy or token reduction is claimed.

Report template after successful live evaluation: “The pipeline cut input tokens by X% while correctly identifying the root cause in Y of Z test incidents.” Replace X and Y with the actual measured values from `results.md`, and Z with 8. Byte reduction is not a substitute for token reduction.

## Deployment

1. Create a public GitHub repository named `incident-log-analyzer` and push this repository (commands below).
2. In Render, create a Blueprint from the repo using `render.yaml`. Set the five environment variables in `.env.example` in the Render dashboard. Use the exact frontend origin for `ALLOWED_ORIGINS` (no trailing slash). Check the `/health` endpoint. The Docker image runs as a non-root user and initializes the tokenizer at build time.
3. Import the same repo in Vercel, select `frontend` as Root Directory, choose Other/no framework and no build command. Deploy the static directory. The frontend needs no secret variables. Set the public Render URL in the UI's backend field or replace `API_BASE` in `frontend/index.html` and redeploy for a persistent default.
4. Update Render CORS to the Vercel HTTPS origin. Test a sample, then run the live evaluation locally and commit `results.md` and updated README. Hosting availability and costs are not verified; Anthropic calls can incur charges.

```bash
# With GitHub CLI installed and authenticated:
gh auth login
gh repo create incident-log-analyzer --public --source=. --remote=origin --push
# Or create an empty repo in GitHub and use:
git remote add origin https://github.com/YOUR_USERNAME/incident-log-analyzer.git
git push -u origin main
```

## Assumptions and limitations

- Logs are UTF-8, uploads are `.log` or `.txt`, 5 MiB maximum by default. Naive timestamps are treated as UTC; the time window is relative to the newest timestamp across the input. If none exist, all undated entries are eligible; mixed undated entries are excluded by finite windows.
- Service names are exact case-insensitive matches; nginx and database entries have separate service labels. Blank means all services. Filtering can hide upstream causes.
- Top-N ranks severity then frequency; rare triggering patterns can be excluded. First and last occurrences are retained for selected groups, not discarded groups. Representative traces are capped at 20 lines and examples at 500 characters.
- Synthetic logs deliberately contain explicit triggering messages; they are not a representative production benchmark. Keyword matching can produce false positives or miss synonyms. Confidence is qualitative.
- Token counts use cl100k_base as an approximation, excluding system prompt and protocol overhead; very small inputs can grow after serialization. First-time tokenizer initialization requires its encoding data.
- Condensed examples may contain sensitive data. Do not upload production secrets or personal data. CORS and rate limits are not authentication. See SECURITY.md.
- Live evaluation and deployment are pending. See [DECISIONS.md](DECISIONS.md) and [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md).
