import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  CLASSIFICATION_TYPES,
  VOTER_ID_TYPES,
  colocatorKey,
  emptyVriForm,
  formFromRecord,
  registerBody,
} from "./vriForm.js";

describe("registerBody", () => {
  it("keeps ZTE required names and precinct", () => {
    const form = emptyVriForm();
    form.given = "Ada";
    form.family = "Lovelace";
    form.precinct = "p1";
    const body = registerBody(form);
    assert.equal(body["@type"], "ZTE.RegisterVoter");
    assert.equal(body.given_name, "Ada");
    assert.equal(body.family_name, "Lovelace");
    assert.equal(body.precinct_id, "p1");
    assert.equal(body.Voter.Name.FirstName, "Ada");
    assert.equal(body.Voter.Name.LastName, "Lovelace");
  });

  it("round-trips VRI person, address, ids, and classifications", () => {
    const form = emptyVriForm();
    form.given = "Hedy";
    form.family = "Lamarr";
    form.middle = "Eva";
    form.suffix = "Jr";
    form.streetNumber = "10";
    form.streetName = "Main St";
    form.city = "Juneau";
    form.state = "AK";
    form.zip = "99801";
    form.email = "hedy@example.test";
    form.dob = "1914-11-09";
    form.party = "independent";
    form.havaIdRequired = true;
    form.district = "Juneau";
    form.ids = [{ type: "drivers-license", value: "AK-1", attestNoSuchId: false }];
    form.classifications["united-states-citizen"] = "yes";
    form.classifications["felon"] = "no";
    form.ballotRequest = "permanent";
    form.helperType = "assistant";
    form.helperName = "George Antheil";
    const body = registerBody(form);
    assert.equal(body.Voter.ResidenceAddress.CompleteStreetName, "Main St");
    assert.equal(body.Voter.DateOfBirth, "1914-11-09");
    assert.equal(body.Voter.VoterId[0].Type, "drivers-license");
    assert.equal(body.HavaIdRequired, true);
    assert.equal(body.BallotRequest["@type"], "VRI.PermanentBallotRequest");
    const back = formFromRecord({ ...body, given_name: "Hedy", family_name: "Lamarr", precinct_id: "p1" });
    assert.equal(back.city, "Juneau");
    assert.equal(back.email, "hedy@example.test");
    assert.equal(back.classifications["united-states-citizen"], "yes");
    assert.equal(back.helperName, "George Antheil");
    assert.equal(back.ids[0].value, "AK-1");
  });

  it("stores catalog party, lat/long, and building colocator", () => {
    const form = emptyVriForm();
    form.given = "Ada";
    form.family = "Lovelace";
    form.streetNumber = "125";
    form.streetName = "E 8th Ave";
    form.city = "Eugene";
    form.state = "OR";
    form.zip = "97401";
    form.party = "Democratic";
    form.partyAbbreviation = "DEM";
    form.latitude = "44.04962";
    form.longitude = "-123.10503";
    form.geocodeStatus = "ok";
    const body = registerBody(form);
    assert.equal(body.Voter.Party.Name, "Democratic");
    assert.equal(body.Voter.Party.Abbreviation, "DEM");
    assert.equal(body.Voter.ResidenceAddress.AddressLatitude, 44.04962);
    assert.equal(body.colocator, "LL:44.0496:-123.1050");
    assert.equal(body.geocode_status, "ok");
    assert.equal(colocatorKey("44.04962", "-123.10503"), "LL:44.0496:-123.1050");
    const back = formFromRecord({ ...body, given_name: "Ada", family_name: "Lovelace", precinct_id: "p1" });
    assert.equal(back.partyAbbreviation, "DEM");
    assert.equal(back.geocodeStatus, "ok");
  });

  it("covers NIST classification and id type lists", () => {
    assert.ok(CLASSIFICATION_TYPES.includes("citizen-abroad-never-resided"));
    assert.ok(VOTER_ID_TYPES.includes("ssn4"));
  });
});
