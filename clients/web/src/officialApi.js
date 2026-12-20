export const SEATS = ["gov", "party-a", "party-b", "civic", "auditor"];

export function postCommand(name, actor, body) {
  return fetch(`/commands/${name}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      meta: {
        "@type": "ZTE.CommandMeta",
        idempotency_key: crypto.randomUUID(),
        issued_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
        actor_key_id: actor,
      },
      body,
    }),
  }).then(async (r) => {
    const data = await r.json();
    if (!r.ok) {
      throw new Error(data.message || data.code || r.statusText);
    }
    return data;
  });
}

export async function getQuery(name, params, actor) {
  const seat = actor == null ? "" : String(actor).trim();
  if (!seat) {
    throw new Error("official query needs an actor seat");
  }
  const q = new URLSearchParams(params || {});
  const url = `/queries/${name}${q.toString() ? `?${q}` : ""}`;
  const headers = new Headers();
  headers.set("X-ZTE-Actor-Key-Id", seat);
  let last = null;
  for (let i = 0; i < 2; i++) {
    const r = await fetch(url, { cache: "no-store", headers });
    const text = await r.text();
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      last = new Error(text.slice(0, 80) || r.statusText);
      continue;
    }
    if (!r.ok) {
      last = new Error(data.message || data.code || r.statusText);
      if (r.status === 401 && i === 0) continue;
      throw last;
    }
    return data.body;
  }
  throw last;
}
