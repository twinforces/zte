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
import { QueryFetcherProvider, useQuery } from "grumpy-react";
import "./requestRepo.js";
import { QueryGate } from "grumpy-react/ui";
import { roleFromKey, visibleDesks } from "./deskAccess.js";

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
      <HubTiles actor={actor} q={q} />
    </OfficialShell>
  );
}

function HubTiles({ actor, q }) {
  const matrixQ = useQuery("CommandMatrix", {}, actor);
  const keyQ = useQuery("HardwareKey", { id: actor }, actor);
  const role = roleFromKey(keyQ.data).role || "official";
  const desks = visibleDesks(matrixQ.data, role).filter((d) => d.id !== "hub");
  return (
    <section className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      {desks.map((d) => (
        <a
          key={d.id}
          href={appHref(`${d.href}${q}`)}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 hover:ring-1 hover:ring-emerald-600"
        >
          <h2 className="text-lg font-medium">{d.label}</h2>
          <p className="mt-2 text-sm text-slate-400">{d.blurb}</p>
        </a>
      ))}
    </section>
  );
}
