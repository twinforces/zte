/**
 * SkyControl TableHelper: a list of key paths is a typed table.
 * Pencil copies those paths onto a form model (working copy, not a SQL update).
 */
import { setValueForKeyPath, valueForKeyPath } from "./keyPath.js";

export function normalizeKeyPath(spec) {
  if (typeof spec === "string") return { key: spec, path: spec };
  return {
    key: spec.key,
    path: spec.path || spec.key,
    title: spec.title,
    field: spec.field,
    fallback: spec.fallback,
  };
}

/** Column defs for DataTable from key paths + optional clerk field map. */
export function columnsFromKeyPaths(keyPaths, fields = {}) {
  return (keyPaths || []).map((spec) => {
    const { key, path, title, field, fallback } = normalizeKeyPath(spec);
    const f = field || fields[key];
    return {
      key: path,
      title: title || f?.label || key,
      field: f,
      fallback,
    };
  });
}

/** Copy listed paths off a row onto a plain object (pencil → form). */
export function pickKeyPaths(row, keyPaths) {
  const out = {};
  for (const spec of keyPaths || []) {
    const { key, path } = normalizeKeyPath(spec);
    let v = valueForKeyPath(row, path);
    if (v == null && path !== key) v = valueForKeyPath(row, key);
    if (v == null && typeof spec === "object" && spec.fallback) {
      v = spec.fallback(row);
    }
    setValueForKeyPath(out, key, v);
  }
  return out;
}
