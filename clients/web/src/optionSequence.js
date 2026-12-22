/** Lab occupancy glyphs. Same example list as emoji_designer.SLOPPY_EXAMPLE_ALLOW_LIST. */
/** 🐴 Democrat (donkey stand-in), 🐘 Republican. Slot 0 for those parties. */
export const LAB_PARTY_GLYPHS = {
  DEM: "🐴",
  d: "🐴",
  REP: "🐘",
  r: "🐘",
};

export const DESIGNER_GLYPHS = [
  "🐴",
  "🐘",
  "🔺",
  "🔶",
  "🔷",
  "⬛",
  "⬜",
  "⭐",
  "🚗",
  "🚀",
  "🏠",
  "🌳",
  "🍎",
  "🍕",
  "⚽",
  "🔥",
  "💧",
  "⚡",
  "❄️",
  "🔑",
  "💡",
  "🧭",
  "🧩",
  "🧿",
  "🗿",
  "🐶",
  "🐱",
  "🐸",
  "🐙",
  "🦋",
  "🐢",
  "🦕",
  "🎭",
  "🎯",
  "🛡️",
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

export function nextUnusedSequence(usedKeys, lengthOrOpts = 2) {
  const opts =
    typeof lengthOrOpts === "object" && lengthOrOpts != null
      ? lengthOrOpts
      : { length: lengthOrOpts };
  const length = opts.length ?? 2;
  const partyGlyph = LAB_PARTY_GLYPHS[opts.partyId] || null;
  const reserved = new Set(Object.values(LAB_PARTY_GLYPHS));
  const used = new Set(usedKeys);
  for (const pair of sequencePool(length)) {
    if (partyGlyph && pair[0] !== partyGlyph) continue;
    if (!partyGlyph && reserved.has(pair[0])) continue;
    const key = sequenceKey(pair);
    if (!used.has(key)) return pair;
  }
  throw new Error("no unused designer sequence left");
}
