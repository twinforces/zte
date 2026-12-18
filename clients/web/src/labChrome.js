/** Lab lectures and PLACEHOLDER walls. Projected users never see them.
 *  Append ?lab=1 to turn them back on for implementers.
 */
export function labChrome(search = typeof window !== "undefined" ? window.location.search : "") {
  return new URLSearchParams(search).get("lab") === "1";
}

export function labSuffix(search = typeof window !== "undefined" ? window.location.search : "") {
  return labChrome(search) ? "?lab=1" : "";
}
