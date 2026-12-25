/** Ordinary personal view. Must match services/personal-view/viewmodel.py. */

export const ACK_FORBIDDEN = [
  "family_name",
  "given_name",
  "marks",
  "ballot_id",
  "checksum_id",
  "E",
  "U",
  "envelope_secret",
  "printed_code",
];

export function screenFromPersonalStatus(body) {
  if (!body || body["@type"] !== "ZTE.PersonalViewAck") {
    return { error: "not_an_ack" };
  }
  for (const key of ACK_FORBIDDEN) {
    if (Object.prototype.hasOwnProperty.call(body, key)) {
      return { error: "pii_leak", field: key };
    }
  }
  if (body.kind === "participation") {
    return { headline: "You voted. We got it.", at: body.at, note: body.note };
  }
  if (body.kind === "provisional") {
    return { headline: "Provisional. We got it.", at: body.at, note: body.note };
  }
  return { error: "unknown_kind" };
}

export function publicBoard(aggregates, last, first) {
  return {
    active_count: aggregates?.active_count,
    removed_count: aggregates?.removed_count,
    cutoff_at: aggregates?.cutoff_at,
    last_names: last,
    first_names: first,
  };
}

export function softwareFromIdentification(body) {
  if (!body || body["@type"] !== "ZTE.SystemIdentification") {
    return { error: "not_identification" };
  }
  return {
    product: body.product_name || body.product || "ZTE",
    runtime: body.runtime || "",
    ledger: body.ledger || "",
    fabric_version: body.fabric_version || null,
    counters: body.counters || [],
    style_hashes: body.style_hashes || [],
  };
}
