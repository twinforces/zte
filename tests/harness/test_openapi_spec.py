"""The YAML contract is the API. FastAPI must not grow a second dialect."""

from __future__ import annotations

from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from app import SPEC_PATH, create_app
from http_helpers import cmd

IMPLEMENTED_COMMANDS = {
    "EnrollHardwareKey",
    "RevokeHardwareKey",
    "CompensateCommand",
    "RegisterVoter",
    "SoftDeleteVoter",
    "EndorsePending",
    "PublishRollCutoff",
    "BeginPasskeyChallenge",
    "FinishPasskeyRegister",
    "FinishPasskeyUnlock",
    "DefineContest",
    "DefineOption",
    "DefineParty",
    "DefineReportingUnit",
    "DefineOffice",
    "DefineElectionAdministration",
    "DefinePollingLocation",
    "DefineHeader",
    "DefineCoalition",
    "SubmitElectionDefinition",
    "RecordPartyRegistration",
    "SoftDeleteNistObject",
    "RecordElectionEvent",
    "RecordVoterParticipation",
    "RecordBallotRequestResponse",
    "RecordExpectedConfig",
    "RecordObservedConfig",
    "SignConfigChange",
    "CheckPhaseItem",
    "SoftDeleteContest",
    "SoftDeleteOption",
    "SoftDeleteParty",
    "AssignStyleContest",
    "SoftDeleteStyleContest",
    "PublishBallotDefinition",
    "IssueBallotSheet",
    "GenerateTestDeck",
    "PrintIssuedSheet",
    "PrintIssuedBatch",
    "PrintPoisonBatch",
    "LoadCanaryEnvelope",
    "RecordCanaryClaim",
    "RevealCanary",
    "NoteImageCommitment",
}
IMPLEMENTED_QUERIES = {
    "PersonalStatus",
    "Eligibility",
    "Aliveness",
    "HardwareKey",
    "ListHardwareKeys",
    "Compensation",
    "OfficialVoterRecord",
    "ListVoters",
    "RecordHistory",
    "AddressUses",
    "PrecinctMirror",
    "PublicAggregates",
    "SystemIdentification",
    "SignedHashValidation",
    "SoftwareInventory",
    "MarkThresholdReport",
    "TestDeck",
    "ConfigProbe",
    "HardwareInventory",
    "PhaseChecklists",
    "LastNameFrequencies",
    "FirstNameFrequencies",
    "ListPendingProposals",
    "ListContests",
    "ListParties",
    "ListReportingUnits",
    "ListOffices",
    "ListElectionAdministrations",
    "ListPollingLocations",
    "ListHeaders",
    "ListCoalitions",
    "ListPartyRegistrations",
    "ElectionEventLog",
    "VoterParticipation",
    "VoterRecordResults",
    "ListBallotStyles",
    "NextCloneName",
    "NextMeasureLine",
    "NextPrintedCode",
    "BallotIssuePublicKey",
    "BallotFacePreview",
    "PublishedBallotDefinition",
    "ListPublishedBallotDefinitions",
    "ListPrinters",
    "ProofingReports",
    "CanaryPage",
    "CanaryEnvelopeStatus",
}
FORBIDDEN_IN_SPEC = {"HardDelete", "HardDeleteVoter", "PurgeVoter", "EraseVoter"}


def _spec() -> dict:
    return yaml.safe_load(Path(SPEC_PATH).read_text())


def test_spec_file_is_the_repo_yaml() -> None:
    assert SPEC_PATH.name == "zte-cqrs.yaml"
    assert SPEC_PATH.is_file()


def test_hard_delete_is_not_in_the_spec() -> None:
    spec = _spec()
    commands = spec["paths"]["/commands/{name}"]["post"]["parameters"][0]["schema"]["enum"]
    for name in FORBIDDEN_IN_SPEC:
        assert name not in commands


def test_implemented_names_are_in_the_spec() -> None:
    spec = _spec()
    commands = set(spec["paths"]["/commands/{name}"]["post"]["parameters"][0]["schema"]["enum"])
    queries = set(spec["paths"]["/queries/{name}"]["get"]["parameters"][0]["schema"]["enum"])
    assert IMPLEMENTED_COMMANDS <= commands
    assert IMPLEMENTED_QUERIES <= queries


def test_fastapi_docs_serve_the_yaml() -> None:
    client = TestClient(create_app(":memory:"))
    spec = client.get("/openapi.json").json()
    commands = spec["paths"]["/commands/{name}"]["post"]["parameters"][0]["schema"]["enum"]
    assert "RegisterVoter" in commands
    assert "HardDeleteVoter" not in commands
    assert "ListPendingProposals" in spec["paths"]["/queries/{name}"]["get"]["parameters"][0]["schema"]["enum"]
    assert spec["paths"]["/preview/ballot.png"]["get"]["operationId"] == "previewBallotPng"
    assert spec["paths"]["/preview/ballot.pdf"]["get"]["operationId"] == "previewBallotPdf"
    assert spec["paths"]["/preview/ballot-style.pdf"]["get"]["operationId"] == "previewBallotStylePdf"
    assert spec["paths"]["/preview/ballot-overlay.pdf"]["get"]["operationId"] == "previewBallotOverlayPdf"
    assert spec["paths"]["/export/ballot-definition.yaml"]["get"]["operationId"] == "exportBallotDefinitionYaml"
    assert spec["paths"]["/export/ballot-definition.json"]["get"]["operationId"] == "exportBallotDefinitionJson"
    docs = client.get("/docs")
    assert docs.status_code == 200


def test_demo_swagger_page_is_the_full_contract() -> None:
    html = Path(__file__).resolve().parents[2] / "docs" / "demo" / "swagger.html"
    text = html.read_text(encoding="utf-8")
    assert "openapi/zte-cqrs.yaml" in text
    assert "docExpansion" in text
    assert '"full"' in text
    spec = _spec()
    assert "/preview/ballot.pdf" in spec["paths"]
    assert "/preview/ballot-style.pdf" in spec["paths"]
    assert "/preview/ballot-overlay.pdf" in spec["paths"]
    assert "/preview/ballot.png" in spec["paths"]
    assert "/export/ballot-definition.yaml" in spec["paths"]
    assert "/export/ballot-definition.json" in spec["paths"]


def test_list_pending_requires_actor_and_shows_proposal(client: TestClient) -> None:
    denied = client.get("/queries/ListPendingProposals")
    assert denied.status_code == 401
    r = cmd(
        client,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
        },
    )
    pid = r.json()["proposal_id"]
    listed = client.get(
        "/queries/ListPendingProposals",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert listed.status_code == 200
    ids = {p["id"] for p in listed.json()["body"]["proposals"]}
    assert pid in ids
