import { useCallback, useEffect, useState } from "react";
import { labChrome } from "./labChrome.js";
import { getQuery, postCommand } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import PendingInbox from "./PendingInbox.jsx";

export default function RegisterDesk({ actor, setActor, log, note }) {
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

  const refreshPending = useCallback(async () => {
    try {
      const body = await getQuery("ListPendingProposals", {}, actor);
      setPending(body.proposals || []);
    } catch (e) {
      note(e.message);
    }
  }, [actor, note]);

  useEffect(() => {
    refreshPending();
  }, [refreshPending]);

  async function onEndorse(pid) {
    try {
      const r = await postCommand("EndorsePending", actor, { proposal_id: pid });
      note(`${r.status} ${pid} (${r.signatures}/${r.m})`);
      await refreshPending();
    } catch (e) {
      note(e.message);
    }
  }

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

  async function onCorrect(ev) {
    ev.preventDefault();
    if (!recordId) {
      note("Look up a record first. Correction is a new line, not an in-place edit.");
      return;
    }
    try {
      const gone = await postCommand("SoftDeleteVoter", actor, {
        record_id: recordId,
        reason: reason || "correction",
      });
      const next = await postCommand("RegisterVoter", actor, {
        "@type": "ZTE.RegisterVoter",
        given_name: given,
        family_name: family,
        precinct_id: precinct,
      });
      note(
        `correction pending remove ${gone.proposal_id} and add ${next.proposal_id}`,
      );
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
      const rec = await getQuery("OfficialVoterRecord", { id: lookupId }, actor);
      setRecord(rec);
      setRecordId(lookupId);
      if (rec.given_name) setGiven(rec.given_name);
      if (rec.family_name) setFamily(rec.family_name);
      if (rec.precinct_id) setPrecinct(rec.precinct_id);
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

  return (
    <OfficialShell desk="register" title="Registration desk" actor={actor} setActor={setActor} log={log}>
      <PendingInbox
        pending={pending}
        actor={actor}
        onRefresh={refreshPending}
        onEndorse={onEndorse}
      />

      <section className="grid gap-6 md:grid-cols-2">
        <form onSubmit={onRegister} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-medium">Add to the roll</h2>
          <p className="text-sm text-slate-400">
            Given name, family name, precinct. 3-of-5. There is no in-place edit command.
          </p>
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
            Propose add
          </button>
        </form>

        <form onSubmit={onLookup} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-medium">Find and correct</h2>
          <p className="text-sm text-slate-400">
            Lookup fills the add form. Correction proposes removal of this row and a new
            registration. The old line stays in the book.
          </p>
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
          <button
            type="button"
            className="rounded-md bg-slate-100 px-4 py-2 text-sm text-slate-900"
            onClick={onCorrect}
          >
            Propose correction
          </button>
        </form>
      </section>

      <section className="grid gap-6 md:grid-cols-2">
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
      </section>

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
    </OfficialShell>
  );
}
