/** Canned query bodies for the GitHub Pages walkthrough. Comic-book names on purpose. */

import commandMatrix from "../../../docs/contracts/command-matrix.json" with { type: "json" };

export const SHEET_SHA = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
export const DEMO_AT = "2026-11-03T20:00:00Z";

const contests = [
  {
    id: "mayor",
    name: "Mayor",
    kind: "candidate_office",
    vote_for: 1,
    write_in: true,
    valid: true,
    options: [
      {
        id: "iron-man",
        name: "Iron Hero Man",
        party_id: "DEM",
        sequence: ["🐴", "🍎"],
        option_id: "iron-man",
      },
      {
        id: "doctor-doom",
        name: "Doctor Villain Doom",
        party_id: "REP",
        sequence: ["🐘", "⚽"],
        option_id: "doctor-doom",
      },
    ],
  },
];

const keys = [
  {
    key_id: "gov",
    seat_id: "gov",
    valid: true,
    email: "clerk@example.invalid",
    role: "official",
    precinct_scope: "*",
    enrolled_at: DEMO_AT,
    vouched_by: null,
    may_enroll: "official,party,observer,precinct",
    may_commands: null,
  },
  {
    key_id: "party-a",
    seat_id: "party-a",
    valid: true,
    email: "dem@example.invalid",
    role: "party",
    precinct_scope: "*",
    enrolled_at: DEMO_AT,
  },
  {
    key_id: "party-b",
    seat_id: "party-b",
    valid: true,
    email: "rep@example.invalid",
    role: "party",
    precinct_scope: "*",
    enrolled_at: DEMO_AT,
  },
];

const markSheet = {
  "@type": "ZTE.MarginalMarkSheet",
  printed_code: "U-DEMO-0001",
  oriented_png_sha256: SHEET_SHA,
  options: contests[0].options,
  fills: { "iron-man": 0.12, "doctor-doom": 0.09 },
  mark_fill_threshold: 0.1,
  vote_for: { mayor: 1 },
  ovals: [
    {
      option_id: "iron-man",
      fill: 0.12,
      class: "unreadable",
      contest_id: "mayor",
      threshold: 0.1,
    },
  ],
  contests: [
    {
      contest_id: "mayor",
      vote_for: 1,
      class: "unreadable",
      mark_count: 1,
      ovals: [
        { option_id: "iron-man", fill: 0.12, class: "unreadable", threshold: 0.1 },
        { option_id: "doctor-doom", fill: 0.09, class: "non-vote", threshold: 0.1 },
      ],
    },
  ],
  classes: ["unreadable"],
  status: "open",
  interpretations: [],
  disagreement: null,
};

function proofingReports() {
  const ids = [
    ["roster", "Contest roster"],
    ["vote_for", "Vote-for"],
    ["page_column", "Page and column"],
    ["oval_count", "Oval count"],
    ["similar_name_emoji", "Similar names, distinct emoji"],
    ["language", "Language"],
    ["style_hash", "Style hash"],
    ["overlay_u", "Overlay U"],
    ["precinct_style", "Precinct style"],
    ["printer_pdf", "Printer PDF hash"],
  ];
  return ids.map(([id, title]) => ({
    id,
    title,
    status: "ok",
    note: "Canned Pages walkthrough",
    yaml_sha256: SHEET_SHA,
    row_count: 1,
    rows: [{ precinct_id: "dunes", id }],
  }));
}

export const demoFixtures = {
  PublicAggregates: {
    "@type": "ZTE.PublicAggregates",
    active_count: 1168,
    removed_count: 12,
    cutoff_at: DEMO_AT,
  },
  LastNameFrequencies: {
    "@type": "ZTE.LastNameFrequencyReport",
    as_of: DEMO_AT,
    rows: [
      { lastname: "Man", count: 40 },
      { lastname: "Doom", count: 8 },
    ],
  },
  FirstNameFrequencies: {
    "@type": "ZTE.FirstNameFrequencyReport",
    as_of: DEMO_AT,
    rows: [
      { firstname: "Iron", count: 12 },
      { firstname: "Doctor", count: 8 },
    ],
  },
  PersonalStatus: {
    "@type": "ZTE.PersonalViewAck",
    kind: "participation",
    at: DEMO_AT,
    note: "registered",
  },
  SystemIdentification: {
    "@type": "ZTE.SystemIdentification",
    product: "ZTE",
    product_name: "Zero-Trust Election",
    service: "pages-demo",
    runtime: "static",
    ledger: "none",
    fabric_version: null,
    counters: [
      {
        name: "zte-counter-cpp",
        language: "C++",
        source_sha256: SHEET_SHA,
        binary_sha256: SHEET_SHA,
      },
      {
        name: "zte-counter-go",
        language: "Go",
        source_sha256: SHEET_SHA,
        binary_sha256: SHEET_SHA,
      },
      {
        name: "zte-counter-rust",
        language: "Rust",
        source_sha256: SHEET_SHA,
        binary_sha256: SHEET_SHA,
      },
    ],
    style_hashes: [
      {
        id: "def-demo",
        precinct_id: "dunes",
        ballot_style_id: "style-dunes",
        yaml_sha256: SHEET_SHA,
        published_at: DEMO_AT,
      },
    ],
  },
  SignedHashValidation: {
    "@type": "ZTE.SignedHashValidation",
    standard: "VVSG 2.0 TA3.2-E",
    product: "ZTE",
    report_sha256: SHEET_SHA,
    components: [
      {
        name: "zte-counter-cpp",
        language: "C++",
        source_sha256: SHEET_SHA,
        binary_sha256: SHEET_SHA,
      },
    ],
    style_hashes: [{ id: "def-demo", yaml_sha256: SHEET_SHA }],
    dont_know_binaries: [],
    note: "Hex of SHA-256 of canonical component hashes. Empty binary is Don't Know.",
  },
  CommandMatrix: commandMatrix,
  ListHardwareKeys: { "@type": "ZTE.HardwareKeyList", keys },
  SoftwareInventory: {
    "@type": "ZTE.SoftwareInventory",
    standard: "VVSG 2.0 3.2-D",
    item_count: 2,
    dont_know_binaries: [],
    items: [
      {
        name: "zte-counter-cpp",
        language: "C++",
        kind: "occupancy_counter",
        source_sha256: SHEET_SHA,
        binary_sha256: SHEET_SHA,
        dont_know_binary: false,
      },
      {
        name: "python",
        language: "Python",
        kind: "harness_runtime",
        version: "3.12",
        dont_know_binary: false,
      },
    ],
    note: "Installed software we can name. Empty binary is Don't Know.",
  },
  MarkThresholdReport: {
    "@type": "ZTE.MarkThresholdReport",
    standard: "VVSG 2.0 1.1.6-G",
    mark_fill_threshold: 0.1,
    mark_fill_tie_epsilon: 0.05,
    note: "Ad hoc public report of the published mark-detection knobs.",
  },
  TestDeck: {
    "@type": "ZTE.TestDeck",
    deck_id: "deck-demo",
    precinct_id: "dunes",
    pattern: "zero",
    scanner_blind: true,
    sheets: [{ printed_code: "U-DEMO-0001", printed_from: "precinct" }],
    note: "Ordinary issued sheets. Do not tag tests to the scanner.",
  },
  ListPendingProposals: {
    "@type": "ZTE.PendingProposalList",
    proposals: [
      {
        id: "prop-register-loki",
        command_name: "RegisterVoter",
        body: { given_name: "Loki", family_name: "Laufeyson", precinct_id: "dunes" },
        status: "pending",
        created_at: DEMO_AT,
        signatures: 1,
        signed_seat_ids: ["gov"],
        m: 3,
        n: 5,
      },
    ],
  },
  ListContests: { "@type": "ZTE.ContestList", contests },
  ListParties: {
    "@type": "ZTE.PartyList",
    parties: [
      { id: "DEM", abbreviation: "DEM", name: "Democratic", valid: true },
      { id: "REP", abbreviation: "REP", name: "Republican", valid: true },
    ],
  },
  ListReportingUnits: {
    "@type": "ZTE.ListReportingUnits",
    items: [
      {
        id: "dunes",
        Type: "city",
        Name: { Text: [{ Language: "en", Value: "Dunes City" }] },
        name: "Dunes City",
        valid: true,
      },
    ],
  },
  ListOffices: { "@type": "ZTE.ListOffices", items: [] },
  ListElectionAdministrations: { "@type": "ZTE.ListElectionAdministrations", items: [] },
  ListPollingLocations: { "@type": "ZTE.ListPollingLocations", items: [] },
  ListHeaders: { "@type": "ZTE.ListHeaders", items: [] },
  ListCoalitions: { "@type": "ZTE.ListCoalitions", items: [] },
  ListPartyRegistrations: { "@type": "ZTE.ListPartyRegistrations", items: [] },
  ElectionEventLog: { "@type": "EventLogging.ElectionEventLog", events: [] },
  ListBallotStyles: {
    "@type": "ZTE.BallotStyleList",
    styles: [
      {
        precinct_id: "dunes",
        ballot_style_id: "style-dunes",
        assignments: [{ contest_id: "mayor" }],
        contest_count: 1,
      },
    ],
  },
  BallotFacePreview: {
    "@type": "ZTE.BallotBook",
    printed_code: "U-PREVIEW",
    page_count: 1,
    precinct_id: "dunes",
  },
  NextPrintedCode: {
    "@type": "ZTE.PrintedCode",
    printed_code: "U-DEMO-0001",
    uuid_version: 4,
  },
  NextCloneName: { "@type": "ZTE.CloneName", name: "Clone City" },
  NextMeasureLine: {
    "@type": "ZTE.MeasureLine",
    name: "Measure 1",
    catalog_size: 99,
    used: 0,
  },
  ListVoters: {
    "@type": "ZTE.OfficialVoterList",
    voters: [
      {
        "@type": "ZTE.OfficialVoterRecord",
        id: "iron-man",
        given_name: "Iron",
        family_name: "Man",
        precinct_id: "dunes",
        valid: true,
        created_at: DEMO_AT,
        VoterStatus: "active",
      },
    ],
  },
  OfficialVoterRecord: {
    "@type": "ZTE.OfficialVoterRecord",
    id: "iron-man",
    given_name: "Iron",
    family_name: "Man",
    precinct_id: "dunes",
    valid: true,
    created_at: DEMO_AT,
    VoterStatus: "active",
  },
  PrecinctMirror: {
    "@type": "ZTE.PrecinctMirror",
    precinct_id: "dunes",
    cutoff_at: DEMO_AT,
    voters: [
      {
        id: "iron-man",
        given_name: "Iron",
        family_name: "Man",
        valid: true,
        created_at: DEMO_AT,
      },
    ],
  },
  RecordHistory: {
    "@type": "ZTE.RecordHistory",
    id: "iron-man",
    lines: [
      {
        fact_id: "f-1",
        when: DEMO_AT,
        who: "gov",
        what: "RegisterVoter",
        why: "Pages walkthrough",
        client_ip: "127.0.0.1",
        user_agent: "Mozilla/5.0 (demo)",
      },
    ],
  },
  CardInventory: {
    "@type": "ZTE.CardInventory",
    boxes: [
      {
        "@type": "ZTE.CardBox",
        container_id: "tote-1",
        device_id: "scan-a",
        scan_pass: 1,
        sheet_count: 1,
        printed_codes: ["U-DEMO-0001"],
        pair_ids: ["U-DEMO-0001"],
      },
    ],
    sheet_count: 1,
    box_count: 1,
  },
  PrecinctClose: {
    "@type": "ZTE.PrecinctClose",
    people: {
      checked_in: 4,
      successful_votes: 3,
      walkaway: 0,
      void_unreplaced: 0,
      provisional_held: 0,
      logged_nonvotes: 1,
      remainder: 0,
      balanced: true,
    },
    sheets: {
      supplied: 4,
      cast_counted: 3,
      spoiled_or_voided: 0,
      provisional_held: 0,
      unused: 1,
      mail_outstanding: 0,
      uncountable: 0,
      stuffing_extra: 0,
      remainder: 0,
      balanced: true,
    },
  },
  AdjudicationLog: {
    "@type": "ZTE.AdjudicationLog",
    sheet_count: 1,
    entries: [
      {
        "@type": "ZTE.AdjudicationLogEntry",
        printed_code: "U-DEMO-0001",
        status: "agreed",
        original_marks: [
          { option_id: "iron-man", state: "no_mark" },
          { option_id: "doctor-doom", state: "no_mark" },
        ],
        changed_bits: [{ option_id: "iron-man", from: "no_mark", to: "mark" }],
        interpretations: [
          {
            actor_key_id: "party-a",
            party_id: "DEM",
            recorded_at: DEMO_AT,
            marks: [{ option_id: "iron-man", state: "mark" }],
          },
          {
            actor_key_id: "party-b",
            party_id: "REP",
            recorded_at: DEMO_AT,
            marks: [{ option_id: "iron-man", state: "mark" }],
          },
        ],
        disagreement: null,
      },
    ],
  },
  MarginalMarkQueue: {
    "@type": "ZTE.MarginalMarkQueue",
    sheets: [markSheet],
    sheet_count: 1,
    class_counts: { overvote: 0, undervote: 0, unreadable: 1, "non-vote": 0 },
  },
  CloseContestGallery: {
    "@type": "ZTE.CloseContestGallery",
    contest_id: null,
    contests: ["mayor"],
    oval_count: 2,
    ovals: [
      {
        printed_code: "U-DEMO-0001",
        oriented_png_sha256: SHEET_SHA,
        contest_id: "mayor",
        option_id: "iron-man",
        fill: 0.12,
        class: "unreadable",
        threshold: 0.1,
      },
      {
        printed_code: "U-DEMO-0001",
        oriented_png_sha256: SHEET_SHA,
        contest_id: "mayor",
        option_id: "doctor-doom",
        fill: 0.09,
        class: "non-vote",
        threshold: 0.1,
      },
    ],
  },
  LogicAndAccuracy: {
    "@type": "ZTE.LogicAndAccuracyReport",
    kind: "test_deck",
    zero: false,
    sheet_count: 1,
    report_sha256: SHEET_SHA,
    sheets: [{ printed_code: "U-DEMO-0001", wire_sha256: SHEET_SHA }],
  },
  ConfigProbe: {
    "@type": "ZTE.ConfigProbe",
    device_id: "station-1",
    status: "disagreed",
    expected_sha256: SHEET_SHA,
    observed_sha256: "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    expected: { firmware: "1.0.0", product: "ZTE" },
    observed: { firmware: "9", product: "ZTE" },
    disagreement: {
      "@type": "ZTE.ConfigDisagreement",
      device_id: "station-1",
      changed_keys: ["firmware"],
      summary: "config changed; wait for an enrolled sign-off",
    },
    sign_off: null,
  },
  PhaseChecklists: {
    "@type": "ZTE.PhaseChecklists",
    overlay_id: "product",
    label: "Product",
    precinct_id: "*",
    phase_count: 5,
    item_count: 2,
    checked_count: 1,
    remaining_count: 1,
    hidden_count: 0,
    note: "A checked box is a named claim. It is not proof. False ticks are DETECTED.",
    phases: [
      {
        id: "pre_election",
        label: "Pre-election",
        item_count: 1,
        checked_count: 1,
        remaining_count: 0,
        items: [
          {
            id: "pe-stock-count",
            text: "Count blank stock before open. Hands and seals. Not a scanner total.",
            source: "product",
            checked: true,
            check: { actor_key_id: "gov", at: DEMO_AT, why: "open stock" },
          },
        ],
      },
      {
        id: "logic_and_accuracy",
        label: "Logic and accuracy",
        item_count: 1,
        checked_count: 0,
        remaining_count: 1,
        items: [
          {
            id: "la-zero",
            text: "Run a zero deck. Publish LogicAndAccuracy hashes. Not a results tape.",
            source: "product",
            checked: false,
            check: null,
          },
        ],
      },
      { id: "poll_worker", label: "Poll worker", item_count: 0, items: [], checked_count: 0, remaining_count: 0 },
      { id: "election_night", label: "Election night", item_count: 0, items: [], checked_count: 0, remaining_count: 0 },
      { id: "retain_remove", label: "Retain and remove", item_count: 0, items: [], checked_count: 0, remaining_count: 0 },
    ],
  },
  HardwareInventory: {
    "@type": "ZTE.HardwareInventory",
    standard: "VVSG 2.0 14.3-C / 3.2-E; NIST SP 800-53 CM-8 CM-2 CM-3; SP 800-128",
    item_count: 1,
    items: [
      {
        "@type": "ZTE.HardwareComponent",
        device_id: "epson-47",
        component_name: "EPSON ET-2750 Series",
        manufacturer: "Epson",
        model: "ET-2750",
        version: null,
        platform: "eSCL",
        serial: "X4DQ065597",
        location: "kitchen",
        owner: null,
        firmware: null,
        sysDescr: "EPSON Built-in 11b/g/n Print Server",
        png_sha256: SHEET_SHA,
        status: "disagreed",
        dont_know_firmware: true,
        sign_off: null,
      },
    ],
  },
  ProofingReports: {
    "@type": "ZTE.ProofingReports",
    report_count: 10,
    reports: proofingReports(),
    definition_id: "def-demo",
    precinct_id: "dunes",
  },
  MailEnvelopeQueue: {
    "@type": "ZTE.MailEnvelopeQueue",
    cure_policy: commandMatrix.cure_policy,
    envelopes: [
      {
        printed_code: "Um",
        person_id: "ann",
        status: "received",
        reviews: [],
      },
    ],
  },
  BallotReviewQueue: {
    "@type": "ZTE.BallotReviewQueue",
    sheets: [
      {
        printed_code: "U-DEMO-0001",
        oriented_png_sha256: SHEET_SHA,
        options: contests[0].options,
        fills: { "iron-man": 0.12, "doctor-doom": 0.09 },
        mark_fill_threshold: 0.1,
        status: "open",
      },
    ],
  },
  UncountableSheets: { "@type": "ZTE.UncountableSheetList", sheets: [] },
  CounterDisagreement: { "@type": "ZTE.CounterDisagreement", uncountable: [], rows: [] },
  WriteInCureQueue: {
    "@type": "ZTE.WriteInCureQueue",
    crops: [
      {
        crop_id: "crop-1",
        ballot_id: "U-DEMO-0001",
        contest_id: "mayor",
        status: "open",
        choice: "",
      },
    ],
    typed_names: ["Tony Stark"],
  },
  WriteInNameHints: { "@type": "ZTE.WriteInNameHints", query: "", names: ["Tony Stark"] },
  ListCaptures: {
    "@type": "ZTE.CaptureList",
    captures: [
      {
        png_sha256: SHEET_SHA,
        device_id: "scan-a",
        scanner_role: "capture",
        pair_id: "U-DEMO-0001",
        captured_at: DEMO_AT,
      },
    ],
  },
  ListPublishedBallotDefinitions: {
    "@type": "ZTE.PublishedBallotDefinitionList",
    definitions: [
      {
        id: "def-demo",
        precinct_id: "dunes",
        ballot_style_id: "style-dunes",
        yaml_sha256: SHEET_SHA,
        page_count: 1,
        published_at: DEMO_AT,
      },
    ],
  },
  ListPrinters: { "@type": "ZTE.PrinterList", printers: [] },
  OccupancyWires: { "@type": "ZTE.OccupancyWires", wires: [] },
  CounterAgreement: { "@type": "ZTE.CounterAgreement", rows: [] },
  WriteInMarks: { "@type": "ZTE.WriteInMarks", marks: [] },
  WriteInDisagreement: { "@type": "ZTE.WriteInDisagreement", rows: [] },
};

export function lookupFixture(name, searchParams, fixtures = demoFixtures) {
  const q = new URLSearchParams(searchParams || "");
  if (name === "HardwareKey") {
    const id = String(q.get("id") || "").trim();
    const row = (fixtures.ListHardwareKeys?.keys || []).find((k) => k.key_id === id);
    if (!row) {
      return {
        error: true,
        status: 404,
        code: "not_found",
        message: "no such hardware key",
      };
    }
    return { body: { "@type": "ZTE.HardwareKey", ...row } };
  }
  if (name === "TestDeck") {
    const id = String(q.get("id") || "").trim();
    if (!id) {
      return { error: true, status: 400, code: "missing_id", message: "id is the deck_id" };
    }
    return { body: { ...fixtures.TestDeck, deck_id: id } };
  }
  if (name === "PersonalStatus") {
    if (!String(q.get("id") || "").trim()) {
      return { error: true, status: 400, code: "missing_id", message: "id query required" };
    }
    return { body: fixtures.PersonalStatus };
  }
  if (name === "OfficialVoterRecord") {
    const id = String(q.get("id") || "").trim() || "iron-man";
    return { body: { ...fixtures.OfficialVoterRecord, id } };
  }
  if (name === "RecordHistory") {
    const id = String(q.get("id") || "").trim();
    if (!id) {
      return { error: true, status: 400, code: "missing_id", message: "id query is the record id" };
    }
    return { body: { ...fixtures.RecordHistory, id } };
  }
  if (name === "PrecinctMirror") {
    const precinct_id = String(q.get("precinct_id") || "dunes");
    return { body: { ...fixtures.PrecinctMirror, precinct_id } };
  }
  const body = fixtures[name];
  if (!body) {
    return {
      body: { "@type": `ZTE.${name}`, items: [], rows: [], sheets: [], note: "empty demo fixture" },
    };
  }
  return { body };
}
