"""Ten proofing reports, not ninety.

Named clerk checks over a published Ballot Definition: roster, vote-for,
page/column, oval count, similar-name emoji, language, style hash, overlay U,
precinct-to-style, printer PDF hash.
"""

from __future__ import annotations

from emoji_designer import names_are_similar


def _report(report_id: str, title: str, status: str, rows: list, **extra) -> dict:
    rec = {
        "id": report_id,
        "title": title,
        "status": status,
        "row_count": len(rows),
        "rows": rows,
    }
    rec.update(extra)
    return rec


def _faces(published: dict | None) -> list:
    book = (published or {}).get("book") or {}
    return list(book.get("faces") or [])


def _column_of(region: dict, width: int) -> int:
    x = int(region.get("x") or 0)
    if width <= 0:
        return 1
    return 1 if x < width // 2 else 2


def proofing_reports(
    *,
    published: dict | None,
    contests: list | None = None,
    print_jobs: list | None = None,
    overlay_u: str | None = None,
) -> dict:
    faces = _faces(published)
    contests = list(contests or [])
    print_jobs = list(print_jobs or [])
    roster_rows = []
    vote_rows = []
    for c in contests:
        cid = str(c.get("id") or "")
        vf = int(c.get("vote_for") or 1)
        vote_rows.append({"contest_id": cid, "name": c.get("name"), "vote_for": vf})
        for o in c.get("options") or []:
            roster_rows.append(
                {
                    "contest_id": cid,
                    "option_id": o.get("id"),
                    "name": o.get("name"),
                    "party_id": o.get("party_id"),
                }
            )
    roster = _report(
        "roster",
        "Contest and option roster",
        "ok" if roster_rows else "warn",
        roster_rows,
    )
    vote = _report(
        "vote_for",
        "Vote-for per contest",
        "ok" if vote_rows else "warn",
        vote_rows,
    )

    page_rows = []
    oval_by_contest: dict[str, int] = {}
    for face in faces:
        page = int(face.get("page") or 1)
        width = int(face.get("width") or 0)
        for region in face.get("selection_regions") or []:
            cid = str(region.get("contest_id") or "")
            oval_by_contest[cid] = oval_by_contest.get(cid, 0) + 1
            page_rows.append(
                {
                    "contest_id": cid,
                    "option_id": region.get("option_id"),
                    "page": page,
                    "column": _column_of(region, width),
                }
            )
    pages = _report(
        "page_column",
        "Page and column per oval",
        "ok" if page_rows else "warn",
        page_rows,
    )

    defined = {}
    for c in contests:
        defined[str(c.get("id") or "")] = len(c.get("options") or [])
    oval_rows = []
    oval_status = "ok"
    ids = sorted(set(defined) | set(oval_by_contest))
    for cid in ids:
        if not cid:
            continue
        want = defined.get(cid, 0)
        got = oval_by_contest.get(cid, 0)
        ok = want == got and want > 0
        if not ok:
            oval_status = "fail" if want or got else oval_status
        oval_rows.append(
            {
                "contest_id": cid,
                "definition_options": want,
                "ovals": got,
                "match": ok,
            }
        )
    if not oval_rows:
        oval_status = "warn"
    ovals = _report(
        "oval_count",
        "Oval count versus definition",
        oval_status,
        oval_rows,
    )

    similar_rows = []
    similar_status = "ok"
    by_contest: dict[str, list] = {}
    for c in contests:
        by_contest.setdefault(str(c.get("id") or ""), list(c.get("options") or []))
    for cid, opts in by_contest.items():
        named = [o for o in opts if str(o.get("name") or "").strip()]
        for i, a in enumerate(named):
            for b in named[i + 1 :]:
                if not names_are_similar(str(a.get("name")), str(b.get("name"))):
                    continue
                sa = a.get("sequence") or []
                sb = b.get("sequence") or []
                ok = bool(sa) and bool(sb) and sa != sb
                if not ok:
                    similar_status = "fail"
                similar_rows.append(
                    {
                        "contest_id": cid,
                        "a": a.get("name"),
                        "b": b.get("name"),
                        "distinct_emoji": ok,
                    }
                )
    similar = _report(
        "similar_name_emoji",
        "Similar names have distinct emoji sequences",
        similar_status if similar_rows else "ok",
        similar_rows,
    )

    pub = published or {}
    langs = sorted(
        {
            str(face.get("language") or pub.get("language") or "en")
            for face in faces
        }
        or {"en"}
    )
    language = _report(
        "language",
        "Language completeness",
        "ok" if langs else "warn",
        [{"language": lang} for lang in langs],
        note="Oregon VBM floor is English; extra languages are extra faces, not a 15-language cert list.",
    )

    style_rows = []
    for key in ("yaml_sha256",):
        sha = (published or {}).get(key)
        if sha:
            style_rows.append({"kind": key, "sha256": sha})
    book = (published or {}).get("book") or {}
    for i, face in enumerate(faces):
        sha = face.get("style_page_sha256") or face.get("png_sha256")
        if sha:
            style_rows.append(
                {"kind": "style_page", "page": face.get("page") or i + 1, "sha256": sha}
            )
    if (published or {}).get("style_page_sha256"):
        hashes = published["style_page_sha256"]
        if isinstance(hashes, list):
            for i, sha in enumerate(hashes):
                style_rows.append({"kind": "style_page", "page": i + 1, "sha256": sha})
        elif hashes:
            style_rows.append({"kind": "style_page", "sha256": hashes})
    style = _report(
        "style_hash",
        "Style hash",
        "ok" if style_rows else "warn",
        style_rows,
        yaml_sha256=(published or {}).get("yaml_sha256"),
    )

    sample_u = overlay_u or book.get("printed_code") or (published or {}).get("id")
    overlay = _report(
        "overlay_u",
        "Overlay U sample",
        "ok" if sample_u else "warn",
        [{"printed_code": sample_u, "template": bool(book.get("template"))}]
        if sample_u
        else [],
    )

    precinct_id = (published or {}).get("precinct_id")
    style_id = (published or {}).get("ballot_style_id") or book.get("ballot_style_id")
    precinct = _report(
        "precinct_style",
        "Precinct to style map",
        "ok" if precinct_id or style_id else "warn",
        [
            {
                "precinct_id": precinct_id,
                "ballot_style_id": style_id,
                "page_count": (published or {}).get("page_count")
                or book.get("page_count"),
            }
        ]
        if precinct_id or style_id
        else [],
    )

    pdf_rows = [
        {
            "printed_code": j.get("printed_code"),
            "printer_id": j.get("printer_id"),
            "pdf_sha256": j.get("pdf_sha256"),
        }
        for j in print_jobs
        if j.get("pdf_sha256")
    ]
    printer = _report(
        "printer_pdf",
        "Printer PDF hash",
        "ok" if pdf_rows else "warn",
        pdf_rows,
    )

    reports = [
        roster,
        vote,
        pages,
        ovals,
        similar,
        language,
        style,
        overlay,
        precinct,
        printer,
    ]
    return {
        "@type": "ZTE.ProofingReports",
        "report_count": len(reports),
        "reports": reports,
        "definition_id": (published or {}).get("id"),
        "precinct_id": precinct_id,
    }
