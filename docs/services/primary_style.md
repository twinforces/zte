# Closed primary styles

**What:** `contest_visible_to_party` hides NIST `PrimaryPartyIds` contests from the wrong affiliation.

**Why:** Oregon’s May primary is closed. Geography (`AssignStyleContest`) is not enough. A Democratic US Senate nominating race and a Republican one are both Lane contests; they must not print on the same voter’s sheet. Non-affiliated voters still see judges, commissioners, and measures.

**How:** Query `party_id` on `BallotFacePreview` and clerk preview PNG/PDF. `DEM` / `REP` keep matching partisan races. `NAV` (and aliases) drop them. Omit `party_id` for the clerk catalog and for the November general, where contests have empty `PrimaryPartyIds`. `group_contests` nests the catalog by place, then party, so the Create desk and the Pages outline are not 196 flat cards.
