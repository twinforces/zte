# Lane County address fixture

`lane_irs990_addresses.json` is a small sample from the Addresses table in
`/Volumes/Insurrection/990data/irs990.duckdb` (Oregon zips for Dunes City /
Florence, Oakridge, Westfir, Eugene). `address_type` is the government source.
`colocator` keeps the `LL:` / `PO:` prefix. Not the 147 GB database. Refresh
by sampling that table; do not commit BOGUS: rows into this fixture.
