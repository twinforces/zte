import { useState } from "react";
import { listSchemas } from "grumpy-react";
import { SchemaBrowser } from "grumpy-react/ui";
import OfficialShell from "./OfficialShell.jsx";
import { labChrome } from "./labChrome.js";
import { postCommand } from "./officialApi.js";
import "./schemaCatalog.js";

export default function SchemaDesk({ actor, setActor, log, note }) {
  const schemas = listSchemas();
  const [schemaName, setSchemaName] = useState(schemas[0]?.name || "Party");
  const current = schemas.find((s) => s.name === schemaName) || schemas[0];

  async function onSave(model, schema, q) {
    if (!schema.command) {
      note("This catalog row is inspect-only.");
      return;
    }
    const body = schema.pack ? schema.pack(model) : { ...model };
    try {
      const r = await postCommand(schema.command, actor, body);
      note(
        `${schema.command} ${r.status || "ok"} ${r.id || r.contest_id || r.record_id || r.definition_id || ""}`,
      );
      q.refetch();
    } catch (e) {
      note(e.message);
    }
  }

  return (
    <OfficialShell
      desk="schema"
      title="Catalog"
      actor={actor}
      setActor={setActor}
      log={log}
      schemaName={current?.name}
    >
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Search and inspect catalog types plus the roll, keys, pending proposals,
          printers, captures, published faces, and the election event log.
          Empty lists mean this ledger has no rows of that kind yet. Catalog
          types still edit; roll, devices, and events are inspect-only. Create
          still queues a graph Submit.
        </p>
      )}
      <label className="text-sm text-slate-400">
        Schema
        <select
          className="ml-2 rounded-md bg-slate-900 px-2 py-1 text-slate-200 ring-1 ring-slate-700"
          value={current?.name}
          onChange={(e) => setSchemaName(e.target.value)}
        >
          {schemas.map((s) => (
            <option key={s.name} value={s.name}>
              {s.title || s.name}
            </option>
          ))}
        </select>
      </label>
      {current ? (
        <SchemaBrowser
          key={current.name}
          actor={actor}
          schema={current.name}
          onSave={current.command ? onSave : undefined}
          saveLabel={
            current.saveLabel || `Save ${current.title || current.name}`
          }
          empty={current.empty}
        />
      ) : (
        <p className="text-sm text-slate-500">No schemas registered.</p>
      )}
    </OfficialShell>
  );
}
