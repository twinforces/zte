/** Paths under Vite `base` (live `/`, Pages `/zte/app/`). */

export function pagesBase() {
  if (typeof import.meta !== "undefined" && import.meta.env && import.meta.env.BASE_URL) {
    return import.meta.env.BASE_URL;
  }
  return "/";
}

export function isStaticDemo() {
  return Boolean(
    typeof import.meta !== "undefined" &&
      import.meta.env &&
      import.meta.env.VITE_STATIC_DEMO === "1",
  );
}

export function appHref(path, { base = pagesBase(), search = "" } = {}) {
  const raw = String(path == null ? "/" : path);
  let pathname = raw;
  let extra = "";
  const qi = raw.indexOf("?");
  if (qi >= 0) {
    pathname = raw.slice(0, qi);
    extra = raw.slice(qi);
  }
  const root = base.endsWith("/") ? base : `${base}/`;
  const p = pathname.replace(/^\//, "");
  const q =
    extra ||
    (search ? (String(search).startsWith("?") ? String(search) : `?${search}`) : "");
  return `${root}${p}${q}`;
}

export function objectSrc(sha) {
  if (isStaticDemo()) return appHref("objects/sheet.png");
  return `/objects/${encodeURIComponent(sha)}`;
}

export function cropSrc(id) {
  if (isStaticDemo()) return appHref("objects/sheet.png");
  return `/writein-crops/${encodeURIComponent(id)}`;
}

export function sheetPngHref({ base = pagesBase(), origin = "" } = {}) {
  const path = appHref("objects/sheet.png", { base });
  if (!origin) return path;
  return `${String(origin).replace(/\/$/, "")}${path}`;
}
