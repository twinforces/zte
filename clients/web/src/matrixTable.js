/** Group CommandMatrix cells so the clerk table is one row per pattern. */

const EDGE = ["precinct", "party", "canary", "observer", "external_oracle"];

export function cellMark(matrix, command, role) {
  return matrix?.cells_emoji?.[command]?.[role] || matrix?.cells?.[command]?.[role] || "🚫";
}

export function groupedRows(matrix) {
  const cells = matrix?.cells || {};
  const names = Object.keys(cells).sort();
  const buckets = new Map();
  for (const name of names) {
    const office = cellMark(matrix, name, "official");
    const key = [office, ...EDGE.map((role) => cellMark(matrix, name, role))].join("");
    const row = buckets.get(key);
    if (row) row.commands.push(name);
    else
      buckets.set(key, {
        commands: [name],
        office,
        precinct: cellMark(matrix, name, "precinct"),
        party: cellMark(matrix, name, "party"),
        canary: cellMark(matrix, name, "canary"),
        observer: cellMark(matrix, name, "observer"),
        external: cellMark(matrix, name, "external_oracle"),
      });
  }
  return [...buckets.values()];
}
