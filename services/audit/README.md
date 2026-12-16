# Audit and operations

**Why:** Dashboard queries, RLA sampler/expander, mulligan hooks, observer intake.

Observer slice: `POST /commands/SubmitObserverReport`. Dual-party captains each file their own report. Full `text` is permissioned. Bulletin `ZTE.ObserverReportIndex` is precinct/party counts only. A report is evidence, not a veto and not a mulligan. RLA sampler still waits.

Harness: `pytest tests/harness/test_observer_report.py`.
