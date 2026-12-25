# Sequence diagrams

Each `.mmd` is one scenario. Why notes are the first comment in the file. Render with GitHub or mermaid-cli later. No application code here.

Words: [glossary](../GLOSSARY.md). Broad Scan / Count / Canary / Audit map plus per-stage sequences: [33-stages.md](../architecture/33-stages.md).

| File | Scenario |
| --- | --- |
| [00-overall-scan-count-canary-audit.mmd](00-overall-scan-count-canary-audit.mmd) | Four stages in broad terms |
| [01-hardware-key-enrollment.mmd](01-hardware-key-enrollment.mmd) | FIDO2/PIV enrollment and endorsement |
| [02-registration-soft-delete.mmd](02-registration-soft-delete.mmd) | VRI-shaped register, soft-delete, precinct mirror |
| [03-canary-issuance.mmd](03-canary-issuance.mmd) | Hourly slip, bind hash, reveal after commit |
| [04-test-ballot-inject.mmd](04-test-ballot-inject.mmd) | Identified test ballots retired; kitchen fixtures mix paper |
| [05-dual-scan-commit-publish.mmd](05-dual-scan-commit-publish.mmd) | Dual-scan gate, then orient and strip overlay |
| [06-triple-count-agree.mmd](06-triple-count-agree.mmd) | Counters emit WireBallot; OccupancyWires or disagreement |
| [07-rla-mulligan.mmd](07-rla-mulligan.mmd) | RLA vs agreed bits; mulligan is government |
| [08-personal-view.mmd](08-personal-view.mmd) | Status and ACKs without ballot content |
