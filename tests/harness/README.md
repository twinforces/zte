# Python test harness

**Why:** Models, ViewModels, CQRS contract tests, end-to-end, and Jepsen-style LedgerDriver tests should share one language. Playwright bindings are allowed. This harness is not bound to the triple-counter language rule.

Slice 1: `tests/harness/test_registration_http.py` against the FastAPI registration service. Run `pytest` from the repo root (`pyproject.toml` sets `pythonpath`).
