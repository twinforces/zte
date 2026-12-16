import { useCallback, useEffect, useState } from "react";
import {
  PASSKEY_DISCLAIMERS,
  b64urlToBuf,
  bufToB64url,
  decodeClientDataJson,
  webauthnAvailable,
} from "./passkeyPlaceholder.js";

const SEATS = ["gov", "party-a", "party-b", "civic", "auditor"];

function postCommand(name, actor, body) {
  return fetch(`/commands/${name}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      meta: {
        "@type": "ZTE.CommandMeta",
        idempotency_key: crypto.randomUUID(),
        issued_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
        actor_key_id: actor,
      },
      body,
    }),
  }).then(async (r) => {
    const data = await r.json();
    if (!r.ok) {
      throw new Error(data.message || data.code || r.statusText);
    }
    return data;
  });
}

function getQuery(name, params, actor) {
  const q = new URLSearchParams(params);
  return fetch(`/queries/${name}${q.toString() ? `?${q}` : ""}`, {
    headers: { "X-ZTE-Actor-Key-Id": actor },
  }).then(async (r) => {
    const data = await r.json();
    if (!r.ok) {
      throw new Error(data.message || data.code || r.statusText);
    }
    return data.body;
  });
}

export default function Official() {
  const [actor, setActor] = useState("gov");
  const [log, setLog] = useState("");
  const [pending, setPending] = useState([]);
  const [given, setGiven] = useState("");
  const [family, setFamily] = useState("");
  const [precinct, setPrecinct] = useState("p1");
  const [recordId, setRecordId] = useState("");
  const [reason, setReason] = useState("moved");
  const [cutoff, setCutoff] = useState("2026-12-16T00:00:00Z");
  const [lookupId, setLookupId] = useState("");
  const [record, setRecord] = useState(null);
  const [mirrorPrecinct, setMirrorPrecinct] = useState("p1");
  const [mirror, setMirror] = useState(null);
  const [passkeyDisclaimers, setPasskeyDisclaimers] = useState(PASSKEY_DISCLAIMERS);

  const note = (msg) => setLog(String(msg));

  const refreshPending = useCallback(async () => {
    try {
      const body = await getQuery("ListPendingProposals", {}, actor);
      setPending(body.proposals || []);
    } catch (e) {
      note(e.message);
    }
  }, [actor]);

  useEffect(() => {
    refreshPending();
  }, [refreshPending]);

  async function onRegister(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("RegisterVoter", actor, {
        "@type": "ZTE.RegisterVoter",
        given_name: given,
        family_name: family,
        precinct_id: precinct,
      });
      note(`pending ${r.proposal_id} (${r.signatures}/${r.m})`);
      await refreshPending();
    } catch (e) {
      note(e.message);
    }
  }

  async function onSoftDelete(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("SoftDeleteVoter", actor, {
        record_id: recordId,
        reason,
      });
      note(`pending ${r.proposal_id} (${r.signatures}/${r.m})`);
      await refreshPending();
    } catch (e) {
      note(e.message);
    }
  }

  async function onEndorse(pid) {
    try {
      const r = await postCommand("EndorsePending", actor, { proposal_id: pid });
      note(`${r.status} ${pid} (${r.signatures}/${r.m})`);
      await refreshPending();
    } catch (e) {
      note(e.message);
    }
  }

  async function onCutoff(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("PublishRollCutoff", actor, { cutoff_at: cutoff });
      note(`cutoff published tx=${r.ledger_tx_id}`);
    } catch (e) {
      note(e.message);
    }
  }

  async function onLookup(ev) {
    ev.preventDefault();
    try {
      setRecord(await getQuery("OfficialVoterRecord", { id: lookupId }, actor));
    } catch (e) {
      setRecord(null);
      note(e.message);
    }
  }

  async function onMirror(ev) {
    ev.preventDefault();
    try {
      setMirror(await getQuery("PrecinctMirror", { precinct_id: mirrorPrecinct }, actor));
    } catch (e) {
      setMirror(null);
      note(e.message);
    }
  }

  async function onBindPasskey() {
    if (!webauthnAvailable()) {
      note("WebAuthn unavailable. PLACEHOLDER still refuses to pretend this is PIV.");
      return;
    }
    try {
      const begin = await postCommand("BeginPasskeyChallenge", actor, {
        placeholder: true,
      });
      if (begin.disclaimers) setPasskeyDisclaimers(begin.disclaimers);
      const cred = await navigator.credentials.create({
        publicKey: {
          challenge: b64urlToBuf(begin.challenge),
          rp: begin.rp,
          user: {
            id: new TextEncoder().encode(`zte-placeholder:${actor}`),
            name: actor,
            displayName: `ZTE PLACEHOLDER seat ${actor} — not PIV`,
          },
          pubKeyCredParams: begin.pub_key_cred_params,
          timeout: begin.timeout_ms,
          authenticatorSelection: {
            residentKey: "preferred",
            userVerification: "preferred",
          },
          attestation: "none",
        },
      });
      const finished = await postCommand("FinishPasskeyRegister", actor, {
        credential_id: bufToB64url(cred.rawId),
        client_data_json: decodeClientDataJson(cred),
      });
      note(
        `PLACEHOLDER bound credential to ${finished.key_id}; signature_verified=${finished.signature_verified}`,
      );
    } catch (e) {
      note(e.message);
    }
  }

  async function onUnlockPasskey() {
    if (!webauthnAvailable()) {
      note("WebAuthn unavailable. PLACEHOLDER still refuses to pretend this is PIV.");
      return;
    }
    try {
      const begin = await postCommand("BeginPasskeyChallenge", actor, {
        placeholder: true,
      });
      if (begin.disclaimers) setPasskeyDisclaimers(begin.disclaimers);
      const cred = await navigator.credentials.get({
        publicKey: {
          challenge: b64urlToBuf(begin.challenge),
          timeout: begin.timeout_ms,
          userVerification: "preferred",
          rpId: begin.rp.id,
        },
      });
      const finished = await postCommand("FinishPasskeyUnlock", actor, {
        credential_id: bufToB64url(cred.rawId),
        client_data_json: decodeClientDataJson(cred),
      });
      if (finished.actor_key_id) setActor(finished.actor_key_id);
      note(
        `PLACEHOLDER unlocked seat ${finished.actor_key_id}; signature_verified=${finished.signature_verified}`,
      );
    } catch (e) {
      note(e.message);
    }
  }

  return (
    <main className="mx-auto max-w-4xl space-y-8 p-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-widest text-amber-400">Official console</p>
          <h1 className="text-3xl font-semibold">Registration</h1>
          <p className="mt-2 text-slate-300">
            3-of-5 co-signature. Soft-delete only. Seat id still stands in for PIV. Phone passkeys
            on this page are a PLACEHOLDER: signatures are not verified.
          </p>
        </div>
        <label className="text-sm">
          Actor seat
          <select
            className="ml-2 rounded-md bg-slate-900 px-2 py-1 ring-1 ring-slate-700"
            value={actor}
            onChange={(e) => setActor(e.target.value)}
          >
            {SEATS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
      </header>

      <p className="text-sm text-emerald-400">{log}</p>

      <section className="rounded-xl border border-amber-700 bg-amber-950/40 p-5 space-y-3">
        <p className="text-xs font-semibold uppercase tracking-widest text-amber-400">
          Passkey PLACEHOLDER — not PIV, not voter login
        </p>
        <ul className="list-disc space-y-1 pl-5 text-sm text-amber-100">
          {passkeyDisclaimers.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
        <p className="text-sm text-amber-200">
          Server field <code>signature_verified</code> is always false. This does not replace FIPS
          201. Ordinary voters never see this ceremony.
        </p>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className="rounded-md bg-amber-600 px-4 py-2 text-sm text-white"
            onClick={onBindPasskey}
          >
            Bind passkey to {actor} (demo)
          </button>
          <button
            type="button"
            className="rounded-md bg-slate-800 px-4 py-2 text-sm text-amber-100 ring-1 ring-amber-700"
            onClick={onUnlockPasskey}
          >
            Unlock with passkey (demo)
          </button>
        </div>
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-medium">Pending proposals</h2>
          <button type="button" className="text-sm text-slate-400" onClick={refreshPending}>
            Refresh
          </button>
        </div>
        <ul className="mt-3 space-y-2 text-sm">
          {pending.length === 0 && <li className="text-slate-500">None</li>}
          {pending.map((p) => (
            <li
              key={p.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-slate-950 p-3"
            >
              <span>
                {p.command_name} {p.signatures}/{p.m} seats {p.signed_seat_ids.join(", ")}
                <span className="block font-mono text-xs text-slate-500">{p.id}</span>
              </span>
              <button
                type="button"
                className="rounded-md bg-emerald-600 px-3 py-1 text-white"
                onClick={() => onEndorse(p.id)}
              >
                Endorse as {actor}
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section className="grid gap-6 md:grid-cols-2">
        <form onSubmit={onRegister} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-medium">Propose registration</h2>
          <input
            className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
            placeholder="given name"
            value={given}
            onChange={(e) => setGiven(e.target.value)}
          />
          <input
            className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
            placeholder="family name"
            value={family}
            onChange={(e) => setFamily(e.target.value)}
          />
          <input
            className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
            placeholder="precinct"
            value={precinct}
            onChange={(e) => setPrecinct(e.target.value)}
          />
          <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
            Propose
          </button>
        </form>

        <form onSubmit={onSoftDelete} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-medium">Propose soft-delete</h2>
          <input
            className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
            placeholder="record id"
            value={recordId}
            onChange={(e) => setRecordId(e.target.value)}
          />
          <input
            className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
            placeholder="reason"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          />
          <button type="submit" className="rounded-md bg-amber-600 px-4 py-2 text-sm text-white">
            Propose valid=false
          </button>
        </form>
      </section>

      <form onSubmit={onCutoff} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
        <h2 className="text-lg font-medium">Publish freeze cutoff</h2>
        <p className="text-sm text-slate-400">Legislative date. Software publishes; it does not invent the number of days.</p>
        <input
          className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
          value={cutoff}
          onChange={(e) => setCutoff(e.target.value)}
        />
        <button type="submit" className="rounded-md bg-slate-100 px-4 py-2 text-sm text-slate-900">
          Publish cutoff
        </button>
      </form>

      <section className="grid gap-6 md:grid-cols-2">
        <form onSubmit={onLookup} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-medium">Official record</h2>
          <input
            className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
            placeholder="record id"
            value={lookupId}
            onChange={(e) => setLookupId(e.target.value)}
          />
          <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
            Lookup
          </button>
          {record && (
            <pre className="overflow-x-auto text-xs text-slate-300">{JSON.stringify(record, null, 2)}</pre>
          )}
        </form>

        <form onSubmit={onMirror} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-medium">Precinct mirror</h2>
          <input
            className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
            value={mirrorPrecinct}
            onChange={(e) => setMirrorPrecinct(e.target.value)}
          />
          <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
            Load mirror
          </button>
          {mirror && (
            <p className="text-sm">
              {mirror.voters?.length || 0} rows, cutoff {mirror.cutoff_at || "none"}
            </p>
          )}
        </form>
      </section>

      <p className="text-xs text-slate-500">
        There is no hard-delete control. That would be a bug.{" "}
        <a className="underline" href="/">
          Public board
        </a>
        {" · "}
        <a className="underline" href="/docs">
          API docs
        </a>
      </p>
    </main>
  );
}
