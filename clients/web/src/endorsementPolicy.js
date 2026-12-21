/** Clerk copy from GET /queries/CommandMatrix. Do not hardcode m/n. */

export function pendingLabel(policy) {
  const m = policy?.m;
  const n = policy?.n;
  if (m == null || n == null) {
    return "pending seat signatures";
  }
  return `⏳ ${m} of ${n} seat signatures`;
}

export function legendLine(legend) {
  const order = ["pending", "live", "gov", "refuse"];
  return order
    .map((key) => {
      const item = legend?.[key];
      if (!item?.emoji) return "";
      return `${item.emoji} ${item.label}`;
    })
    .filter(Boolean)
    .join(" · ");
}
