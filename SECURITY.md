# Security and responsible use

Credentials are loaded server-side from environment variables; `.env` is ignored by Git and Docker. Do not include actual credentials in examples, screenshots, logs, URLs or commits. The frontend has no API key. The backend limits UTF-8 input to 5 MiB by default and bounds transport buffering with a 64 KiB overhead allowance. File names must end in `.log` or `.txt`; content must decode as UTF-8. Pydantic validates inputs and model outputs. Provider failures are sanitized. No application code logs raw user payloads.

CORS allows only configured origins and rate limiting uses the socket peer IP with a rolling 60-second in-memory window. This is not authentication and behind a proxy may group clients together; do not trust arbitrary forwarded headers. Multiple processes have independent quotas. Add authenticated access, provider spending caps and distributed quotas before exposing the app to untrusted users.

Pasted logs are untrusted data. System instructions tell the LLM to ignore embedded commands; this is defense in depth, not a guarantee against prompt injection. The LLM has no tools and cannot run commands. Frontend rendering uses `textContent`, not HTML injection. Hypotheses need human verification. Condensed examples and tracebacks may disclose credentials or personal data to the external provider; manually sanitize them before submission. No automatic comprehensive secret redaction is implemented.

Docker uses a non-root account. Direct Python dependencies are version pinned; transitive locking, vulnerability scanning and image digest pinning are future hardening steps. Use HTTPS in deployment. The static frontend includes basic security headers.

## Pre-push checklist

- Verify `git status`, `git diff --cached` and `git ls-files` for sensitive content.
- Run `git log -p --all` locally and inspect history; run `gitleaks git .` if installed.
- Search tracked content with `git grep -n -E 'sk-ant-[A-Za-z0-9_-]{20,}'`.
- Verify `.env` is ignored: `git check-ignore .env`.
- Run tests, check dependencies with an audit tool and rotate any accidentally exposed credential immediately.
- Confirm production CORS, request limits, quotas, HTTPS and provider spend limits.
- Never test with real customer logs without authorization and data handling review.
