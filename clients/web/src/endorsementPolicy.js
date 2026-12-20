/** Clerk copy from GET /queries/CommandMatrix. Do not hardcode m/n. */

export function pendingLabel(policy) {
  const m = policy?.m;
  const n = policy?.n;
  if (m == null || n == null) {
    return "pending seat signatures";
  }
  return `${m} of ${n} seat signatures`;
}
