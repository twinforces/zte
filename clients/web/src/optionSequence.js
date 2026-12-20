/** Lab occupancy glyphs. Same example list as emoji_designer.SLOPPY_EXAMPLE_ALLOW_LIST. */
export const DESIGNER_GLYPHS = [
  "💀",
  "👣",
  "🦊",
  "🍕",
  "🚂",
  "🎃",
  "🔑",
  "⚠️",
  "🏁",
];

export function sequencePool(length = 2) {
  const out = [];
  const walk = (cur) => {
    if (cur.length === length) {
      out.push(cur);
      return;
    }
    for (const g of DESIGNER_GLYPHS) {
      if (!cur.includes(g)) walk([...cur, g]);
    }
  };
  walk([]);
  return out;
}

export function parseSequence(text) {
  return String(text || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

export function sequenceKey(glyphs) {
  return (glyphs || []).join(",");
}

export function nextUnusedSequence(usedKeys, length = 2) {
  const used = new Set(usedKeys);
  for (const pair of sequencePool(length)) {
    const key = sequenceKey(pair);
    if (!used.has(key)) return pair;
  }
  throw new Error("no unused designer sequence left");
}
