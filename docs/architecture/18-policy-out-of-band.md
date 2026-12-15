# 18 — Legal and policy (not code)

Software records facts. Courts, legislatures, and election codes punish people. Do not hide law inside handlers.

Documented here so Implementers do not "help" by adding decoy features or GDPR-style roll purge.

## In scope for documentation only

- Decoy campaign materials: illegal under severe penalty. No decoy generator, no decoy ballot style in the designer. **Lookalike emoji** (Fake Dan Sullivan shirt) is blocked by the **election operator** (unique official sequences, uniqueness threshold, banned list) plus statute on decoy shirts. Software rejects colliding official sequences. It does not police a T-shirt.
- **Sole-office paper capture** (produce + issue + hold, matching stuffing): dystopia. Dual-control, observers, and seals are **IRL**. Software cannot save an election if those physical controls are also owned by the attacker.
- Detection vs mulligan: software publishes detection. Government decides whether to re-run. Bad actors still pay. Amounts, who pays, and collection are outside the repo. Software must not auto-void a contest. [10-audit-ops.md](10-audit-ops.md).
- Assisted marking: both parties' observers. The console can require two observer key ids on the command; the statute is not in code.
- Hard erasure of roll or images: not a product feature. A real byte-purge would be a presidential / act-of-Congress (or state constitutional) ceremony so heavy that nobody ships a button for it. See [15-endorsement.md](15-endorsement.md).

## Out of coding scope (v0 and likely forever)

- Kubernetes.
- XML on the wire or as interchange. On disk: **YAML forests** with aliases as relationships. See [20-yaml.md](20-yaml.md). CQRS remains REST + JSON.
- Direct-record electronic voting as ground truth. It violates paper-as-truth.
- Ordinary hard-delete APIs.
- Scanner-side contest totals.
