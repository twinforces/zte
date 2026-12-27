/** Static Pages walkthrough: canned GET queries, alert on writes. */

import { isStaticDemo, sheetPngHref } from "./appHref.js";
import { demoFixtures, lookupFixture } from "./demoFixtures.js";

export const DEMO_ALERT = "(this is just a demo)";
export const DEMO_ENVIRONMENT_HEADER = "DEMO ENVIRONMENT ONLY (NO CRYPTO LEDGER)";

export function queryNameFromPath(pathname) {
  const m = String(pathname || "").match(/\/queries\/([^/?#]+)/);
  return m ? decodeURIComponent(m[1]) : null;
}

export function isWriteMethod(method) {
  const m = String(method || "GET").toUpperCase();
  return m !== "GET" && m !== "HEAD" && m !== "OPTIONS";
}

export function demoDecision({ method, pathname }) {
  if (isWriteMethod(method)) return { kind: "write" };
  if (queryNameFromPath(pathname)) return { kind: "query" };
  const path = String(pathname || "");
  if (
    /\/objects\//.test(path) ||
    /\/writein-crops\//.test(path) ||
    /\/preview\//.test(path)
  ) {
    return { kind: "media" };
  }
  if (/\/export\//.test(path)) return { kind: "export" };
  return { kind: "passthrough" };
}

function requestUrl(input) {
  if (typeof input === "string") return input;
  if (input && typeof input.url === "string") return input.url;
  return String(input);
}

function requestMethod(input, init) {
  if (init && init.method) return init.method;
  if (input && typeof input !== "string" && input.method) return input.method;
  return "GET";
}

function jsonResponse(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
    },
  });
}

export async function handleDemoRequest(input, init, opts = {}) {
  const origFetch = opts.origFetch;
  const alertFn = opts.alertFn || ((msg) => globalThis.alert?.(msg));
  const fixtures = opts.fixtures || demoFixtures;
  const url = requestUrl(input, init);
  const method = requestMethod(input, init);
  const parsed = new URL(url, "https://twinforces.github.io");
  const decision = demoDecision({ method, pathname: parsed.pathname });
  if (decision.kind === "write") {
    alertFn(DEMO_ALERT);
    return jsonResponse(403, { code: "demo_readonly", message: DEMO_ALERT });
  }
  if (decision.kind === "query") {
    const name = queryNameFromPath(parsed.pathname);
    const found = lookupFixture(name, parsed.searchParams, fixtures);
    if (found.error) {
      return jsonResponse(found.status || 400, {
        code: found.code,
        message: found.message,
      });
    }
    return jsonResponse(200, {
      as_of: "2026-11-03T20:00:00Z",
      body: found.body,
    });
  }
  if (decision.kind === "media") {
    const sheet =
      opts.sheetUrl ||
      sheetPngHref({
        origin: typeof window !== "undefined" ? window.location.origin : "",
      });
    return origFetch(sheet, { cache: "no-store" });
  }
  if (decision.kind === "export") {
    if (parsed.pathname.endsWith(".json")) {
      return jsonResponse(200, {
        "@type": "ZTE.BallotDefinitionShopPackage",
        note: DEMO_ALERT,
      });
    }
    return new Response("# (this is just a demo)\ntitle: ZTE Pages walkthrough\n", {
      status: 200,
      headers: {
        "Content-Type": "text/yaml; charset=utf-8",
        "Cache-Control": "no-store",
      },
    });
  }
  return origFetch(input, init);
}

export function installStaticDemo(opts = {}) {
  if (!isStaticDemo() && !opts.force) return null;
  const origFetch = (opts.fetchImpl || globalThis.fetch).bind(globalThis);
  const demoFetch = (input, init) =>
    handleDemoRequest(input, init, { ...opts, origFetch });
  globalThis.fetch = demoFetch;
  return demoFetch;
}
