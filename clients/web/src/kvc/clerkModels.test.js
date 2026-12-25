import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { typeFromField, getRequest } from "grumpy-react";
import { CLERK_FIELDS, MODELS, mergeModels } from "./clerkModels.js";
import { GENERATED_MODELS } from "./generatedModels.js";
import "../requestRepo.js";

describe("generation gap", () => {
  it("keeps clerk help when the generated base is only types", () => {
    const base = {
      DefineParty: { fields: { abbreviation: { type: "string", required: true } } },
    };
    const clerk = {
      DefineParty: {
        fields: {
          abbreviation: { label: "abbreviation", placeholder: "DEM", subText: "id" },
        },
      },
    };
    const merged = mergeModels(base, clerk);
    assert.equal(merged.DefineParty.fields.abbreviation.type, "string");
    assert.equal(merged.DefineParty.fields.abbreviation.required, true);
    assert.equal(merged.DefineParty.fields.abbreviation.placeholder, "DEM");
    assert.equal(merged.DefineParty.fields.abbreviation.subText, "id");
  });

  it("does not put help text on the generated file", () => {
    const abbr = GENERATED_MODELS.DefineParty.fields.abbreviation;
    assert.equal(abbr.placeholder, undefined);
    assert.equal(abbr.infoContent, undefined);
    assert.equal(abbr.label, undefined);
    assert.ok(CLERK_FIELDS.DefineParty.fields.abbreviation.infoContent);
    assert.ok(MODELS.DefineParty.fields.abbreviation.infoContent);
    assert.equal(MODELS.DefineParty.fields.abbreviation.type, "string");
  });
});

describe("smart fields", () => {
  it("copies field help onto the type and maps error codes", () => {
    const t = typeFromField(MODELS.DefineParty.fields.abbreviation);
    assert.equal(t.getPlaceholder(), "DEM");
    assert.match(t.getSubText(), /party catalog/);
    assert.equal(t.getInfoTitle(), "Party abbreviation");
    assert.match(t.getInfoContent(), /closed primaries/);
    assert.equal(t.validate(""), "required");
    assert.equal(t.errorMessage("required"), "This field is required");
  });

  it("says the numeric floor in the error, not a code", () => {
    const t = typeFromField(MODELS.DefineContest.fields.vote_for);
    assert.equal(t.getRightLabel(), "choices");
    assert.equal(t.validate(0), "below minimum");
    assert.equal(t.errorMessage("below minimum"), "Must be at least 1");
  });

  it("names a registered list GET on every to-one pointer", () => {
    const pointers = [
      MODELS.DefineContest.fields.ElectionDistrictId,
      MODELS.DefineContest.fields.PrimaryPartyIds,
      MODELS.DefineOption.fields.contest_id,
      MODELS.DefineOption.fields.party_id,
      MODELS.AssignStyleContest.fields.precinct_id,
      MODELS.AssignStyleContest.fields.split_of,
      MODELS.DefineOffice.fields.ElectionDistrictId,
      MODELS.DefineCoalition.fields.ContestIds,
      MODELS.DefineCoalition.fields.PartyIds,
      MODELS.RecordPartyRegistration.fields.PartyId,
      MODELS.RecordPartyRegistration.fields.GpUnitId,
      MODELS.PublishBallotDefinition.fields.precinct_id,
      MODELS.PublishBallotDefinition.fields.party_id,
      MODELS.RegisterVoter.fields.precinct_id,
    ];
    for (const field of pointers) {
      assert.equal(getRequest(field.request).name, field.request);
    }
  });

  it("covers option and style fields with clerk help", () => {
    const seq = typeFromField(MODELS.DefineOption.fields.sequence);
    assert.match(seq.getSubText(), /Comma-separated/);
    const precinct = typeFromField(MODELS.AssignStyleContest.fields.precinct_id);
    assert.equal(precinct.getPlaceholder(), "p1");
    const rot = typeFromField(MODELS.AssignStyleContest.fields.rotation_index);
    assert.match(rot.getSubText(), /Rotate option order/);
    const variation = typeFromField(MODELS.DefineContest.fields.VoteVariation);
    assert.ok(variation.values.some((v) => v.value === "n-of-m"));
    const primary = typeFromField({
      ...MODELS.DefineContest.fields.PrimaryPartyIds,
      values: [{ value: "DEM", label: "DEM · Democratic" }],
    });
    assert.equal(primary.values[0].value, "");
    assert.equal(primary.validate(""), null);
  });
});
