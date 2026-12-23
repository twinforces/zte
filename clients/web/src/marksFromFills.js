/** Local threshold preview. Server occupancy still uses the published knob. */

export function marksFromFills(fills, threshold) {
  const out = {};
  const kn = Number(threshold);
  for (const [oid, frac] of Object.entries(fills || {})) {
    out[oid] = Number(frac) >= kn ? "mark" : "no_mark";
  }
  return out;
}
