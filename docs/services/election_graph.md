# SubmitElectionDefinition

**Why:** A clerk UI cannot own `DefineContest`, then `DefineOption`, then `AssignStyleContest`. HTTP is stateless. Call 3 can fail after 1 and 2 already wrote. People close the laptop after Submit. Bad rows in a mutable store are ugly. Partial graphs on an append-only ledger are worse.

**What:** One government-clerk command. The body is `items`: the objects that would have been call 1, call 2, and call 3. Nested `options` and `style_precincts` on a contest expand before preflight. Pointers may land on objects that only exist in this payload (client `id`, or nest).

**How:** `POST /commands/SubmitElectionDefinition`. Preflight every leaf against live facts plus this forest (schema, duplicate party, contest/party/unit existence). Then append every fact, plus `ZTE.SubmitElectionDefinition`, in one DuckDB transaction. Fabric ink waits until that commit. Failure is withhold, not SQL undo of published ink, not hard-delete. Leaf `Define*` commands remain for tests and tiny edits.

**Every Command is a transaction**, not only this one. The registration POST middleware begins a nested-safe ledger tx; a 4xx withholds; 2xx commits. Fabric ink waits for the outer commit.

The Create desk queues form fields, then Submit posts this command. Field checks (required name, integer vote-for, enums) are UIType/KVC. Lists load through a TTL dataFetcher. Existence stays on the server.
