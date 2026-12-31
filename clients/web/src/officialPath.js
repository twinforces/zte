/** Clerk desks live under /official. Nested paths, no router library. */

export function officialDesk(pathname = typeof window !== "undefined" ? window.location.pathname : "") {
  const p = String(pathname).replace(/\/$/, "") || "/";
  if (p.endsWith("/official/register")) return "register";
  if (p.endsWith("/official/create")) return "create";
  if (p.endsWith("/official/ballotdesign")) return "ballotdesign";
  if (p.endsWith("/official/clerks")) return "clerks";
  if (p.endsWith("/official/cure")) return "cure";
  if (p.endsWith("/official/inventory")) return "inventory";
  if (p.endsWith("/official/marks")) return "marks";
  if (p.endsWith("/official/proofing")) return "proofing";
  if (p.endsWith("/official/schema")) return "schema";
  if (p.endsWith("/official/config")) return "config";
  if (p.endsWith("/official/hardware")) return "hardware";
  if (p.endsWith("/official/checklists")) return "checklists";
  if (p.endsWith("/official")) return "hub";
  return null;
}
