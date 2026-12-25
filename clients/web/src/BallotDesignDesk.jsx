import { useCallback, useEffect, useState } from "react";
import { labChrome, labSuffix } from "./labChrome.js";
import { appHref } from "./appHref.js";
import { getQuery, postCommand } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { useQueries, pickKeyPaths } from "grumpy-react";
import { DataTable } from "grumpy-react/ui";
import { CAPTURE_METHODS, MEASUREMENT_UNITS, ORIENTATIONS } from "./vriForm.js";

export default function BallotDesignDesk({ actor, setActor, log, note }) {
  const [preview, setPreview] = useState(null);
  const [ballotPng, setBallotPng] = useState(null);
  const [ballotPrecinct, setBallotPrecinct] = useState("p1");
  const [partyId, setPartyId] = useState("");
  const [page, setPage] = useState(1);
  const [printCode, setPrintCode] = useState("U-PREVIEW");
  const [publishedId, setPublishedId] = useState("");
  const [shortEdge, setShortEdge] = useState(8.5);
  const [longEdge, setLongEdge] = useState(11);
  const [unit, setUnit] = useState("in");
  const [orientation, setOrientation] = useState("portrait");
  const [captureMethod, setCaptureMethod] = useState("omr");
  const [manufacturer, setManufacturer] = useState("");
  const [application, setApplication] = useState("ZTE");

  const catalog = useQueries(
    [
      { name: "ListContests" },
      { name: "ListBallotStyles" },
      { name: "ListReportingUnits" },
    ],
    actor,
  );
  const contests = catalog.data.ListContests?.contests || [];
  const styles = catalog.data.ListBallotStyles?.styles || [];
  const units = catalog.data.ListReportingUnits?.items || [];

  const refreshBallot = useCallback(async () => {
    try {
      const q = { printed_code: printCode || "U-PREVIEW", precinct_id: ballotPrecinct };
      if (partyId) q.party_id = partyId;
      const face = await getQuery("BallotFacePreview", q, actor);
      setPreview(face);
      const pages = face.page_count || 1;
      const faceNo = Math.min(Math.max(1, page), pages);
      if (faceNo !== page) setPage(faceNo);
      const pngQ = new URLSearchParams({
        printed_code: printCode || "U-PREVIEW",
        precinct_id: ballotPrecinct,
        page: String(faceNo),
      });
      if (partyId) pngQ.set("party_id", partyId);
      const r = await fetch(`/preview/ballot.png?${pngQ}`, {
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
  }, [actor, ballotPrecinct, partyId, page, printCode, note]);

  useEffect(() => {
    refreshBallot();
  }, [refreshBallot, contests]);

  useEffect(() => {
    return () => {
      if (ballotPng) URL.revokeObjectURL(ballotPng);
    };
  }, [ballotPng]);

  async function onIssueSheet() {
    try {
      const r = await postCommand("IssueBallotSheet", actor, {
        precinct_id: ballotPrecinct,
        party_id: partyId || undefined,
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
        party_id: partyId || undefined,
        BallotFormat: {
          "@type": "BallotDefinition.BallotFormat",
          ShortEdge: Number(shortEdge),
          LongEdge: Number(longEdge),
          MeasurementUnit: unit,
          Orientation: orientation,
          SelectionCaptureMethod: captureMethod,
          Manufacturer: manufacturer || undefined,
          Application: application || undefined,
        },
      });
      setPublishedId(r.definition_id);
      note(`published ${r.status} ${r.definition_id} ${r.page_count} sheets`);
    } catch (e) {
      note(e.message);
    }
  }

  const symbols = contests.flatMap((c) =>
    (c.options || []).flatMap((o) => o.sequence || []),
  );

  return (
    <OfficialShell desk="ballotdesign" title="Ballot design" actor={actor} setActor={setActor} log={log}>
      <p className="text-sm text-slate-400">
        Ballot Definition (NIST SP 1500-20) format, pagination, symbols, publish, and
        issue. Contest list lives on{" "}
        <a className="text-emerald-400 underline" href={appHref(`/official/create${labSuffix()}`)}>
          Create
        </a>
        .
      </p>
      <div className="flex flex-wrap items-center gap-2">
        <input
          className="w-28 rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          placeholder="precinct"
          list="ballot-styles"
          value={ballotPrecinct}
          onChange={(e) => setBallotPrecinct(e.target.value)}
        />
        <datalist id="ballot-styles">
          {styles.map((s) => (
            <option key={s.precinct_id} value={s.precinct_id} />
          ))}
          {units
            .filter((u) => (u.Type || "").toLowerCase() === "precinct")
            .map((u) => (
              <option key={u.id} value={u.id} />
            ))}
        </datalist>
        <select
          className="rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          value={partyId}
          onChange={(e) => setPartyId(e.target.value)}
          title="Closed primary affiliation"
        >
          <option value="">All assigned</option>
          <option value="DEM">Democrat</option>
          <option value="REP">Republican</option>
          <option value="NAV">Non-affiliated</option>
        </select>
        <label className="text-sm text-slate-400">
          Page
          <input
            className="ml-2 w-16 rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
            type="number"
            min="1"
            max={preview?.page_count || 1}
            value={page}
            onChange={(e) => setPage(Number(e.target.value) || 1)}
          />
          <span className="ml-1">/ {preview?.page_count || 1}</span>
        </label>
        <input
          className="w-20 rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          type="number"
          step="0.1"
          value={shortEdge}
          onChange={(e) => setShortEdge(e.target.value)}
          title="Short edge"
        />
        <input
          className="w-20 rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          type="number"
          step="0.1"
          value={longEdge}
          onChange={(e) => setLongEdge(e.target.value)}
          title="Long edge"
        />
        <select
          className="rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          value={unit}
          onChange={(e) => setUnit(e.target.value)}
        >
          {MEASUREMENT_UNITS.map((u) => (
            <option key={u} value={u}>
              {u}
            </option>
          ))}
        </select>
        <select
          className="rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          value={orientation}
          onChange={(e) => setOrientation(e.target.value)}
        >
          {ORIENTATIONS.map((o) => (
            <option key={o} value={o}>
              {o}
            </option>
          ))}
        </select>
        <select
          className="rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          value={captureMethod}
          onChange={(e) => setCaptureMethod(e.target.value)}
        >
          {CAPTURE_METHODS.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
        <input
          className="w-36 rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          placeholder="manufacturer"
          value={manufacturer}
          onChange={(e) => setManufacturer(e.target.value)}
        />
        <input
          className="w-28 rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
          placeholder="application"
          value={application}
          onChange={(e) => setApplication(e.target.value)}
        />
        <button type="button" className="text-sm text-slate-400" onClick={refreshBallot}>
          Refresh face
        </button>
      </div>
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Layout packs as many races as will fit, then paginates. Publish freezes the style.
          Print layers QR and U.
        </p>
      )}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-2">
        <h2 className="text-lg font-medium">Precincts</h2>
        <p className="text-sm text-slate-400">
          Same ListReportingUnits cache as Create. Pencil copies the precinct onto this
          face — working copy, not a SQL update.
        </p>
        <DataTable
          loading={catalog.loading}
          empty="No precincts yet"
          rows={units.filter((u) => (u.Type || "").toLowerCase() === "precinct")}
          keyPaths={[
            "id",
            {
              key: "name",
              path: "Name.Text.@0.Value",
              title: "name",
              fallback: (u) => u.name || u.Number || u.id,
            },
          ]}
          onEdit={(row) => {
            const picked = pickKeyPaths(row, [
              "id",
              {
                key: "name",
                path: "Name.Text.@0.Value",
                fallback: (u) => u.name || u.Number || u.id,
              },
            ]);
            setBallotPrecinct(picked.id || row.id);
          }}
        />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="space-y-3">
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
          <div>
            <h2 className="text-lg font-medium">Symbols on this definition</h2>
            <p className="mt-1 text-2xl tracking-wide">
              {symbols.length ? symbols.join(" ") : "None yet"}
            </p>
          </div>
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
            <a
              className="text-xs text-emerald-400"
              href={`/export/ballot-definition.json?precinct_id=${encodeURIComponent(ballotPrecinct)}`}
              onClick={(ev) => {
                ev.preventDefault();
                fetch(
                  `/export/ballot-definition.json?precinct_id=${encodeURIComponent(ballotPrecinct)}`,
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
                    link.download = `ballot-${ballotPrecinct}.json`;
                    link.click();
                    URL.revokeObjectURL(url);
                  })
                  .catch((e) => note(e.message));
              }}
            >
              JSON shop package
            </a>
          </div>
        </div>
        <div className="min-h-[24rem] overflow-auto rounded-md bg-white p-2">
          {ballotPng ? (
            <img
              src={ballotPng}
              alt={`Ballot face page ${page} of ${preview?.page_count || 1}`}
              className="mx-auto h-auto w-full max-w-full"
            />
          ) : (
            <p className="p-6 text-sm text-slate-600">
              Face failed to load. Empty definitions still paint fiducials and QR.
            </p>
          )}
        </div>
      </div>
    </OfficialShell>
  );
}
