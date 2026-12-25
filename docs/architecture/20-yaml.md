# 20 — YAML as a forest (and as a database dump)

## Why not JSON or XML

JSON and XML each force a **single root**. They also copy, rather than point. To share one contest across styles you duplicate the object or invent ad-hoc ids and hope the reader joins them. Most SQL stores are tables plus joins, not a dump of an object graph.

YAML can:

- Hold a **forest** (many documents in one file, `---` separators), not one root.
- Tag a key with a class (`!ZTE.SelectionRegion`).
- Use **anchors and aliases** (`&id` / `*id`) as **relationships**: the same node is the same node. That is why an entire database can be written as one YAML file. Aliases are pointers, not a compression trick.

If the file is huge, the **data** is huge. Aliasing did not create it.

CQRS **HTTP bodies stay JSON** (one JSON value per request). YAML is the on-disk and export format. Ingest may compile a forest to JSON for a single command. That command is `SubmitElectionDefinition`: preflight the graph, then append all facts or none. Do not sequence leaf POSTs from the browser.

## Where files come from

1. Ballot designer export (styles, boxes, shared contests via aliases). `PublishBallotDefinition` plus `GET /export/ballot-definition.yaml` is the first live YAML writer (`yaml_flow.dump_forest`). `GET /export/ballot-definition.json` is the shop package (frozen book plus hashes), not a second authoring dialect.
2. Fixture generator (wire-ballot variants; shared style nodes via aliases).
3. Checked-in examples in git.

## How tools write and read

On the **wire**, JSON is compact (no extra whitespace). That is fine.

On **disk**, tools emit **flow-style** YAML (`{}` and `[]`) the way people pretty-print JSON: braces stay, **2-space indent**, line breaks so a human can read it. Flow style is not "must be one line." One-line flow is the compressed case we do **not** want in git.

**Wrap rule** (emitters):

- Column budget **100**. If a flow map or seq fits on the remainder of the line, keep it there (`{}` and `[]` empty or tiny stay inline).
- If it does not fit, or it contains a nested collection that itself does not fit: put `{` or `[` at the end of the current line (or alone), then each key or item on its own line at +2 spaces, then `}` or `]` at the parent indent.
- Nested small maps (a few short scalars) may stay inline on their item line if they still fit the 100-column budget.
- Aliases (`*id`) stay on the same line as the key they fill.

Read **any** legal YAML (block or flow, compact or pretty). Do not reject a block-style file someone hand-edited.

Identity: ledger and definition nodes have a **[UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-7)** `id`. Ballot sheet `U` is **[UUIDv4](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-4)** (random). Class + UUID is the unique pointer in the data space. In-file aliases may use that id as the anchor. See [22-identity.md](22-identity.md).

Still refuse **language-runtime tags** (`!!python/object`, `!!java`). Those are code, not data.

## Allowed

- Multi-document YAML.
- Anchors/aliases as identity and foreign keys.
- Local tags `!ZTE.*`.

## Forbidden

- XML interchange.
- Runtime object tags.
- YAML as the REST body.
