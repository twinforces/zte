/** Reporting units clerks assign as a voter precinct. County and city stay out. */

export function precinctsFromList(body) {
  return (body?.items || []).filter(
    (u) => String(u.Type || "").toLowerCase() === "precinct" && u.valid !== false,
  );
}

export function precinctRowsFromQueryData(data) {
  return precinctsFromList(data?.ListReportingUnits);
}
