/** Canary personal view. Must match services/personal-view/viewmodel.py. */

export const CANARY_GREETING =
  "Greetings Patriot, thank you for volunteering to vote in public. Here is your ballot";

const CANARY_PII = ["family_name", "given_name", "C", "coupon_c", "envelope_secret"];

export function screenFromCanaryPage(body) {
  if (!body || body["@type"] !== "ZTE.CanaryPage") {
    return { error: "not_a_canary_page" };
  }
  for (const key of CANARY_PII) {
    if (Object.prototype.hasOwnProperty.call(body, key)) {
      return { error: "pii_leak", field: key };
    }
  }
  const recorded = body.recorded;
  if (!Array.isArray(recorded) || recorded.length === 0) {
    return { error: "missing_record" };
  }
  const contests = [];
  const index = {};
  for (const item of recorded) {
    const contest = item?.contest;
    const option = item?.option;
    const state = item?.state;
    if (!contest || !option || (state !== "mark" && state !== "no_mark")) {
      return { error: "bad_record" };
    }
    if (!(contest in index)) {
      index[contest] = contests.length;
      contests.push({ name: contest, options: [] });
    }
    contests[index[contest]].options.push({ name: option, marked: state === "mark" });
  }
  return {
    greeting: CANARY_GREETING,
    revealed_at: body.revealed_at,
    contests,
    image_asset: body.image_asset,
  };
}
