import { useCallback, useState } from "react";
import { labChrome, labSuffix } from "./labChrome.js";
import { officialDesk } from "./officialPath.js";
import { appHref } from "./appHref.js";
import { getQuery } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import RegisterDesk from "./RegisterDesk.jsx";
import CreateDesk from "./CreateDesk.jsx";
import BallotDesignDesk from "./BallotDesignDesk.jsx";
import ClerksDesk from "./ClerksDesk.jsx";
import CureDesk from "./CureDesk.jsx";
import InventoryDesk from "./InventoryDesk.jsx";
import MarksDesk from "./MarksDesk.jsx";
import ProofingDesk from "./ProofingDesk.jsx";
import SchemaDesk from "./SchemaDesk.jsx";
import ConfigDesk from "./ConfigDesk.jsx";
import HardwareDesk from "./HardwareDesk.jsx";
import ChecklistDesk from "./ChecklistDesk.jsx";
import { QueryFetcherProvider } from "grumpy-react";
import "./requestRepo.js";
import { QueryGate } from "grumpy-react/ui";

const CREATE_CATALOG = [
  { name: "ListContests" },
  { name: "ListParties" },
  { name: "ListReportingUnits" },
];
const DESIGN_CATALOG = [
  { name: "ListContests" },
  { name: "ListBallotStyles" },
  { name: "ListReportingUnits" },
];

export default function Official() {
  return (
    <QueryFetcherProvider fetchQuery={getQuery}>
      <OfficialDesks />
    </QueryFetcherProvider>
  );
}

function OfficialDesks() {
  const desk = officialDesk() || "hub";
  const [actor, setActor] = useState("gov");
  const [log, setLog] = useState("");
  const note = useCallback((msg) => setLog(String(msg)), []);
  const q = labSuffix();

  if (desk === "register") {
    return <RegisterDesk actor={actor} setActor={setActor} log={log} note={note} />;
  }
  if (desk === "create") {
    return (
      <QueryGate requests={CREATE_CATALOG} actor={actor}>
        <CreateDesk actor={actor} setActor={setActor} log={log} note={note} />
      </QueryGate>
    );
  }
  if (desk === "ballotdesign") {
    return (
      <QueryGate requests={DESIGN_CATALOG} actor={actor}>
        <BallotDesignDesk actor={actor} setActor={setActor} log={log} note={note} />
      </QueryGate>
    );
  }
  if (desk === "clerks") {
    return <ClerksDesk actor={actor} setActor={setActor} log={log} note={note} />;
  }
  if (desk === "cure") {
    return <CureDesk actor={actor} setActor={setActor} log={log} note={note} />;
  }
  if (desk === "inventory") {
    return <InventoryDesk actor={actor} setActor={setActor} log={log} />;
  }
  if (desk === "marks") {
    return <MarksDesk actor={actor} setActor={setActor} log={log} note={note} />;
  }
  if (desk === "proofing") {
    return <ProofingDesk actor={actor} setActor={setActor} log={log} />;
  }
  if (desk === "schema") {
    return <SchemaDesk actor={actor} setActor={setActor} log={log} note={note} />;
  }
  if (desk === "config") {
    return <ConfigDesk actor={actor} setActor={setActor} log={log} note={note} />;
  }
  if (desk === "hardware") {
    return <HardwareDesk actor={actor} setActor={setActor} log={log} note={note} />;
  }
  if (desk === "checklists") {
    return <ChecklistDesk actor={actor} setActor={setActor} log={log} note={note} />;
  }

  return (
    <OfficialShell desk="hub" title="Clerk desks" actor={actor} setActor={setActor} log={log}>
      <section className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <a
          href={appHref(`/official/register${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Register</h2>
          <p className="mt-2 text-sm text-slate-400">
            Voter Records Interchange: name, address, ids, classifications, freeze,
            precinct mirror. Correction is a new line.
          </p>
        </a>
        <a
          href={appHref(`/official/create${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Create</h2>
          <p className="mt-2 text-sm text-slate-400">
            Election Results Reporting contests: vote variation, votes allowed,
            district, options. Government seat.
          </p>
        </a>
        <a
          href={appHref(`/official/ballotdesign${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Design</h2>
          <p className="mt-2 text-sm text-slate-400">
            Ballot Definition format (edges, orientation, OMR), face, publish,
            issue signed sheets.
          </p>
        </a>
        <a
          href={appHref(`/official/clerks${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Clerks</h2>
          <p className="mt-2 text-sm text-slate-400">
            Named vouch: who said this key exists, which commands it may issue.
            Revoke the card. No passwords.
          </p>
        </a>
        <a
          href={appHref(`/official/cure${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Cure</h2>
          <p className="mt-2 text-sm text-slate-400">
            Envelope signature review. Obvious match is one official. Mismatch is
            two parties. Then the 21-day cure.
          </p>
        </a>
        <a
          href={appHref(`/official/inventory${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Inventory</h2>
          <p className="mt-2 text-sm text-slate-400">
            Tote and ScanStation sheet counts, unique U, two-party occupancy log.
            No scanner contest totals.
          </p>
        </a>
        <a
          href={appHref(`/official/marks${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Marks</h2>
          <p className="mt-2 text-sm text-slate-400">
            Two-party station for overvote, undervote, unreadable, and non-vote.
            Close-contest gallery and L&A hashes.
          </p>
        </a>
        <a
          href={appHref(`/official/proofing${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Proofing</h2>
          <p className="mt-2 text-sm text-slate-400">
            Ten named Ballot Definition checks. Not ninety vendor reports.
          </p>
        </a>
        <a
          href={appHref(`/official/schema${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Catalog</h2>
          <p className="mt-2 text-sm text-slate-400">
            Search, inspect, and edit every schema object from the same key list.
          </p>
        </a>
        <a
          href={appHref(`/official/config${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Config</h2>
          <p className="mt-2 text-sm text-slate-400">
            Probe host facts. Drift waits for Accept this config or Refuse this
            config. Not auto-heal.
          </p>
        </a>
        <a
          href={appHref(`/official/hardware${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Hardware</h2>
          <p className="mt-2 text-sm text-slate-400">
            Walk each machine. Type CM-8 fields. Photograph the glass. Public
            VVSG 14.3-C report. Not tote inventory.
          </p>
        </a>
        <a
          href={appHref(`/official/checklists${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">Checklists</h2>
          <p className="mt-2 text-sm text-slate-400">
            Pre-election, L&A, poll worker, election night, retain and remove.
            County overlay is data. A tick is not proof.
          </p>
        </a>
      </section>
    </OfficialShell>
  );
}
