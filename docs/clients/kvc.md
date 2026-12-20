# Clerk KVC and query cache

**Why:** HTML form values are always strings. SkyControl bound fields to objects with a type (format, validate, sort) so clerks did not write `handleFooChange` per box. Lists used a TTL cache: the first popup to need parties fetched (spinny); the next join reused it. Client objects were generated from protobuf via Mako so server enum changes showed up in the UI.

**What:** A small React port of those useful bits, not the Coffee tree. Key paths, UIType (string / number / enum pick-one / boolean), KvcField, DataTable, dataFetcher cache + `useQuery`. Models use the generation-gap pattern: `scripts/gen_web_models.py` overwrites `generatedModels.js` (command names, NIST enums, wire types). Clerk labels, placeholders, subText, and info bubbles live in `clerkModels.js` and survive regen. Existence (“does this id exist?”) stays on the transactional Command.

**How:** `clients/web/src/kvc/`. Create desk binds party, unit, contest, option, and precinct-style models through KvcField. Tables ListParties / ListReportingUnits. KvcField shows a required star, info toggle, placeholder, subText, and human validation errors after blur. `npm test` covers keyPath, types, gap merge, and cache.
