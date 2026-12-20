# Clerk KVC and query cache

**Why:** HTML form values are always strings. Bind fields to objects with a type (format, validate, sort) so clerks did not write `handleFooChange` per box. Lists use a TTL cache: the first popup to need parties fetches (spinny); the next join reuses it. Client objects regenerate from the OpenAPI contract so server enum changes show up in the UI.

**What:** Key paths, UIType (string / number / enum pick-one / boolean), KvcField, DataTable from a list of key paths plus a pencil column, TTL cache + `useQuery` / `useQueries`, `QueryGate`. Models use the generation-gap pattern: `scripts/gen_web_models.py` overwrites `generatedModels.js` (command names, NIST enums, wire types). Clerk labels, placeholders, subText, and info bubbles live in `clerkModels.js` and survive regen. Existence (“does this id exist?”) stays on the transactional Command. Pencil loads a working copy onto a form; it is not a SQL update or a hard-delete.

**How:** Package [`grumpy-react`](https://github.com/twinforces/grumpy-react) (`file:../../../grumpy-react` from `clients/web`). Official wraps desks in `QueryFetcherProvider` + `QueryGate`. Create/Design share ListContests and ListReportingUnits. Clerk labels stay in `clerkModels.js`; OpenAPI regen still writes `generatedModels.js`. `npm test` covers the generation-gap merge. Generic keyPath/table/cache tests live in grumpy-react.
