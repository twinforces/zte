/** Client copy of the passkey PLACEHOLDER. Not PIV. Signatures are not verified. */

export const PASSKEY_DISCLAIMERS = [
  "PLACEHOLDER. This is not FIPS 201 Personal Identity Verification (PIV).",
  "PLACEHOLDER. WebAuthn assertion signatures are NOT verified in this stub.",
  "PLACEHOLDER. Not a voter login. Ordinary personal view stays ACK-only.",
  "PLACEHOLDER. Does not replace NSA-evaluated hardware for high-assurance writers.",
  "PLACEHOLDER. Platform-synced passkeys (iCloud Keychain, Google Password Manager) are a different threat model than a FIPS token.",
  "PLACEHOLDER. This is not the W3C Digital Credentials API (mDL). Do not mix them.",
  "PLACEHOLDER. Enrollment of a real writer key remains PIV plus the published command matrix. This only binds a credential id to an already enrolled seat for local demo.",
];

export function b64urlToBuf(text) {
  const pad = "=".repeat((4 - (text.length % 4)) % 4);
  const b64 = (text + pad).replace(/-/g, "+").replace(/_/g, "/");
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i += 1) out[i] = bin.charCodeAt(i);
  return out.buffer;
}

export function bufToB64url(buf) {
  const bytes = new Uint8Array(buf);
  let s = "";
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function decodeClientDataJson(cred) {
  return new TextDecoder().decode(cred.response.clientDataJSON);
}

export function webauthnAvailable() {
  return typeof navigator !== "undefined" && !!navigator.credentials?.create;
}
