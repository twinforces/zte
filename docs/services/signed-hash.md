# Signed hash validation (VVSG 2.0 TA3.2-E)

**Why:** Observers need to see which occupancy binaries this host would count with, in clerk glass, without a vendor URL or a memo. VotingWorks-style hash check is worth stealing. An EAC sticker is not the product. Empty binary is Don't Know.

**How:** Public `GET /queries/SignedHashValidation`. `report_sha256` is SHA-256 of canonical JSON (`product`, occupancy `source_sha256` / `binary_sha256`, published style yaml hashes). Hex on every OfficialShell desk and on the public board. Not check.voting.works. `pytest tests/harness/test_signed_hash.py tests/harness/test_vvsg_2_0_ta.py`.
