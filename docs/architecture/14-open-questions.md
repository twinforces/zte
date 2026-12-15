# 14 — Open questions

The skeleton is enough to refuse bad code. These decisions still change the first Implementer slices. Do not silently pick them inside a service.

## Still owed (Architect + humans)

1. **Endorsement policy:** M-of-N parties for roll mutations. Candidates: 2-of-3 (gov + two major parties) vs 3-of-5 including civic observers.
2. **Counter languages:** three independent codebases. Need named stacks so they cannot share a library that interprets marks.
3. **Mobile:** React Native vs Flutter.
4. **Bus:** NATS vs Redis Streams. Prefer one. Do not run both "just in case."
5. **Image commitment hash:** SHA-256 of canonical PNG vs a defined normalization (strip ancillary chunks) then hash. Dual-scan agreement depends on this.
6. **Cleaned ordinary images:** what "cleaned" means without destroying marks or creating a second, unauditable image. Likely: publish original + a derived image with an explicit derivation chain, never a replace-in-place.
7. **Canary rate limit:** per precinct per day? Statewide? Who runs the external oracle?
8. **RLA method:** ballot comparison (images vs paper) is the natural fit; risk limit and stratification TBD.
9. **Fabric version and channel topology** vs a non-Fabric ledger that still passes Jepsen. The port is stable; the first implementation is not chosen.
10. **Personal-view authentication** for voters that does not create a linkable ballot receipt (no "show this QR at the scanner").
11. **Stray-mark canonicalization** algorithm and whether it is one implementation or also triple.
12. **Legal/policy encoding** of decoy-material ban and double-cost fine: software records; enforcement is outside.
13. **Project license vs jurisdiction deployment:** Apache-2.0 on this repo; local law may require further notices.

## Explicitly out of scope for v0 coding

Kubernetes, XML interchange, scanner-side OCR totals, DRE-style direct electronic voting as ground truth, hard-delete "GDPR buttons" on the roll.
