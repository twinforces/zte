/** Key-value coding: late-bind form fields to in-memory objects. */

export function valueForKey(obj, key) {
  if (obj == null) return null;
  if (key === "this") return obj;
  const getter = "get" + key.charAt(0).toUpperCase() + key.slice(1);
  if (typeof obj[getter] === "function") return obj[getter]();
  if (Array.isArray(obj) && /^@-?\d+$/.test(String(key))) {
    return obj[Number(String(key).slice(1))];
  }
  const v = obj[key];
  if (typeof v === "function") return v.call(obj);
  return v ?? null;
}

export function valueForKeyPath(obj, keyPath) {
  if (obj == null || keyPath == null) return null;
  const bits = String(keyPath).split(".");
  let cur = obj;
  for (const bit of bits) {
    cur = valueForKey(cur, bit);
    if (cur == null) return null;
  }
  return cur;
}

export function setValueForKey(obj, key, value) {
  const setter = "set" + key.charAt(0).toUpperCase() + key.slice(1);
  if (typeof obj[setter] === "function") {
    obj[setter](value);
    return obj;
  }
  obj[key] = value;
  return obj;
}

export function setValueForKeyPath(obj, keyPath, value) {
  const bits = String(keyPath).split(".");
  if (bits.length === 1) return setValueForKey(obj, bits[0], value);
  const last = bits.pop();
  let cur = obj;
  for (const bit of bits) {
    let next = valueForKey(cur, bit);
    if (next == null || typeof next !== "object") {
      next = {};
      setValueForKey(cur, bit, next);
    }
    cur = next;
  }
  return setValueForKey(cur, last, value);
}

/** Immutable set for React state. */
export function patchKeyPath(obj, keyPath, value) {
  const next = { ...obj };
  setValueForKeyPath(next, keyPath, value);
  return next;
}
