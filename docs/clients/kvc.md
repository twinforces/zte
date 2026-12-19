# Clerk KVC and query cache

**Why:** HTML form values are always strings. SkyControl bound fields to objects with a type (format, validate, sort) so clerks did not write `handleFooChange` per box. Lists used a TTL cache: the first popup to need parties fetched (spinny); the next join reused it. Client objects were generated from protobuf via Mako so server enum changes showed up in the UI.

**What:** A small React port of those useful bits, not the Coffee tree. Key paths, UIType (string / number / enum pick-one / boolean), KvcField, DataTable, dataFetcher cache + `useQuery`. Models come from `zte-cqrs.yaml` plus NIST contest/unit kinds (`scripts/gen_web_models.py`). Existence (“does this id exist?”) stays on the transactional Command.

**How:** `clients/web/src/kvc/`. Create desk binds party/unit/kind and tables ListParties / ListReportingUnits. `npm test` covers keyPath, types, and cache.
