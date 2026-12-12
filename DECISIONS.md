# Engineering decisions

| Decision | Rationale | Alternative and trade-off |
|---|---|---|
| Python 3.11 | Mature regex, datetime, tokenizer and Anthropic SDK ecosystem; readable for a student team. | Go offers efficient concurrent parsing, but more integration work. |
| FastAPI | Typed validation, OpenAPI and async request handling; blocking inference runs in a threadpool. | Flask is simpler but needs extra validation and schema tooling; Django is heavier than necessary. |
| Vanilla JS | One static page, no build pipeline, small deployment surface. | React improves reusable components for larger apps but adds dependencies and build complexity. |
| Preprocess first | Reduces repeated evidence and context consumption before external calls. | Raw logs preserve details but cost more and can overflow context. |
| Normalized signatures | Deterministic, explainable grouping without extra inference. | Embeddings handle paraphrases but cost more and can merge unrelated failures. |
| First/last occurrences | Preserve ordering, duration and distinction between trigger and symptoms. | Counts alone are smaller but discard causally useful ordering. |
| Severity then count, top-N | Limits context and prioritizes error evidence. | Keep every pattern or use temporal anomaly scoring; the former grows context, the latter requires baselines. |
| JSON-only output | Validated predictable contract for rendering and tests. | Free-form prose is readable but brittle to parse. |
| Anthropic model via MODEL_NAME | User can choose an available model and balance reasoning quality, cost and latency. No particular model was benchmarked. | Local LLM reduces external disclosure but needs hardware and evaluation. |
| Render and Vercel | Separate Docker backend and static frontend matching the required deployment architecture. | Single VM gives control but adds TLS, updates and operational burden. |
| In-memory per-IP rate limit | No extra infrastructure for a small demonstration. | Redis-backed distributed quota is more reliable across workers and restarts. |
