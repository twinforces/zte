import { flushOnWrite } from "grumpy-react";
import { getAuditSlot } from "./auditTrail.js";

export const SEATS = ["gov", "party-a", "party-b", "civic", "auditor"];

export function partyFor(actor) {
  const a = String(actor || "");
  if (a.includes("party-b") || a.includes("REP")) return "REP";
  if (a.includes("party-a") || a.includes("DEM")) return "DEM";
  return "DEM";
}

export function postCommand(name, actor, body) {
  flushOnWrite("POST");
  const why = String(getAuditSlot().why || "").trim();
  return fetch(`/commands/${name}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      meta: {
        "@type": "ZTE.CommandMeta",
        idempotency_key: crypto.randomUUID(),
        issued_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
        actor_key_id: actor,
        ...(why ? { why } : {}),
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
  const r = await fetch(url, { cache: "no-store", headers });
  const data = await r.json();
  if (!r.ok) {
    throw new Error(data.message || data.code || r.statusText);
  }
  return data.body;
}
