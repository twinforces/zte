import OfficialShell from "./OfficialShell.jsx";
import { labChrome } from "./labChrome.js";
import { useQuery } from "grumpy-react";

export default function ProofingDesk({ actor, setActor, log }) {
  const q = useQuery("ProofingReports", {}, actor);
  const reports = q.data?.reports || [];

  return (
    <OfficialShell
      desk="proofing"
      title="Proofing reports"
      actor={actor}
      setActor={setActor}
      log={log}
    >
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Ten named checks on the published Ballot Definition. Not ninety vendor
          proofing reports. Hashes, not a tape.
        </p>
      )}
      <p className="text-sm text-slate-400">
        {q.data?.report_count ?? 0} reports
        {q.data?.definition_id ? ` · ${q.data.definition_id}` : ""}
        {q.data?.precinct_id ? ` · precinct ${q.data.precinct_id}` : ""}
      </p>
      {reports.length === 0 && (
        <p className="text-sm text-slate-500">Publish a ballot definition first.</p>
      )}
      <div className="grid gap-3">
        {reports.map((rep) => (
          <article key={rep.id} className="rounded-xl border border-slate-800 p-4 space-y-2">
            <div className="flex flex-wrap items-baseline gap-2">
              <h2 className="text-lg font-medium">{rep.title}</h2>
              <span className="text-xs uppercase tracking-widest text-amber-400">{rep.status}</span>
              <span className="font-mono text-xs text-slate-500">{rep.id}</span>
            </div>
            {rep.note && <p className="text-xs text-slate-500">{rep.note}</p>}
            {rep.yaml_sha256 && (
              <p className="break-all font-mono text-xs text-slate-500">{rep.yaml_sha256}</p>
            )}
            <p className="text-xs text-slate-500">{rep.row_count ?? 0} rows</p>
            {(rep.rows || []).slice(0, 12).map((row, i) => (
              <p key={i} className="font-mono text-xs text-slate-400">
                {Object.entries(row)
                  .map(([k, v]) => `${k}=${v}`)
                  .join(" · ")}
              </p>
            ))}
          </article>
        ))}
      </div>
    </OfficialShell>
  );
}
