# Lane County proof catalogs

**What:** Parse the county clerk’s E-019 proof PDFs for May 19 2026 (closed primary) and November 3 2026 (general) into DefineContest / DefineOption bodies.

**Why:** A synthetic Mayor race will not tell you vote-for-3 city councils, write-in-only Westfir, or two US Senate nominating contests. The proofs are public; they are the catalog.

**How:** `services/ballot-production/lane_county_proof.py` reads `third_party/lane-county-or/*.layout.txt`. Primary office lines carry Democrat/Republican; those become `PrimaryPartyIds`. `stamp_designer_fields` sets `column_break` on the first city race of each demo style (Dunes/Oakridge/Westfir Mayor, Eugene Councilor Ward 5) so two-column packing keeps federal left and local right. Tests in `test_lane_county_proof.py` and `test_lane_county_primary.py`.
