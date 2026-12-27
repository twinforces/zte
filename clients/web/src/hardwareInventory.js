/** VVSG 14.3-C / CM-8 walk fields. Photo hash is evidence. Do not OCR. */

export const WALK_FIELDS = [
  ["product", "Product"],
  ["manufacturer", "Manufacturer"],
  ["model", "Model"],
  ["version", "Version"],
  ["platform", "Platform"],
  ["serial", "Serial"],
  ["location", "Location"],
  ["owner", "Owner"],
  ["firmware", "Firmware"],
  ["sysDescr", "sysDescr"],
  ["sysObjectID", "sysObjectID"],
];

export function dontKnowFirmwareLabel() {
  return "Don't Know";
}

export function factsFromWalk(fields, pngSha256) {
  const facts = {};
  for (const [key] of WALK_FIELDS) {
    const text = String(fields[key] || "").trim();
    if (text) facts[key] = text;
  }
  const hash = String(pngSha256 || "").trim();
  if (hash) facts.png_sha256 = hash;
  return facts;
}

export async function sha256Hex(bytes) {
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function hardwareFromInventory(body) {
  if (!body || body["@type"] !== "ZTE.HardwareInventory") {
    return { error: "not_hardware_inventory" };
  }
  return {
    standard: body.standard || "",
    item_count: body.item_count || 0,
    items: body.items || [],
  };
}
