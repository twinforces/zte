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

export function getQuery(name, params, actor) {
  const q = new URLSearchParams(params);
  return fetch(`/queries/${name}${q.toString() ? `?${q}` : ""}`, {
    cache: "no-store",
    headers: { "X-ZTE-Actor-Key-Id": actor },
  }).then(async (r) => {
    const data = await r.json();
    if (!r.ok) {
      throw new Error(data.message || data.code || r.statusText);
    }
    return data.body;
  });
}
