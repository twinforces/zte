/** Prefix match on names humans already typed. Not OCR. */

export function normalizeTypedName(raw) {
  return String(raw || "")
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
}

export function suggestTypedNames(query, catalog, limit = 8) {
  const q = normalizeTypedName(query);
  const seen = [];
  for (const name of catalog || []) {
    const n = String(name || "").trim();
    if (!n || seen.includes(n)) continue;
    if (!q || normalizeTypedName(n).startsWith(q)) seen.push(n);
    if (seen.length >= limit) break;
  }
  return seen;
}
