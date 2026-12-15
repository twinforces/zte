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
