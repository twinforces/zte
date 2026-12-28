import { useState } from "react";
import { labChrome } from "./labChrome.js";
import { legendLine } from "./endorsementPolicy.js";
import { groupedRows } from "./matrixTable.js";
import { postCommand, SEATS } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { useQuery } from "grumpy-react";

const inp = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";

export default function ClerksDesk({ actor, setActor, log, note }) {
  const [keyId, setKeyId] = useState("");
  const [seatId, setSeatId] = useState("gov");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("official");
  const [scope, setScope] = useState("*");
  const [mayEnroll, setMayEnroll] = useState("");
  const [mayCommands, setMayCommands] = useState("");
  const [revokeId, setRevokeId] = useState("");
  const [revokeReason, setRevokeReason] = useState("stolen");
  const keysQ = useQuery("ListHardwareKeys", {}, actor);
  const matrixQ = useQuery("CommandMatrix", {}, actor);
  const keys = keysQ.data?.keys || [];
  const roles = matrixQ.data?.roles || [
    "official",
    "clerk",
    "registrar",
    "internal_oracle",
    "external_oracle",
    "board",
    "endorser",
    "auditor",
    "precinct",
    "party",
    "canary",
    "observer",
  ];
  const matrixRows = groupedRows(matrixQ.data);
  const legend = legendLine(matrixQ.data?.legend);

  function refresh() {
    keysQ.refetch();
  }

  async function onEnroll(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("EnrollHardwareKey", actor, {
        key_id: keyId.trim(),
        seat_id: seatId,
        email: email.trim(),
        role: role.trim() || "official",
        precinct_scope: scope.trim() || "*",
        may_enroll: mayEnroll.trim(),
        may_commands: mayCommands.trim(),
      });
      note(`vouched ${r.key_id} by ${r.vouched_by || actor}`);
      setKeyId("");
      setEmail("");
      await refresh();
    } catch (e) {
      note(e.message);
    }
  }

  async function onRevoke(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("RevokeHardwareKey", actor, {
        key_id: revokeId.trim(),
        reason: revokeReason.trim(),
      });
      note(`revoked ${revokeId} last=${r.last_key_for_seat}`);
      await refresh();
    } catch (e) {
      note(e.message);
    }
  }

  return (
    <OfficialShell desk="clerks" title="Clerk cards" actor={actor} setActor={setActor} log={log}>
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Named vouch on the ledger. The Director (or a chair they delegated) is why this key
          exists. Command matrix is the ceiling; may_commands is the subset. No clerk passwords.
          Revoke is the password change and does not cascade. Party may vouch observers in a
          smaller map; they cannot register a voter.
        </p>
      )}
      {legend && <p className="text-sm text-slate-300">{legend}</p>}
      {matrixRows.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-900 text-slate-400">
              <tr>
                <th className="px-3 py-2 font-medium">commands</th>
                <th className="px-3 py-2 font-medium">office</th>
                <th className="px-3 py-2 font-medium">precinct</th>
                <th className="px-3 py-2 font-medium">party</th>
                <th className="px-3 py-2 font-medium">canary</th>
                <th className="px-3 py-2 font-medium">observer</th>
                <th className="px-3 py-2 font-medium">ext. oracle</th>
              </tr>
            </thead>
            <tbody>
              {matrixRows.map((row) => (
                <tr key={row.commands.join(",")} className="border-t border-slate-800">
                  <td className="px-3 py-2 font-mono text-xs text-slate-200">
                    {row.commands.join(", ")}
                  </td>
                  <td className="px-3 py-2 text-lg">{row.office}</td>
                  <td className="px-3 py-2 text-lg">{row.precinct}</td>
                  <td className="px-3 py-2 text-lg">{row.party}</td>
                  <td className="px-3 py-2 text-lg">{row.canary}</td>
                  <td className="px-3 py-2 text-lg">{row.observer}</td>
                  <td className="px-3 py-2 text-lg">{row.external}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <form onSubmit={onEnroll} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
        <h2 className="text-lg font-medium">Vouch for a key</h2>
        <input
          className={inp}
          placeholder="key id (card serial)"
          value={keyId}
          onChange={(e) => setKeyId(e.target.value)}
          required
        />
        <select className={inp} value={seatId} onChange={(e) => setSeatId(e.target.value)}>
          {SEATS.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <input
          className={inp}
          type="email"
          placeholder="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <select className={inp} value={role} onChange={(e) => setRole(e.target.value)}>
          {roles.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
        <input
          className={inp}
          placeholder="precinct scope (* or comma list)"
          value={scope}
          onChange={(e) => setScope(e.target.value)}
        />
        <input
          className={inp}
          placeholder="may enroll (roles this key may vouch, blank = none)"
          value={mayEnroll}
          onChange={(e) => setMayEnroll(e.target.value)}
        />
        <input
          className={inp}
          placeholder="may commands (subset, blank = full role ceiling)"
          value={mayCommands}
          onChange={(e) => setMayCommands(e.target.value)}
        />
        <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
          Vouch
        </button>
      </form>
      <ul className="space-y-2 text-sm">
        {keys.length === 0 && <li className="text-slate-500">No cards</li>}
        {keys.map((k) => (
          <li key={k.key_id} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <span className={k.valid ? "" : "text-slate-500 line-through"}>
              {k.key_id} · {k.seat_id} · {k.role || "official"}
            </span>
            <span className="block font-mono text-xs text-slate-500">
              {k.email || "no email"} · scope {k.precinct_scope || "*"}
            </span>
            <span className="block text-xs text-slate-500">
              vouched by {k.vouched_by || "root"} · enroll {k.may_enroll || "—"} · commands{" "}
              {k.may_commands || "role default"}
            </span>
          </li>
        ))}
      </ul>
      <form onSubmit={onRevoke} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
        <h2 className="text-lg font-medium">Revoke card</h2>
        <input
          className={inp}
          placeholder="key id"
          value={revokeId}
          onChange={(e) => setRevokeId(e.target.value)}
        />
        <input
          className={inp}
          placeholder="reason"
          value={revokeReason}
          onChange={(e) => setRevokeReason(e.target.value)}
        />
        <button type="submit" className="rounded-md bg-amber-600 px-4 py-2 text-sm text-white">
          Revoke
        </button>
      </form>
    </OfficialShell>
  );
}
