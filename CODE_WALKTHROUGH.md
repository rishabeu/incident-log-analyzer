# Code walkthrough

- `backend/app/parser.py`: `parse` recognizes application, nginx and database lines, normalizes timestamps and attaches traceback continuations to their parent. Unrecognized input becomes an `unknown` entry instead of being silently discarded.
- `preprocess.py`: `normalize` strips variable IDs and durations. `condense` filters, groups by service/severity/signature, counts occurrences and retains chronological endpoints. It ranks and caps patterns before serialization. One trace per group avoids repeating frames.
- `tokens.py`: `encoder` caches the cl100k_base encoding; `serialize` produces compact JSON; `measure` computes the requested reduction, including negative values for short inputs.
- `prompt.py`: the system instruction establishes SRE reasoning, limits unsupported claims and identifies untrusted evidence. The structured contract avoids fragile prose parsing.
- `schemas.py`: Pydantic request and output models define window, top-N, confidence and severity constraints. Empty requests are rejected.
- `llm.py`: `analyze` loads credentials from the environment, sends condensed evidence, strips code fences, validates output and retries invalid JSON once. Errors become safe messages rather than provider payloads.
- `main.py`: `guard` limits request size and per-IP frequency; `analyze` handles JSON and multipart; `pipeline` coordinates the parser, compressor, tokenizer and LLM. `/health` checks process availability only.
- `scripts/generate_logs.py`: `generate` uses seeded random data with known triggers, noisy healthy lines and downstream failures. It writes separate files and ground truth.
- `scripts/evaluate.py`: `main` iterates through incidents, runs the shared components and compares ranked predictions with ground truth. It reports missing dependencies and credentials as unavailable metrics.
- `frontend/index.html`: `health` checks the backend, the click handler uses fetch and displays output with textContent. File and sample handlers fill the input; checkboxes track debugging tasks locally.
- `tests/test_pipeline.py`: covers formats, signatures, chronology, malformed and oversized inputs, filters, uploads and mocked provider failures.
- Dockerfile, Render, Vercel and GitHub Actions configs: package and deploy the app and run tests on pushes.

## Limitations and failure modes

No live model predictions were available, so actual evaluation misses cannot be attributed to the model. The observed execution failure was a missing tokenizer dependency due to blocked package installation. Initial API tests also exposed a body replay bug, fixed before the final passing test run. On real incidents, frequency ranking may hide rare causes, exact service filters may remove upstream evidence, and representative traces may omit unusual variants. Keyword evaluation can reward generic matches or penalize correct synonyms. These are anticipated risks, not measured model failures.

## What I would improve

1. Add OpenTelemetry and real log shipper integrations with schema-aware parsing.
2. Use temporal anomaly scoring and preserve earliest rare errors independently of top-N.
3. Add optional semantic clustering with precision/recall validation against labeled groups.
4. Stream large uploads through bounded queues and process asynchronously with backpressure.
5. Add organization authentication, distributed quotas, encrypted storage and configurable redaction.
6. Cache summaries by content hash without retaining raw logs by default.
7. Evaluate on blinded real-world cases with human adjudication and an independent LLM judge.
8. Add browser integration tests and verify the deployment on Python 3.11.
