# Address fixtures from irs990.duckdb Addresses

Live table: `/Volumes/Insurrection/990data/irs990.duckdb`. `address_type` is
the government source. `colocator` keeps the `LL:` / `PO:` / `BOGUS:` prefix.
Not the 147 GB database. Do not commit BOGUS: rows.

- `lane_irs990_addresses.json` — small Lane County Oregon sample for unit tests.
- `comic_irs990_addresses.json` — nationwide, one row per two-word comic catalog
  name (hash-sampled LL: and PO:). 52 states. Refresh by resampling that table.
