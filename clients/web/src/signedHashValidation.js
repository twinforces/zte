/** Clerk and public glass for VVSG 2.0 TA3.2-E. Hex only. Empty binary is Don't Know. */

export const DONT_KNOW_BINARY = "Don't Know";

export function panelFromSignedHash(body) {
  if (!body || body["@type"] !== "ZTE.SignedHashValidation") {
    return { error: "not_signed_hash" };
  }
  const report = body.report_sha256;
  if (!report || typeof report !== "string" || report.length !== 64) {
    return { error: "missing_report" };
  }
  return {
    standard: body.standard || "VVSG 2.0 TA3.2-E",
    report_sha256: report,
    dont_know_binaries: body.dont_know_binaries || [],
    note: body.note || "",
    components: body.components || [],
  };
}

export function binaryLabel(hex) {
  return hex || DONT_KNOW_BINARY;
}
