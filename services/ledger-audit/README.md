# Ledger auditor

**Why:** Command HTTP never sees a CouchDB poke. Tattle only pages marks ZTE emitted. Someone has to compare the **journal of commands** to what a peer is serving.

**How:** Go `zte-ledger-audit` (one verifier, not a third policy engine). Last command wins per key. Extra store keys are `uncommanded`. Mismatch or missing keys are drift. Exit 1 when `drifted`. `pytest tests/harness/test_ledger_audit.py`.

Live Fabric world-state export is a later adapter. The JSON contract is the port.
