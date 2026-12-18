import { useCallback, useEffect, useState } from "react";
import { labChrome } from "./labChrome.js";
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
    cache: "no-store",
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
  const [contestName, setContestName] = useState("Mayor");
  const [contestKind, setContestKind] = useState("candidate_office");
  const [contestWriteIn, setContestWriteIn] = useState(false);
  const [contestBreakBefore, setContestBreakBefore] = useState(false);
  const [contestKeepTogether, setContestKeepTogether] = useState(true);
  const [contestGroup, setContestGroup] = useState("");
  const [contestDividerAfter, setContestDividerAfter] = useState(false);
  const [optionContestId, setOptionContestId] = useState("");
  const [optionName, setOptionName] = useState("");
  const [optionParty, setOptionParty] = useState("a");
  const [optionSeq, setOptionSeq] = useState("🦊,💀");
  const [contests, setContests] = useState([]);
  const [preview, setPreview] = useState(null);
  const [ballotPng, setBallotPng] = useState(null);
  const [ballotPrecinct, setBallotPrecinct] = useState("p1");
  const [printCode, setPrintCode] = useState("U-PREVIEW");
  const [publishedId, setPublishedId] = useState("");

  const note = (msg) => setLog(String(msg));

  const refreshPending = useCallback(async () => {
    try {
      const body = await getQuery("ListPendingProposals", {}, actor);
      setPending(body.proposals || []);
    } catch (e) {
      note(e.message);
    }
  }, [actor]);

  const refreshContests = useCallback(async () => {
    try {
      const body = await getQuery("ListContests", {}, actor);
      setContests(body.contests || []);
    } catch (e) {
      note(e.message);
    }
  }, [actor]);

  const refreshBallot = useCallback(async () => {
    try {
      const q = { printed_code: printCode || "U-PREVIEW", precinct_id: ballotPrecinct };
      const face = await getQuery("BallotFacePreview", q, actor);
      setPreview(face);
      const r = await fetch(
        `/preview/ballot.png?printed_code=${encodeURIComponent(printCode || "U-PREVIEW")}&precinct_id=${encodeURIComponent(ballotPrecinct)}`,
        {
        cache: "no-store",
        headers: { "X-ZTE-Actor-Key-Id": actor },
      },
      );
      if (!r.ok) {
        setBallotPng((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          return null;
        });
        const err = await r.json().catch(() => ({}));
        note(err.message || "layout preview failed");
        return;
      }
      const blob = await r.blob();
      setBallotPng((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return URL.createObjectURL(blob);
      });
    } catch (e) {
      setPreview(null);
      setBallotPng((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return null;
      });
      note(e.message);
    }
  }, [actor, ballotPrecinct, printCode]);

  useEffect(() => {
    refreshPending();
    refreshContests();
  }, [refreshPending, refreshContests]);

  useEffect(() => {
    refreshBallot();
  }, [refreshBallot, contests]);

  useEffect(() => {
    return () => {
      if (ballotPng) URL.revokeObjectURL(ballotPng);
    };
  }, [ballotPng]);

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
      await refreshContests();
    } catch (e) {
      note(e.message);
    }
  }

  async function onDefineContest(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("DefineContest", actor, {
        name: contestName.trim() || undefined,
        kind: contestKind,
        vote_for: 1,
        write_in: contestWriteIn,
        break_before: contestBreakBefore,
        keep_together: contestKeepTogether,
        group: contestGroup || undefined,
        divider_after: contestDividerAfter,
      });
      note(`contest ${r.status} ${r.contest_id}`);
      await refreshContests();
    } catch (e) {
      note(e.message);
    }
  }

  async function onDefineOption(ev) {
    ev.preventDefault();
    try {
      const sequence = optionSeq
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const r = await postCommand("DefineOption", actor, {
        contest_id: optionContestId,
        name: optionName.trim() || undefined,
        party_id: optionParty,
        sequence,
      });
      note(`option ${r.status} ${r.name || r.option_id}`);
      await refreshContests();
    } catch (e) {
      note(e.message);
    }
  }

  async function onIssueSheet() {
    try {
      const r = await postCommand("IssueBallotSheet", actor, {
        precinct_id: ballotPrecinct,
      });
      setPrintCode(r.printed_code);
      note(
        `issued ${r.printed_code} · ${r.page_count} sheet(s) · ${r.signature_alg} placeholder`,
      );
    } catch (e) {
      note(e.message);
    }
  }

  async function onPublishDefinition() {
    try {
      const r = await postCommand("PublishBallotDefinition", actor, {
        precinct_id: ballotPrecinct,
      });
      setPublishedId(r.definition_id);
      note(`published ${r.status} ${r.definition_id} ${r.page_count} sheets`);
    } catch (e) {
      note(e.message);
    }
  }

  async function onAssignStyle(contestId) {
    try {
      const r = await postCommand("AssignStyleContest", actor, {
        precinct_id: ballotPrecinct,
        contest_id: contestId,
        break_before: contestBreakBefore,
        keep_together: contestKeepTogether,
        group: contestGroup || undefined,
        divider_after: contestDividerAfter,
      });
      note(`style ${r.status} ${ballotPrecinct} ${r.assignment_id}`);
      await refreshBallot();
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
    <main className="mx-auto max-w-6xl space-y-8 p-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-widest text-amber-400">Official console</p>
          <h1 className="text-3xl font-semibold">Registration</h1>
          {labChrome() && (
            <p className="mt-2 text-slate-300">
              Roll mutations are 3-of-5. Ballot definition is a government clerk task. Voters are
              VRI; candidates, initiatives, and propositions are election definition. Seat id still
              stands in for PIV.
            </p>
          )}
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

      {labChrome() && log ? <p className="text-sm text-emerald-400">{log}</p> : null}

      {labChrome() && (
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
      )}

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

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-medium">Ballot definition</h2>
          <div className="flex items-center gap-2">
            <input
              className="w-28 rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
              placeholder="precinct"
              value={ballotPrecinct}
              onChange={(e) => setBallotPrecinct(e.target.value)}
            />
            <button type="button" className="text-sm text-slate-400" onClick={refreshBallot}>
              Refresh face
            </button>
          </div>
        </div>
        {labChrome() && (
        <p className="text-sm text-slate-400">
          Not the voter roll. Government seat only. Layout packs as many races as will fit on
          each letter sheet, then paginates. Publish freezes the style (cached page); print
          layers QR and U. Local measures belong on some precincts only, so hints and pagination
          are per precinct style. Write-in ovals are occupancy; handwriting is a later count
          crop, not optical character recognition. Other seats get 403.
        </p>
        )}
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-3">
        <ul className="space-y-2 text-sm">
          {contests.length === 0 && <li className="text-slate-500">No accepted contests</li>}
          {contests.map((c) => (
            <li key={c.id} className="rounded-md bg-slate-950 p-3">
              <button
                type="button"
                className="text-left"
                onClick={() => setOptionContestId(c.id)}
              >
                <span className={c.valid ? "" : "text-slate-500 line-through"}>
                  {c.kind} · {c.name}
                  {c.write_in ? " · write-in" : ""}
                  {c.group ? ` · ${c.group}` : ""}
                </span>
                <span className="block font-mono text-xs text-slate-500">{c.id}</span>
              </button>
              {c.valid && (
                <button
                  type="button"
                  className="mt-2 text-xs text-emerald-400"
                  onClick={() => onAssignStyle(c.id)}
                >
                  Put on {ballotPrecinct}
                </button>
              )}
              <ul className="mt-1 text-slate-300">
                {(c.options || []).map((o) => (
                  <li key={o.id}>
                    {o.name} {(o.sequence || []).join(" ")}
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
        {preview && (
          <p className="text-sm text-slate-300">
            {(preview.faces || []).reduce(
              (n, f) => n + (f.selection_regions || []).length,
              0,
            )}{" "}
            ovals, {preview.page_count || 1} sheet{preview.page_count === 1 ? "" : "s"}, U{" "}
            {preview.printed_code}
            {publishedId ? ` · published ${publishedId}` : ""}
          </p>
        )}
        <div className="flex flex-wrap items-end gap-2">
          <input
            className="w-72 rounded-md bg-slate-950 px-2 py-1 font-mono text-sm ring-1 ring-slate-700"
            placeholder="printed code"
            value={printCode}
            onChange={(e) => setPrintCode(e.target.value)}
          />
          <button
            type="button"
            className="rounded-md bg-slate-800 px-3 py-1 text-xs text-slate-200"
            onClick={async () => {
              try {
                const body = await getQuery("NextPrintedCode", {}, actor);
                setPrintCode(body.printed_code);
              } catch (e) {
                note(e.message);
              }
            }}
          >
            Random U
          </button>
          <button
            type="button"
            className="rounded-md bg-emerald-700 px-3 py-1 text-xs text-white"
            onClick={onIssueSheet}
          >
            Issue signed U
          </button>
          <button
            type="button"
            className="rounded-md bg-slate-100 px-3 py-1 text-sm text-slate-900"
            onClick={onPublishDefinition}
          >
            Publish definition
          </button>
          <a
            className="text-xs text-emerald-400"
            href={`/export/ballot-definition.yaml?precinct_id=${encodeURIComponent(ballotPrecinct)}`}
            onClick={(ev) => {
              ev.preventDefault();
              fetch(
                `/export/ballot-definition.yaml?precinct_id=${encodeURIComponent(ballotPrecinct)}`,
                { headers: { "X-ZTE-Actor-Key-Id": actor }, cache: "no-store" },
              )
                .then(async (r) => {
                  if (!r.ok) {
                    const err = await r.json().catch(() => ({}));
                    throw new Error(err.message || "export failed");
                  }
                  const blob = await r.blob();
                  const url = URL.createObjectURL(blob);
                  const link = document.createElement("a");
                  link.href = url;
                  link.download = `ballot-${ballotPrecinct}.yaml`;
                  link.click();
                  URL.revokeObjectURL(url);
                })
                .catch((e) => note(e.message));
            }}
          >
            YAML forest
          </a>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <form onSubmit={onDefineContest} className="space-y-3">
            <div className="flex gap-2">
              <input
                className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
                placeholder={
                  contestKind === "candidate_office"
                    ? "contest name"
                    : "measure title, or blank for a poem line"
                }
                value={contestName}
                onChange={(e) => setContestName(e.target.value)}
              />
              {contestKind !== "candidate_office" && (
                <button
                  type="button"
                  className="shrink-0 rounded-md bg-slate-800 px-3 py-2 text-xs text-slate-200"
                  onClick={async () => {
                    try {
                      const body = await getQuery("NextMeasureLine", {}, actor);
                      setContestName(body.name);
                    } catch (e) {
                      note(e.message);
                    }
                  }}
                >
                  Poem line
                </button>
              )}
            </div>
            <select
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              value={contestKind}
              onChange={(e) => setContestKind(e.target.value)}
            >
              <option value="candidate_office">candidate office</option>
              <option value="initiative">initiative</option>
              <option value="proposition">proposition</option>
            </select>
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="group label (optional)"
              value={contestGroup}
              onChange={(e) => setContestGroup(e.target.value)}
            />
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={contestWriteIn}
                onChange={(e) => setContestWriteIn(e.target.checked)}
              />
              Allow write-in
            </label>
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={contestBreakBefore}
                onChange={(e) => setContestBreakBefore(e.target.checked)}
              />
              Start on a new sheet
            </label>
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={contestKeepTogether}
                onChange={(e) => setContestKeepTogether(e.target.checked)}
              />
              Keep contest together
            </label>
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={contestDividerAfter}
                onChange={(e) => setContestDividerAfter(e.target.checked)}
              />
              Divider after
            </label>
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Add contest
            </button>
          </form>
          <form onSubmit={onDefineOption} className="space-y-3">
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="contest id"
              value={optionContestId}
              onChange={(e) => setOptionContestId(e.target.value)}
            />
            <div className="flex gap-2">
              <input
                className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
                placeholder="option name, or blank for a clone name"
                value={optionName}
                onChange={(e) => setOptionName(e.target.value)}
              />
              <button
                type="button"
                className="shrink-0 rounded-md bg-slate-800 px-3 py-2 text-xs text-slate-200"
                onClick={async () => {
                  try {
                    const body = await getQuery("NextCloneName", {}, actor);
                    setOptionName(body.name);
                  } catch (e) {
                    note(e.message);
                  }
                }}
              >
                Clone name
              </button>
            </div>
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="party id"
              value={optionParty}
              onChange={(e) => setOptionParty(e.target.value)}
            />
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="emoji sequence party,candidate"
              value={optionSeq}
              onChange={(e) => setOptionSeq(e.target.value)}
            />
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Add option
            </button>
          </form>
        </div>
          </div>
          <div className="min-h-[24rem] overflow-auto rounded-md bg-white p-2">
            {ballotPng ? (
              <img
                src={ballotPng}
                alt="Ballot face from current contests"
                className="mx-auto h-auto w-full max-w-full"
              />
            ) : (
              <p className="p-6 text-sm text-slate-600">
                Face failed to load. Empty definitions still paint fiducials and QR.
              </p>
            )}
          </div>
        </div>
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
          <h2 className="text-lg font-medium">Propose removal</h2>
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
            Propose removal
          </button>
        </form>
      </section>

      <form onSubmit={onCutoff} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
        <h2 className="text-lg font-medium">Publish freeze cutoff</h2>
        {labChrome() && (
          <p className="text-sm text-slate-400">
            Legislative date. Software publishes; it does not invent the number of days.
          </p>
        )}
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
          {record && labChrome() && (
            <pre className="overflow-x-auto text-xs text-slate-300">{JSON.stringify(record, null, 2)}</pre>
          )}
          {record && !labChrome() && (
            <dl className="text-sm space-y-1">
              <div>
                <dt className="text-slate-400">Name</dt>
                <dd>
                  {record.given_name} {record.family_name}
                </dd>
              </div>
              <div>
                <dt className="text-slate-400">Precinct</dt>
                <dd>{record.precinct_id}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Status</dt>
                <dd>{record.valid === false ? "removed" : "active"}</dd>
              </div>
            </dl>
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

      {labChrome() ? (
        <p className="text-xs text-slate-500">
          There is no hard-delete control. That would be a bug.{" "}
          <a className="underline" href="/?lab=1">
            Public board
          </a>
          {" · "}
          <a className="underline" href="/docs">
            API docs
          </a>
        </p>
      ) : (
        <p className="text-xs text-slate-500">
          <a className="underline" href="/">
            Public board
          </a>
        </p>
      )}
    </main>
  );
}
