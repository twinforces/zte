/** Clerk sign-off for config drift. Buttons, not auto-heal. */

export function canSignOff(probe) {
  return probe?.status === "disagreed" && !probe?.sign_off;
}

export function acceptLabel() {
  return "Accept this config";
}

export function refuseLabel() {
  return "Refuse this config";
}
