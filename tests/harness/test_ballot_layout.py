"""List → 300 dpi letter grid. Candidates are election definition, not VRI."""

from __future__ import annotations

from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from http_helpers import cmd
from itertools import permutations

from uuidv7 import uuidv4, uuidv7

from layout import (
    BARCODE_H,
    BOX_INSET,
    BODY_FONT_PX,
    COL_W,
    CONTEST_FONT_PX,
    CONTEST_LINE_H,
    FORM_DM,
    GROUP_FONT_PX,
    HEADER_GAP,
    CONTENT_TOP,
    HEIGHT,
    MARGIN,
    MIN_FONT_PX,
    PARTY_FONT_PX,
    PARTY_LINE_H,
    RAIL_W,
    TITLE_FONT_PX,
    VOTE_FOR_FONT_PX,
    VOTE_FOR_GAP,
    WIDTH,
    col_x,
    _STYLE_PAGE_CACHE,
    _font,
    _font_bold,
    cached_style_page,
    clear_style_page_cache,
    layout_ballot,
    layout_style,
    overlay_rects,
    paint_book_png,
    paint_png,
    render_overlay_page,
    stamp_book,
    style_page_hash,
)


def _spec(**extra):
    body = {
        "ballot_style_id": "style-demo",
        "printed_code": "U-DEMO-1",
        "instrument": "Official ballot",
        "jurisdiction": "Sample County",
        "election": "Municipal Election · November 3, 2026",
        "title": "Sample Municipal 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🐴"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "options": [
                    {
                        "id": "dan",
                        "name": "Dan Sullivan",
                        "party_id": "a",
                        "sequence": ["🐴", "🍎"],
                    },
                    {
                        "id": "ada",
                        "name": "Ada Lovelace",
                        "party_id": "a",
                        "sequence": ["🐴", "⚽"],
                    },
                ],
            }
        ],
    }
    body.update(extra)
    return body


def test_layout_emits_fiducials_barcode_and_ovals() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    assert book["@type"] == "ZTE.BallotBook"
    assert book["page_count"] == 1
    face = book["faces"][0]
    assert face["dpi"] == 300
    assert face["width"] == WIDTH
    assert face["height"] == HEIGHT
    assert face["page"] == 1
    shapes = {f["corner"]: f["shape"] for f in face["fiducials"]}
    assert shapes["ul"] == "square"
    assert shapes["lr"] == "circle"
    assert face["barcode"]["symbology"] == "qr"
    assert face["barcode"]["payload"] == "U-DEMO-1/p1"
    assert face["barcode"]["x"] == WIDTH - MARGIN - BARCODE_H
    assert face["barcode"]["x"] > WIDTH // 2
    assert face["barcode"]["corner"] == "ur"
    corners = {b["corner"]: b for b in face["barcodes"]}
    assert set(corners) == {"ur", "ll"}
    assert corners["ll"]["x"] == MARGIN
    assert corners["ll"]["y"] == HEIGHT - MARGIN - BARCODE_H
    assert corners["ur"]["payload"] == corners["ll"]["payload"]
    title = next(lab for lab in face["labels"] if lab["kind"] == "title")
    assert title["text"] == "Official ballot"
    assert title["x"] + 400 < face["barcode"]["x"]
    assert any(
        lab["kind"] == "jurisdiction" and lab["text"] == "Sample County"
        for lab in face["labels"]
    )
    assert any(
        lab["kind"] == "election" and "November 3, 2026" in lab["text"]
        for lab in face["labels"]
    )
    last = face["selection_regions"][-1]
    ll = corners["ll"]
    assert last["y"] + last["height"] <= ll["y"]
    opts = {r["option_id"]: r for r in face["selection_regions"]}
    assert set(opts) == {"dan", "ada"}
    assert opts["dan"]["contest_id"] == "mayor"
    assert opts["dan"]["unit"] == "px"
    assert opts["dan"]["y"] < opts["ada"]["y"]
    box = (face.get("contest_boxes") or [])[0]
    assert opts["dan"]["y"] >= box["y"] + box["header_h"] + HEADER_GAP
    rail = face.get("instruction_rail") or {}
    assert rail.get("title") == "Instructions to voters"
    assert rail["x"] + rail["width"] <= col_x(0)
    assert rail["width"] == RAIL_W
    form = face["form_code"]
    assert form["symbology"] == "data_matrix"
    assert form["payload"] == "style-demo/p1"
    assert form["text"] == "style-demo · p. 1 / 1"
    assert form["width"] == FORM_DM
    mid = (form["text_x"] + form["x"] + form["width"]) // 2
    assert abs(mid - WIDTH // 2) < 8
    assert form["x"] > ll["x"] + ll["width"] + BARCODE_H // 2
    circle = next(f for f in face["fiducials"] if f["corner"] == "lr")
    assert form["x"] + form["width"] < circle["x"]


def test_form_code_is_style_ink_not_overlay() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    face = book["faces"][0]
    form = face["form_code"]
    style = cached_style_page(face)
    overlay = render_overlay_page(face)

    def dark(im: Image.Image) -> int:
        n = 0
        for y in range(form["y"], form["y"] + form["height"], 3):
            for x in range(form["x"], form["x"] + form["width"], 3):
                if im.getpixel((x, y)) < 40:
                    n += 1
        return n

    assert dark(style) > 20
    assert dark(overlay) == 0
    text_dark = 0
    overlay_text = 0
    for y in range(form["text_y"], form["text_y"] + 28, 2):
        for x in range(form["text_x"], form["x"] - 4, 3):
            if style.getpixel((x, y)) < 40:
                text_dark += 1
            if overlay.getpixel((x, y)) < 40:
                overlay_text += 1
    assert text_dark > 10
    assert overlay_text == 0
    rects = overlay_rects(face)
    cx = form["x"] + form["width"] // 2
    cy = form["y"] + form["height"] // 2
    assert not any(
        x0 <= cx < x1 and y0 <= cy < y1 for x0, y0, x1, y1 in rects
    )
    stamped = stamp_book(book, "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee")
    assert stamped["faces"][0]["form_code"]["payload"] == "style-demo/p1"
    assert stamped["faces"][0]["barcode"]["payload"].startswith("aaaaaaaa-")


def test_paint_matches_layout_pixels() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    face = book["faces"][0]
    png = paint_png(face)
    im = Image.open(BytesIO(png))
    assert im.size == (WIDTH, HEIGHT)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    sq = face["fiducials"][0]
    # Interior of the UL square is inked.
    cx = sq["x"] + sq["width"] // 2
    cy = sq["y"] + sq["height"] // 2
    assert im.getpixel((cx, cy)) < 40
    oval = face["selection_regions"][0]
    # Empty oval: center is paper white; a stroke pixel is dark.
    ox = oval["x"] + oval["width"] // 2
    oy = oval["y"] + oval["height"] // 2
    assert im.getpixel((ox, oy)) > 200
    assert im.getpixel((oval["x"] + 2, oy)) < 80


def test_colliding_candidates_do_not_layout() -> None:
    spec = _spec()
    spec["contests"][0]["options"][1]["sequence"] = ["🐴", "🍎"]
    book, errors = layout_ballot(spec)
    assert book is None
    assert any(e["code"] == "collision" for e in errors)


def test_missing_u_rejected() -> None:
    book, errors = layout_ballot(_spec(printed_code=""))
    assert book is None
    assert any(e["code"] == "missing_u" for e in errors)


def test_uuidv7_is_rejected_as_printed_u() -> None:
    book, errors = layout_ballot(_spec(printed_code=uuidv7()))
    assert book is None
    assert any(e["code"] == "timestamped_u" for e in errors)


def test_uuidv4_is_accepted_as_printed_u() -> None:
    code = uuidv4()
    book, errors = layout_ballot(_spec(printed_code=code))
    assert errors == []
    assert book["printed_code"] == code
    assert book["faces"][0]["barcode"]["payload"] == f"{code}/p1"


def test_layout_packs_races_then_paginates() -> None:
    pairs = list(permutations(SLOPPY_EXAMPLE_ALLOW_LIST, 2))
    contests = []
    for i in range(16):
        a, b = pairs[i * 2], pairs[i * 2 + 1]
        contests.append(
            {
                "id": f"c{i}",
                "name": f"Race {i}",
                "options": [
                    {"id": f"c{i}a", "name": "Yes", "sequence": list(a)},
                    {"id": f"c{i}b", "name": "No", "sequence": list(b)},
                ],
            }
        )
    book, errors = layout_ballot(_spec(contests=contests, party_glyph={}))
    assert errors == []
    assert book["page_count"] >= 2
    assert book["faces"][0]["page_count"] == book["page_count"]
    payloads = [f["barcode"]["payload"] for f in book["faces"]]
    assert len(set(payloads)) == book["page_count"]
    ids = [r["option_id"] for f in book["faces"] for r in f["selection_regions"]]
    assert len(ids) == 32
    assert len(set(ids)) == 32
    stacked = paint_book_png(book)
    im = Image.open(BytesIO(stacked))
    assert im.size == (WIDTH, HEIGHT * book["page_count"])


def test_write_in_is_occupancy_plus_handwriting_crop() -> None:
    spec = _spec()
    spec["contests"][0]["write_in"] = True
    book, errors = layout_ballot(spec)
    assert errors == []
    face = book["faces"][0]
    ids = {r["option_id"] for r in face["selection_regions"]}
    assert ids == {"dan", "ada", "mayor:write-in"}
    assert len(face["write_in_boxes"]) == 1
    box = face["write_in_boxes"][0]
    assert box["@type"] == "ZTE.WriteInBox"
    assert box["option_id"] == "mayor:write-in"
    png = paint_png(face)
    im = Image.open(BytesIO(png))
    oval = next(
        r for r in face["selection_regions"] if r["option_id"] == "mayor:write-in"
    )
    ox = oval["x"] + oval["width"] // 2
    oy = oval["y"] + oval["height"] // 2
    assert im.getpixel((ox, oy)) > 200
    assert im.getpixel((oval["x"] + 2, oy)) < 80
    assert im.getpixel((box["x"] + 1, box["y"] + box["height"] // 2)) < 80
    assert im.getpixel((box["x"] + box["width"] // 2, box["y"] + box["height"] // 2)) > 200


def test_break_before_starts_a_new_sheet() -> None:
    spec = _spec()
    spec["contests"].append(
        {
            "id": "clerk",
            "name": "Clerk",
            "break_before": True,
            "options": [
                {"id": "c1", "name": "Yes", "sequence": ["🔑", "🎯"]},
                {"id": "c2", "name": "No", "sequence": ["🔑", "🚗"]},
            ],
        }
    )
    book, errors = layout_ballot(spec)
    assert errors == []
    assert book["page_count"] == 2
    p1 = {r["contest_id"] for r in book["faces"][0]["selection_regions"]}
    p2 = {r["contest_id"] for r in book["faces"][1]["selection_regions"]}
    assert p1 == {"mayor"}
    assert p2 == {"clerk"}


def test_keep_together_will_not_split_leftover_space() -> None:
    pairs = list(permutations(SLOPPY_EXAMPLE_ALLOW_LIST, 2))
    mayor_opts = []
    for i in range(18):
        mayor_opts.append(
            {
                "id": f"m{i}",
                "name": f"Cand {i}",
                "sequence": list(pairs[i]),
            }
        )
    contests = [
        {"id": "mayor", "name": "Mayor", "options": mayor_opts},
        {
            "id": "clerk",
            "name": "Clerk",
            "keep_together": True,
            "options": [
                {"id": "c1", "name": "Yes", "sequence": list(pairs[18])},
                {"id": "c2", "name": "No", "sequence": list(pairs[19])},
            ],
        },
    ]
    book, errors = layout_ballot(_spec(contests=contests, party_glyph={}))
    assert errors == []
    assert book["page_count"] == 1
    clerk = [
        r
        for r in book["faces"][0]["selection_regions"]
        if r["contest_id"] == "clerk"
    ]
    assert clerk
    assert all(r["x"] > WIDTH // 2 for r in clerk)
    mayor = [
        r
        for r in book["faces"][0]["selection_regions"]
        if r["contest_id"] == "mayor"
    ]
    assert all(r["x"] == col_x(0) + BOX_INSET for r in mayor)


def test_column_break_starts_a_new_column() -> None:
    spec = _spec()
    spec["contests"].append(
        {
            "id": "clerk",
            "name": "Clerk",
            "column_break": True,
            "options": [
                {"id": "c1", "name": "Yes", "sequence": ["🔑", "🎯"]},
                {"id": "c2", "name": "No", "sequence": ["🔑", "🚗"]},
            ],
        }
    )
    book, errors = layout_ballot(spec)
    assert errors == []
    assert book["page_count"] == 1
    face = book["faces"][0]
    mayor = [r for r in face["selection_regions"] if r["contest_id"] == "mayor"]
    clerk = [r for r in face["selection_regions"] if r["contest_id"] == "clerk"]
    assert mayor and clerk
    assert all(r["x"] == col_x(0) + BOX_INSET for r in mayor)
    assert all(r["x"] == col_x(1) + BOX_INSET for r in clerk)


def test_column_break_does_not_start_a_sheet_when_already_right() -> None:
    pairs = list(permutations(SLOPPY_EXAMPLE_ALLOW_LIST, 2))
    fat = [
        {
            "id": f"m{i}",
            "name": f"Cand {i}",
            "sequence": list(pairs[i]),
        }
        for i in range(18)
    ]
    contests = [
        {"id": "mayor", "name": "Mayor", "options": fat},
        {
            "id": "sheriff",
            "name": "Sheriff",
            "options": [
                {"id": "s1", "name": "Yes", "sequence": list(pairs[18])},
                {"id": "s2", "name": "No", "sequence": list(pairs[19])},
            ],
        },
        {
            "id": "clerk",
            "name": "Clerk",
            "column_break": True,
            "options": [
                {"id": "c1", "name": "Yes", "sequence": list(pairs[20])},
                {"id": "c2", "name": "No", "sequence": list(pairs[21])},
            ],
        },
    ]
    book, errors = layout_ballot(_spec(contests=contests, party_glyph={}))
    assert errors == []
    assert book["page_count"] == 1
    face = book["faces"][0]
    sheriff = [r for r in face["selection_regions"] if r["contest_id"] == "sheriff"]
    clerk = [r for r in face["selection_regions"] if r["contest_id"] == "clerk"]
    assert sheriff and clerk
    assert all(r["x"] == col_x(1) + BOX_INSET for r in sheriff)
    assert all(r["x"] == col_x(1) + BOX_INSET for r in clerk)


def test_keep_together_after_both_columns_starts_a_sheet() -> None:
    pairs = list(permutations(SLOPPY_EXAMPLE_ALLOW_LIST, 2))

    def fat(cid: str, start: int) -> dict:
        return {
            "id": cid,
            "name": cid,
            "options": [
                {
                    "id": f"{cid}{i}",
                    "name": f"Cand {cid} {i}",
                    "sequence": list(pairs[start + i]),
                }
                for i in range(18)
            ],
        }

    contests = [
        fat("left", 0),
        fat("right", 18),
        {
            "id": "clerk",
            "name": "Clerk",
            "keep_together": True,
            "options": [
                {"id": "c1", "name": "Yes", "sequence": list(pairs[36])},
                {"id": "c2", "name": "No", "sequence": list(pairs[37])},
            ],
        },
    ]
    book, errors = layout_ballot(_spec(contests=contests, party_glyph={}))
    assert errors == []
    assert book["page_count"] == 2
    p2 = {r["contest_id"] for r in book["faces"][1]["selection_regions"]}
    assert p2 == {"clerk"}
    p1 = {r["contest_id"] for r in book["faces"][0]["selection_regions"]}
    assert p1 == {"left", "right"}


def test_contest_box_and_header_block() -> None:
    spec = _spec()
    spec["contests"].append(
        {
            "id": "parks",
            "name": "Measure A",
            "options": [
                {"id": "y", "name": "Yes", "sequence": ["🔑", "🎯"]},
                {"id": "n", "name": "No", "sequence": ["🔑", "🚗"]},
            ],
        }
    )
    book, errors = layout_ballot(spec)
    assert errors == []
    face = book["faces"][0]
    boxes = face.get("contest_boxes") or []
    assert len(boxes) == 2
    png = paint_png(face)
    im = Image.open(BytesIO(png))
    assert im.size == (WIDTH, HEIGHT)
    box = boxes[0]
    hx = box["x"] + box["width"] // 2
    fill_px = im.getpixel((box["x"] + 8, box["y"] + 8))
    assert 180 < fill_px < 245
    title = next(lab for lab in face["labels"] if lab["kind"] == "contest")
    assert im.getpixel((title["x"] + 6, title["y"] + 10)) < 80
    interior_y = box["y"] + box["header_h"] + max(8, HEADER_GAP // 2)
    assert im.getpixel((hx, interior_y)) > 200
    edge = im.getpixel((box["x"] + 1, box["y"] + box["header_h"] + 12))
    assert edge < 80
    solo, solo_err = layout_ballot(_spec())
    assert solo_err == []
    assert len(solo["faces"][0].get("contest_boxes") or []) == 1


def test_header_wraps_at_min_font_with_type_roles() -> None:
    long_name = (
        "Measure 20-386: Prohibit new short-term rentals, "
        "change regulation of existing short-term rentals"
    )
    spec = _spec()
    spec["contests"][0]["name"] = long_name
    book, errors = layout_ballot(spec)
    assert errors == []
    face = book["faces"][0]
    contest_lines = [lab["text"] for lab in face["labels"] if lab["kind"] == "contest"]
    assert len(contest_lines) >= 2
    assert CONTEST_FONT_PX >= MIN_FONT_PX
    max_w = COL_W - 2 * BOX_INSET
    bold = _font_bold(CONTEST_FONT_PX)
    for line in contest_lines:
        box = bold.getbbox(line)
        assert int(box[2] - box[0]) <= max_w
    vote = next(lab for lab in face["labels"] if lab["kind"] == "vote_for")
    assert vote["text"] == "Vote for 1"
    last_title = [lab for lab in face["labels"] if lab["kind"] == "contest"][-1]
    assert vote["y"] >= last_title["y"] + CONTEST_LINE_H + VOTE_FOR_GAP - 1
    header_h = face["contest_boxes"][0]["header_h"]
    mayor_h = layout_ballot(_spec())[0]["faces"][0]["contest_boxes"][0]["header_h"]
    assert header_h > mayor_h
    png = paint_png(face)
    im = Image.open(BytesIO(png))
    lab = next(lab for lab in face["labels"] if lab["kind"] == "contest")
    assert im.getpixel((lab["x"] + 8, lab["y"] + 10)) < 80


def test_type_hierarchy_and_party_labels() -> None:
    assert TITLE_FONT_PX > GROUP_FONT_PX > CONTEST_FONT_PX
    assert CONTEST_FONT_PX == BODY_FONT_PX
    assert BODY_FONT_PX > VOTE_FOR_FONT_PX >= MIN_FONT_PX
    assert VOTE_FOR_FONT_PX == PARTY_FONT_PX
    spec = _spec()
    spec["contests"][0]["group"] = "Federal offices"
    spec["contests"][0]["options"][0]["party"] = "Republican"
    spec["contests"][0]["options"][1]["party"] = "Democrat, Working Families"
    book, errors = layout_ballot(spec)
    assert errors == []
    face = book["faces"][0]
    groups = [lab["text"] for lab in face["labels"] if lab["kind"] == "group"]
    assert groups == ["Federal offices"]
    parties = {
        lab["option_id"]: lab["text"]
        for lab in face["labels"]
        if lab["kind"] == "party"
    }
    assert parties["dan"] == "Republican"
    assert parties["ada"] == "Democrat, Working Families"
    name = next(
        lab
        for lab in face["labels"]
        if lab["kind"] == "option" and lab.get("option_id") == "dan"
    )
    party = next(
        lab
        for lab in face["labels"]
        if lab["kind"] == "party" and lab.get("option_id") == "dan"
    )
    assert party["x"] == name["x"]
    assert party["y"] == name["y"] + PARTY_LINE_H
    vote = next(lab for lab in face["labels"] if lab["kind"] == "vote_for")
    title = next(lab for lab in face["labels"] if lab["kind"] == "contest")
    assert vote["y"] >= title["y"] + CONTEST_LINE_H + VOTE_FOR_GAP - 1


def test_group_header_and_divider() -> None:
    spec = _spec()
    spec["contests"][0]["group"] = "City offices"
    spec["contests"][0]["divider_after"] = True
    spec["contests"].append(
        {
            "id": "parks",
            "name": "Measure A",
            "group": "Measures",
            "options": [
                {"id": "y", "name": "Yes", "sequence": ["🔑", "🎯"]},
                {"id": "n", "name": "No", "sequence": ["🔑", "🚗"]},
            ],
        }
    )
    book, errors = layout_ballot(spec)
    assert errors == []
    face = book["faces"][0]
    groups = [lab["text"] for lab in face["labels"] if lab["kind"] == "group"]
    assert groups == ["City offices", "Measures"]
    assert len(face.get("contest_boxes") or []) == 2
    png = paint_png(face)
    im = Image.open(BytesIO(png))
    box = face["contest_boxes"][0]
    assert 180 < im.getpixel((box["x"] + 8, box["y"] + 8)) < 245
    group = next(lab for lab in face["labels"] if lab["kind"] == "group")
    crop = im.crop(
        (group["x"], group["y"], group["x"] + 80, group["y"] + 40)
    )
    assert min(crop.getextrema()) < 80


def _in_rects(x: int, y: int, rects: list[tuple[int, int, int, int]]) -> bool:
    return any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in rects)


def test_style_page_cache_then_overlay_u() -> None:
    clear_style_page_cache()
    template, errors = layout_style(_spec())
    assert errors == []
    assert template["template"] is True
    assert template["faces"][0]["barcode"]["payload"] == "style-demo/p1"
    a = stamp_book(template, "U-AAA")
    b = stamp_book(template, "U-BBB")
    assert a["printed_code"] == "U-AAA"
    assert a["faces"][0]["barcode"]["payload"] == "U-AAA/p1"
    assert style_page_hash(a["faces"][0]) == style_page_hash(b["faces"][0])
    ima = Image.open(BytesIO(paint_png(a["faces"][0])))
    imb = Image.open(BytesIO(paint_png(b["faces"][0])))
    rects = overlay_rects(a["faces"][0])
    outside = 0
    inside = 0
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if ima.getpixel((x, y)) != imb.getpixel((x, y)):
                if _in_rects(x, y, rects):
                    inside += 1
                else:
                    outside += 1
    assert outside == 0
    assert inside > 0
    assert len(_STYLE_PAGE_CACHE) == 1


def test_u_note_sits_below_title() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    face = book["faces"][0]
    title = next(lab for lab in face["labels"] if lab["kind"] == "title")
    u_note = next(lab for lab in face["labels"] if lab["kind"] == "u_note")
    title_bottom = title["y"] + _font_bold(TITLE_FONT_PX).getbbox(title["text"])[3]
    assert u_note["y"] >= title_bottom + 4
    assert u_note["x"] == title["x"]


def test_identity_strip_is_style_ink_above_contests() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    face = book["faces"][0]
    kinds = {lab["kind"]: lab for lab in face["labels"]}
    assert kinds["title"]["text"] == "Official ballot"
    assert kinds["jurisdiction"]["text"] == "Sample County"
    assert "November 3, 2026" in kinds["election"]["text"]
    assert kinds["page"]["text"] == "p. 1 / 1"
    for kind in ("title", "jurisdiction", "election", "page", "u_note"):
        lab = kinds[kind]
        bottom = lab["y"] + _font_bold(TITLE_FONT_PX).getbbox("Ag")[3]
        assert lab["y"] >= MARGIN
        assert bottom <= CONTENT_TOP
    first_box = face["contest_boxes"][0]
    assert first_box["y"] >= CONTENT_TOP
    assert kinds["u_note"]["y"] < first_box["y"]
    style = cached_style_page(face)
    overlay = render_overlay_page(face)

    def ink(im: Image.Image, lab: dict, w: int, h: int) -> int:
        crop = im.crop((lab["x"], lab["y"], lab["x"] + w, lab["y"] + h))
        return min(crop.getextrema())

    assert ink(style, kinds["title"], 200, 40) < 80
    assert ink(overlay, kinds["title"], 200, 40) > 200
    assert ink(style, kinds["jurisdiction"], 160, 32) < 80
    assert ink(overlay, kinds["jurisdiction"], 160, 32) > 200
    assert ink(overlay, kinds["u_note"], 80, 24) < 80


def test_option_emoji_paint_as_glyphs_not_empty_boxes() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    face = book["faces"][0]
    lab = next(l for l in face["labels"] if l.get("option_id") == "dan")
    assert "🐴" in (lab.get("sequence") or "")
    im = Image.open(BytesIO(paint_png(face)))
    name_w = _font(36).getbbox(lab["text"] + "  ")[2]
    crop = im.crop(
        (lab["x"] + name_w, lab["y"], lab["x"] + name_w + 96, lab["y"] + 52)
    )
    ink = sum(1 for p in crop.getdata() if p < 200)
    # Arial tofu for two missing glyphs is ~160 dark pixels. Real glyphs are more.
    # Linux Noto Color Emoji (109px CBDT) is thinner than Apple Color Emoji.
    assert ink > 300


def test_registration_does_not_record_candidates(client: TestClient) -> None:
    r = cmd(
        client,
        "RegisterCandidate",
        "gov",
        {"name": "Dan Sullivan", "party_id": "a"},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "unknown_command"
