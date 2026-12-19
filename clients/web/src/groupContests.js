/** Nest contests by geography, then by closed-primary party when that splits a place. */

export const PARTY_LABEL = {
  all: "All voters",
  DEM: "Democrat",
  REP: "Republican",
  NAV: "Non-affiliated",
};

export function contestLocation(contest) {
  const name = contest?.name || "";
  if (/^precinct committee person/i.test(name)) {
    return "Precinct committee person";
  }
  const loc = (contest?.group || contest?.jurisdiction || "").trim();
  if (loc && !/^\d+$/.test(loc)) return loc;
  const section = (contest?.section || "").trim();
  const low = section.toLowerCase();
  if (low === "federal" || low === "federal offices") return "Federal offices";
  if (low.includes("nonpartisan")) return "Nonpartisan offices";
  if (low.includes("partisan")) return "Partisan state offices";
  if (low.includes("county")) return "County offices";
  if (low.includes("city")) return "City offices";
  return section || "County-wide";
}

export function contestPartyKey(contest) {
  const ids = contest?.PrimaryPartyIds || [];
  if (!ids.length) return "all";
  return ids.map((p) => String(p).trim().toUpperCase()).join(",");
}

export function contestPartyLabel(key) {
  return PARTY_LABEL[key] || key;
}

function locRank(name) {
  if (name === "County-wide") return [0, name];
  if (/^precinct committee/i.test(name)) return [2, name];
  return [1, name];
}

function partyRank(key) {
  const known = { all: 0, DEM: 1, REP: 2, NAV: 3 };
  return [known[key] ?? 9, key];
}

export function groupContests(contests) {
  const buckets = new Map();
  for (const c of contests || []) {
    const loc = contestLocation(c);
    if (!buckets.has(loc)) buckets.set(loc, new Map());
    const parties = buckets.get(loc);
    const pk = contestPartyKey(c);
    if (!parties.has(pk)) parties.set(pk, []);
    parties.get(pk).push(c);
  }
  return [...buckets.entries()]
    .sort((a, b) => {
      const [ar, an] = locRank(a[0]);
      const [br, bn] = locRank(b[0]);
      return ar - br || an.localeCompare(bn);
    })
    .map(([location, parties]) => {
      const partyRows = [...parties.entries()]
        .sort((a, b) => {
          const [ar, an] = partyRank(a[0]);
          const [br, bn] = partyRank(b[0]);
          return ar - br || an.localeCompare(bn);
        })
        .map(([party, items]) => ({
          party,
          label: contestPartyLabel(party),
          contests: items,
        }));
      return {
        location,
        parties: partyRows,
        count: partyRows.reduce((n, p) => n + p.contests.length, 0),
      };
    });
}
