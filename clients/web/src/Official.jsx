import { useCallback, useState } from "react";
import { labChrome, labSuffix } from "./labChrome.js";
import { officialDesk } from "./officialPath.js";
import { appHref } from "./appHref.js";
import { postCommand, getQuery } from "./officialApi.js";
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
import { QueryFetcherProvider } from "grumpy-react";
import "./requestRepo.js";
import { QueryGate } from "grumpy-react/ui";
import {
  PASSKEY_DISCLAIMERS,
  b64urlToBuf,
  bufToB64url,
  decodeClientDataJson,
  webauthnAvailable,
} from "./passkeyPlaceholder.js";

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
  const [passkeyDisclaimers, setPasskeyDisclaimers] = useState(PASSKEY_DISCLAIMERS);
  const note = useCallback((msg) => setLog(String(msg)), []);
  const q = labSuffix();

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

  return (
    <OfficialShell desk="hub" title="Clerk desks" actor={actor} setActor={setActor} log={log}>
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
            Map a hardware card to a seat, role, and email. Revoke the card. No
            passwords.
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
      </section>
    </OfficialShell>
  );
}
