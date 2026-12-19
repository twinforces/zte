import { useMemo, useState } from "react";
import { valueForKeyPath } from "./keyPath.js";
import { typeFromField, UIType } from "./uiTypes.js";

const defaultType = new UIType();

/**
 * Smart table from rows + column defs (uiType, title, key).
 * Sort and search stay in the type, not in the View.
 */
export default function DataTable({
  rows = [],
  columns = [],
  empty = "None",
  loading = false,
}) {
  const [sortKey, setSortKey] = useState(columns[0]?.key || "");
  const [desc, setDesc] = useState(false);
  const [q, setQ] = useState("");

  const typed = columns.map((c) => ({
    ...c,
    uiType: c.uiType || typeFromField(c.field) || defaultType,
  }));

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    let list = rows;
    if (needle) {
      list = rows.filter((row) =>
        typed.some((c) =>
          c.uiType.displayFormat(valueForKeyPath(row, c.key)).toLowerCase().includes(needle),
        ),
      );
    }
    const col = typed.find((c) => c.key === sortKey);
    const type = col?.uiType || defaultType;
    const sorted = [...list].sort((a, b) =>
      type.compare(valueForKeyPath(a, sortKey), valueForKeyPath(b, sortKey)),
    );
    return desc ? sorted.reverse() : sorted;
  }, [rows, q, sortKey, desc, typed]);

  if (loading) {
    return <p className="text-sm text-slate-500">Loading…</p>;
  }

  return (
    <div className="space-y-2">
      {rows.length > 6 && (
        <input
          className="w-full rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          placeholder="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      )}
      {filtered.length === 0 ? (
        <p className="text-sm text-slate-500">{empty}</p>
      ) : (
        <table className="w-full text-left text-sm text-slate-300">
          <thead>
            <tr>
              {typed.map((c) => (
                <th key={c.key} className="pb-1 font-medium text-slate-400">
                  <button
                    type="button"
                    className="hover:text-slate-200"
                    onClick={() => {
                      if (sortKey === c.key) setDesc(!desc);
                      else {
                        setSortKey(c.key);
                        setDesc(false);
                      }
                    }}
                  >
                    {c.title || c.key}
                    {sortKey === c.key ? (desc ? " ↓" : " ↑") : ""}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map((row, i) => (
              <tr key={row.id || i} className="border-t border-slate-800">
                {typed.map((c) => (
                  <td key={c.key} className="py-1">
                    {c.uiType.displayFormat(valueForKeyPath(row, c.key))}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
