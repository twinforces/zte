/** Clerk RegisterVoter body from NIST SP 1500-102 VRI. ZTE still requires
 * given_name, family_name, precinct_id for frequencies and the precinct mirror.
 */

export const CLASSIFICATION_TYPES = [
  "united-states-citizen",
  "eighteen-on-election-day",
  "felon",
  "restored-felon",
  "permanently-denied",
  "deceased",
  "declared-incompetent",
  "protected-voter",
  "active-duty",
  "active-duty-spouse-or-dependent",
  "activated-national-guard",
  "citizen-abroad-intent-to-return",
  "citizen-abroad-never-resided",
  "citizen-abroad-return-uncertain",
  "other",
];

export const VOTER_ID_TYPES = [
  "drivers-license",
  "state-id",
  "ssn",
  "ssn4",
  "state-voter-registration-id",
  "local-voter-registration-id",
  "unspecified-document",
  "unspecified-document-with-name-and-address",
  "unspecified-document-with-photo-identification",
  "unknown",
  "other",
];

export const CONTACT_TYPES = ["email", "phone", "other"];
export const VOTER_STATUS = ["active", "inactive", "other"];
export const ASSERTION = ["", "yes", "no", "unknown", "other"];
export const SIGNATURE_SOURCES = ["voter", "dmv", "local", "state", "other"];
export const SIGNATURE_TYPES = ["electronic", "dynamic", "other"];
export const BALLOT_RECEIPT = ["mail", "email", "email-or-online", "fax", "online"];
export const REQUEST_METHODS = [
  "voter-via-election-registrars-office",
  "voter-via-mail",
  "voter-via-internet",
  "voter-via-email",
  "voter-via-fax",
  "motor-vehicle-office",
  "public-assistance-office",
  "armed-forces-recruitment-office",
  "state-funded-agency-serving-persons-with-disabilities",
  "other-agency-designated-by-state",
  "registration-drive-from-advocacy-group-or-political-party",
  "unknown",
  "other",
];
export const REQUEST_FORMS = ["nvra", "fpca", "other"];
export const REQUEST_TYPES = ["registration", "lookup", "ballot-request", "other"];
export const HELPER_TYPES = ["", "assistant", "witness"];

export const VOTE_VARIATIONS = [
  "n-of-m",
  "plurality",
  "majority",
  "approval",
  "cumulative",
  "rcv",
  "borda",
  "proportional",
  "range",
  "super-majority",
  "other",
];

export const GEOCODE_STATUS = ["pending", "ok", "bad"];

export function colocatorKey(lat, lon) {
  const la = Number(lat);
  const lo = Number(lon);
  if (!Number.isFinite(la) || !Number.isFinite(lo)) return "";
  return `LL:${la.toFixed(4)}:${lo.toFixed(4)}`;
}

export const MEASUREMENT_UNITS = ["in", "mm", "pt", "pc"];
export const ORIENTATIONS = ["portrait", "landscape"];
export const CAPTURE_METHODS = ["omr", "mcdf"];

export function emptyVriForm() {
  const classifications = {};
  for (const t of CLASSIFICATION_TYPES) classifications[t] = "";
  return {
    given: "",
    family: "",
    precinct: "p1",
    prefix: "",
    middle: "",
    suffix: "",
    fullName: "",
    previousFirst: "",
    previousLast: "",
    dob: "",
    gender: "",
    ethnicity: "",
    party: "",
    partyAbbreviation: "",
    latitude: "",
    longitude: "",
    geocodeStatus: "pending",
    streetNumber: "",
    streetName: "",
    city: "",
    state: "",
    zip: "",
    mailingSame: true,
    mailStreetNumber: "",
    mailStreetName: "",
    mailCity: "",
    mailState: "",
    mailZip: "",
    prevStreetNumber: "",
    prevStreetName: "",
    prevCity: "",
    prevState: "",
    prevZip: "",
    email: "",
    phone: "",
    otherContact: "",
    voterStatus: "active",
    otherStatus: "",
    havaIdRequired: false,
    district: "",
    locality: "",
    pollingLocation: "",
    electionAdministration: "",
    ids: [{ type: "local-voter-registration-id", value: "", attestNoSuchId: false }],
    classifications,
    signatureSource: "voter",
    signatureType: "electronic",
    requestMethod: "voter-via-election-registrars-office",
    requestForm: "nvra",
    requestType: "registration",
    selectedLanguage: "en",
    ballotRequest: "none",
    electionName: "",
    electionStart: "",
    ballotStart: "",
    ballotEnd: "",
    ballotReceipt: "mail",
    helperType: "",
    helperName: "",
  };
}

function numberedAddress(number, street, city, state, zip) {
  if (!number && !street && !city && !state && !zip) return null;
  const addr = {
    "@type": "addr.NumberedThoroughfareAddress_type",
  };
  if (number) addr.CompleteAddressNumber = number;
  if (street) addr.CompleteStreetName = street;
  if (city) addr.CompletePlaceName1 = city;
  if (state) addr.StateName = state;
  if (zip) addr.ZipCode = zip;
  return addr;
}

function reportingUnit(name, type) {
  if (!name) return null;
  return { "@type": "VRI.ReportingUnit", Type: type, Name: name };
}

export function registerBody(form) {
  const name = {
    "@type": "VRI.Name",
    FirstName: form.given,
    LastName: form.family,
  };
  if (form.prefix) name.Prefix = form.prefix;
  if (form.middle) name.MiddleName = [form.middle];
  if (form.suffix) name.Suffix = form.suffix;
  if (form.fullName) name.FullName = form.fullName;

  const residence = numberedAddress(
    form.streetNumber,
    form.streetName,
    form.city,
    form.state,
    form.zip,
  );
  const mailing = form.mailingSame
    ? null
    : numberedAddress(
        form.mailStreetNumber,
        form.mailStreetName,
        form.mailCity,
        form.mailState,
        form.mailZip,
      );
  const previousResidence = numberedAddress(
    form.prevStreetNumber,
    form.prevStreetName,
    form.prevCity,
    form.prevState,
    form.prevZip,
  );

  const contact = [];
  if (form.email) {
    contact.push({ "@type": "VRI.ContactMethod", Type: "email", Value: form.email });
  }
  if (form.phone) {
    contact.push({
      "@type": "VRI.PhoneContactMethod",
      Type: "phone",
      Value: form.phone,
    });
  }
  if (form.otherContact) {
    contact.push({
      "@type": "VRI.ContactMethod",
      Type: "other",
      Value: form.otherContact,
    });
  }

  const voterIds = (form.ids || [])
    .filter((row) => row.value || row.attestNoSuchId)
    .map((row) => {
      const id = { "@type": "VRI.VoterId", Type: row.type };
      if (row.value) id.StringValue = row.value;
      if (row.attestNoSuchId) id.AttestNoSuchId = true;
      return id;
    });

  const classifications = CLASSIFICATION_TYPES.filter(
    (t) => form.classifications && form.classifications[t],
  ).map((t) => ({
    "@type": "VRI.VoterClassification",
    Type: t,
    Assertion: form.classifications[t],
  }));

  const voter = {
    "@type": "VRI.Voter",
    Name: name,
  };
  const lat = form.latitude === "" ? NaN : Number(form.latitude);
  const lon = form.longitude === "" ? NaN : Number(form.longitude);
  if (residence && Number.isFinite(lat) && Number.isFinite(lon)) {
    residence.AddressLatitude = lat;
    residence.AddressLongitude = lon;
  }
  if (residence) voter.ResidenceAddress = residence;
  if (form.mailingSame && residence) voter.ResidenceAddressIsMailingAddress = true;
  if (mailing) voter.MailingAddress = mailing;
  if (previousResidence) voter.PreviousResidenceAddress = previousResidence;
  if (form.previousFirst || form.previousLast) {
    voter.PreviousName = {
      "@type": "VRI.Name",
      FirstName: form.previousFirst,
      LastName: form.previousLast,
    };
  }
  if (form.dob) voter.DateOfBirth = form.dob;
  if (form.gender) voter.Gender = form.gender;
  if (form.ethnicity) voter.Ethnicity = form.ethnicity;
  if (form.party || form.partyAbbreviation) {
    const party = { "@type": "VRI.Party" };
    if (form.party) party.Name = form.party;
    if (form.partyAbbreviation) party.Abbreviation = form.partyAbbreviation;
    voter.Party = party;
  }
  if (contact.length) voter.ContactMethod = contact;
  if (voterIds.length) voter.VoterId = voterIds;
  if (classifications.length) voter.VoterClassification = classifications;
  if (form.signatureSource || form.signatureType) {
    voter.Signature = {
      "@type": "VRI.Signature",
      Source: form.signatureSource || "voter",
      Type: form.signatureType || "electronic",
    };
  }

  const body = {
    "@type": "ZTE.RegisterVoter",
    given_name: form.given,
    family_name: form.family,
    precinct_id: form.precinct,
    Voter: voter,
    VoterStatus: form.voterStatus,
    HavaIdRequired: Boolean(form.havaIdRequired),
    RequestMethod: form.requestMethod,
    Form: form.requestForm,
    Type: [form.requestType],
    SelectedLanguage: form.selectedLanguage,
  };
  if (form.otherStatus) body.OtherStatus = form.otherStatus;
  const district = reportingUnit(form.district, "county");
  if (district) body.District = [district];
  const locality = reportingUnit(form.locality, "city");
  if (locality) body.Locality = [locality];
  const poll = reportingUnit(form.pollingLocation, "polling-place");
  if (poll) body.PollingLocation = poll;
  if (form.electionAdministration) {
    body.ElectionAdministration = {
      "@type": "VRI.ElectionAdministration",
      Name: form.electionAdministration,
    };
  }
  if (form.ballotRequest === "permanent") {
    body.BallotRequest = {
      "@type": "VRI.PermanentBallotRequest",
      BallotReceiptPreference: [form.ballotReceipt],
    };
  } else if (form.ballotRequest === "temporal") {
    body.BallotRequest = {
      "@type": "VRI.TemporalBallotRequest",
      StartDate: form.ballotStart,
      EndDate: form.ballotEnd,
      BallotReceiptPreference: [form.ballotReceipt],
    };
  } else if (form.ballotRequest === "election-based") {
    body.BallotRequest = {
      "@type": "VRI.ElectionBasedBallotRequest",
      Election: {
        "@type": "VRI.Election",
        Name: form.electionName || "general",
        StartDate: form.electionStart || "2026-11-03",
      },
      BallotReceiptPreference: [form.ballotReceipt],
    };
  }
  if (Number.isFinite(lat) && Number.isFinite(lon)) {
    body.LatLng = {
      "@type": "VRI.LatLng",
      Latitude: lat,
      Longitude: lon,
      Source: "clerk",
    };
    body.colocator = colocatorKey(lat, lon);
  }
  if (form.geocodeStatus) body.geocode_status = form.geocodeStatus;
  if (form.helperType) {
    const helper = { "@type": "VRI.RequestHelper", Type: form.helperType };
    if (form.helperName) {
      helper.Name = { "@type": "VRI.Name", FullName: form.helperName };
    }
    body.RequestHelper = [helper];
  }
  return body;
}

function addrParts(addr) {
  if (!addr || typeof addr !== "object") {
    return { number: "", street: "", city: "", state: "", zip: "" };
  }
  return {
    number: addr.CompleteAddressNumber || "",
    street: addr.CompleteStreetName || "",
    city: addr.CompletePlaceName1 || "",
    state: addr.StateName || "",
    zip: addr.ZipCode || "",
  };
}

export function formFromRecord(rec) {
  const next = emptyVriForm();
  if (!rec) return next;
  next.given = rec.given_name || rec.Voter?.Name?.FirstName || "";
  next.family = rec.family_name || rec.Voter?.Name?.LastName || "";
  next.precinct = rec.precinct_id || next.precinct;
  const voter = rec.Voter || {};
  const name = voter.Name || {};
  next.prefix = name.Prefix || "";
  next.middle = Array.isArray(name.MiddleName) ? name.MiddleName[0] || "" : "";
  next.suffix = name.Suffix || "";
  next.fullName = name.FullName || "";
  const prev = voter.PreviousName || {};
  next.previousFirst = prev.FirstName || "";
  next.previousLast = prev.LastName || "";
  next.dob = voter.DateOfBirth || "";
  next.gender = voter.Gender || "";
  next.ethnicity = voter.Ethnicity || "";
  next.party = voter.Party?.Name || "";
  next.partyAbbreviation = voter.Party?.Abbreviation || "";
  next.latitude = String(
    voter.ResidenceAddress?.AddressLatitude ?? rec.LatLng?.Latitude ?? "",
  );
  next.longitude = String(
    voter.ResidenceAddress?.AddressLongitude ?? rec.LatLng?.Longitude ?? "",
  );
  next.geocodeStatus = rec.geocode_status || next.geocodeStatus;
  const res = addrParts(voter.ResidenceAddress);
  next.streetNumber = res.number;
  next.streetName = res.street;
  next.city = res.city;
  next.state = res.state;
  next.zip = res.zip;
  next.mailingSame = Boolean(voter.ResidenceAddressIsMailingAddress) || !voter.MailingAddress;
  const mail = addrParts(voter.MailingAddress);
  next.mailStreetNumber = mail.number;
  next.mailStreetName = mail.street;
  next.mailCity = mail.city;
  next.mailState = mail.state;
  next.mailZip = mail.zip;
  const prevA = addrParts(voter.PreviousResidenceAddress);
  next.prevStreetNumber = prevA.number;
  next.prevStreetName = prevA.street;
  next.prevCity = prevA.city;
  next.prevState = prevA.state;
  next.prevZip = prevA.zip;
  for (const c of voter.ContactMethod || []) {
    if (c.Type === "email") next.email = c.Value || "";
    else if (c.Type === "phone") next.phone = c.Value || "";
    else if (c.Type === "other") next.otherContact = c.Value || "";
  }
  next.ids =
    (voter.VoterId || []).map((id) => ({
      type: id.Type || "other",
      value: id.StringValue || "",
      attestNoSuchId: Boolean(id.AttestNoSuchId),
    })) || next.ids;
  if (!next.ids.length) next.ids = emptyVriForm().ids;
  for (const c of voter.VoterClassification || []) {
    if (c.Type) next.classifications[c.Type] = c.Assertion || "";
  }
  next.signatureSource = voter.Signature?.Source || next.signatureSource;
  next.signatureType = voter.Signature?.Type || next.signatureType;
  next.voterStatus = rec.VoterStatus || next.voterStatus;
  next.otherStatus = rec.OtherStatus || "";
  next.havaIdRequired = Boolean(rec.HavaIdRequired);
  next.district = rec.District?.[0]?.Name || "";
  next.locality = rec.Locality?.[0]?.Name || "";
  next.pollingLocation = rec.PollingLocation?.Name || "";
  next.electionAdministration = rec.ElectionAdministration?.Name || "";
  next.requestMethod = rec.RequestMethod || next.requestMethod;
  next.requestForm = rec.Form || next.requestForm;
  next.requestType = rec.Type?.[0] || next.requestType;
  next.selectedLanguage = rec.SelectedLanguage || next.selectedLanguage;
  const br = rec.BallotRequest;
  if (br?.["@type"] === "VRI.PermanentBallotRequest") next.ballotRequest = "permanent";
  else if (br?.["@type"] === "VRI.TemporalBallotRequest") {
    next.ballotRequest = "temporal";
    next.ballotStart = br.StartDate || "";
    next.ballotEnd = br.EndDate || "";
  } else if (br?.["@type"] === "VRI.ElectionBasedBallotRequest") {
    next.ballotRequest = "election-based";
    next.electionName = br.Election?.Name || "";
    next.electionStart = br.Election?.StartDate || "";
  }
  if (br?.BallotReceiptPreference?.[0]) next.ballotReceipt = br.BallotReceiptPreference[0];
  const helper = rec.RequestHelper?.[0];
  if (helper) {
    next.helperType = helper.Type || "";
    next.helperName = helper.Name?.FullName || "";
  }
  return next;
}
