"""List → standard-grid ballot faces at 300 dpi.

Registration does not own candidates. This function consumes an election
definition list (contests, options, party glyphs) and emits geometry plus PNGs.
Chromium is not in this path.

Pagination is the layout, not an overflow exception: pack as many races as
will fit on a letter sheet (paper is expensive), then continue. Fill the
left contest column, then the right, then the next face. A contest that
will not fit the remaining column starts the next column. A contest taller
than one content area continues in the next column. Clerk `column_break`
starts a column; `break_before` still starts a sheet.
"""

from __future__ import annotations

import hashlib
import json
import uuid as uuidlib
from copy import deepcopy
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST, sequence_errors
from primary_style import ballot_group
from PIL import Image, ImageChops, ImageDraw, ImageFont
import segno

# Style rasters (fiducials, contests, empty ovals) are independent of U.
# Print overlays the QR of U/p{page} and the U label. Cache is process-local.
_STYLE_PAGE_CACHE: dict[str, Image.Image] = {}

DPI = 300
LETTER_IN = (8.5, 11)
WIDTH = int(LETTER_IN[0] * DPI)
HEIGHT = int(LETTER_IN[1] * DPI)
MARGIN = int(0.5 * DPI)
FIDUCIAL = int(0.3 * DPI)
OVAL_W = int(0.28 * DPI)
OVAL_H = int(0.18 * DPI)
ROW_H = int(0.42 * DPI)
CONTEST_GAP = int(0.16 * DPI)
BARCODE_H = int(0.7 * DPI)
FORM_DM = int(0.45 * DPI)
FORM_GAP = int(0.08 * DPI)
HEADER_PAD_Y = int(0.03 * DPI)
CONTEST_LINE_H = int(0.14 * DPI)
VOTE_FOR_LINE_H = int(0.11 * DPI)
VOTE_FOR_GAP = int(0.08 * DPI)
PARTY_LINE_H = int(0.12 * DPI)
HEADER_H = HEADER_PAD_Y + CONTEST_LINE_H + HEADER_PAD_Y
GROUP_H = int(0.40 * DPI)
DIVIDER_H = int(0.1 * DPI)
BOX_INSET = int(0.06 * DPI)
BOX_PAD_Y = int(0.05 * DPI)
HEADER_GAP = int(0.08 * DPI)
BOX_STROKE = 3
HEADER_FILL = (214, 214, 214)
WRITE_LINE_H = int(0.22 * DPI)
CONTENT_TOP = MARGIN + BARCODE_H + int(0.2 * DPI)
CONTENT_BOTTOM = HEIGHT - MARGIN - BARCODE_H - int(0.2 * DPI)
USABLE = CONTENT_BOTTOM - CONTENT_TOP
COL_COUNT = 2
COL_GUTTER = int(0.16 * DPI)
RAIL_W = int(1.45 * DPI)
COL_W = (WIDTH - 2 * MARGIN - RAIL_W - COL_GUTTER * COL_COUNT) // COL_COUNT
VOTER_INSTRUCTIONS = (
    "Fill the oval next to your choice.",
    "Vote for no more than the number shown.",
    "Use a black or blue pen.",
    "To write in, fill the oval and print the name.",
    "If you make a mistake, ask for a replacement ballot.",
)
MIN_FONT_PX = 32
TITLE_FONT_PX = 48
GROUP_FONT_PX = 40
CONTEST_FONT_PX = 36
BODY_FONT_PX = 36
VOTE_FOR_FONT_PX = 32
PARTY_FONT_PX = 32
U_FONT_PX = 32
EMOJI_FONT_PX = 40
PARTY_ID_LABEL = {
    "d": "Democrat",
    "dem": "Democrat",
    "r": "Republican",
    "rep": "Republican",
    "g": "Pacific Green",
    "l": "Libertarian",
    "p": "Progressive",
    "i": "Independent",
    "wf": "Working Families",
}
U_NOTE_W = 900
U_NOTE_H = 40
MM_PX = DPI / 25.4


def mm_to_px(mm: float) -> int:
    """300 dpi millimetres, rounded to pixels. Overlay walk tests use this."""
    return int(round(mm * MM_PX))
_APPLE_EMOJI_STRIKES = (20, 32, 40, 48, 64, 96, 160)


def _font(size: int, *, bold: bool = False) -> ImageFont.ImageFont:
    px = max(int(size), MIN_FONT_PX)
    regular = (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
    heavy = (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    )
    for path in (heavy if bold else regular):
        if Path(path).is_file():
            return ImageFont.truetype(path, size=px)
    if bold:
        for path in regular:
            if Path(path).is_file():
                return ImageFont.truetype(path, size=px)
    return ImageFont.load_default()


def _font_bold(size: int) -> ImageFont.ImageFont:
    return _font(size, bold=True)


def _emoji_font(size: int) -> ImageFont.ImageFont | None:
    """Color-emoji face for official sequences. Arial has no glyphs — tofu boxes."""
    apple = min(_APPLE_EMOJI_STRIKES, key=lambda s: abs(s - size))
    for path, px in (
        ("/System/Library/Fonts/Apple Color Emoji.ttc", apple),
        ("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", size),
        # CBDT strike; Pillow rejects most other sizes.
        ("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109),
        ("/usr/share/fonts/truetype/noto/NotoEmoji-Regular.ttf", size),
    ):
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=px)
            except OSError:
                continue
    return None


def _wrap_line(text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    words = (text or "").split()
    if not words:
        return [""]
    lines: list[str] = []
    cur = words[0]
    for word in words[1:]:
        trial = f"{cur} {word}"
        box = font.getbbox(trial)
        if int(box[2] - box[0]) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def _text_width() -> int:
    return COL_W - 2 * BOX_INSET


def _contest_title_lines(name: str) -> list[str]:
    """Wrap at contest Bold. Do not shrink below MIN_FONT_PX."""
    return _wrap_line(name or "", _font_bold(CONTEST_FONT_PX), _text_width())


def _header_h(name: str) -> int:
    n = max(1, len(_contest_title_lines(name)))
    return (
        HEADER_PAD_Y
        + n * CONTEST_LINE_H
        + VOTE_FOR_GAP
        + VOTE_FOR_LINE_H
        + HEADER_PAD_Y
    )


def _party_label(opt: dict) -> str:
    if opt.get("write_in"):
        return ""
    raw = (opt.get("party") or "").strip()
    name = (opt.get("name") or "").strip().lower()
    if name in {"yes", "no", "write-in"}:
        return ""
    if raw and raw.lower() not in {"yes", "no"}:
        return raw
    pid = str(opt.get("party_id") or "").strip()
    if not pid or pid.startswith("np:") or pid.lower() in {"measure", "yes", "no"}:
        return ""
    return PARTY_ID_LABEL.get(pid.lower(), "")


def _contest_display_name(contest: dict, continued: bool) -> str:
    name = contest.get("name") or contest["id"]
    if continued:
        return f"{name} (cont.)"
    return name


def _text_bottom(font: ImageFont.ImageFont, text: str) -> int:
    box = font.getbbox(text or "Ag")
    return int(box[3])


def _data_matrix_image(payload: str, size: int) -> Image.Image:
    """ECC200 Data Matrix. Style ink; not the issued U QR."""
    from pystrich.datamatrix import DataMatrixEncoder

    enc = DataMatrixEncoder(payload)
    if hasattr(enc, "get_pilimage"):
        src = enc.get_pilimage(cellsize=8).convert("L")
    else:
        src = Image.open(BytesIO(enc.get_imagedata(cellsize=8))).convert("L")
    return src.resize((size, size), Image.Resampling.NEAREST)


def _form_code(style_id: str, page: int, page_count: int) -> dict:
    """Center-bottom precinct/page text plus Data Matrix of style_id/p{page}."""
    payload = f"{style_id}/p{page}"
    text = f"{style_id} · p. {page} / {page_count}"
    font = _font(U_FONT_PX)
    box = font.getbbox(text)
    tw = int(box[2] - box[0])
    th = _text_bottom(font, text)
    group_w = tw + FORM_GAP + FORM_DM
    x0 = (WIDTH - group_w) // 2
    dm_y = HEIGHT - MARGIN - FORM_DM
    return {
        "symbology": "data_matrix",
        "payload": payload,
        "text": text,
        "text_x": x0,
        "text_y": dm_y + max(0, (FORM_DM - th) // 2),
        "x": x0 + tw + FORM_GAP,
        "y": dm_y,
        "width": FORM_DM,
        "height": FORM_DM,
    }


def _fiducials() -> list[dict]:
    return [
        {
            "shape": "square",
            "corner": "ul",
            "x": MARGIN,
            "y": MARGIN,
            "width": FIDUCIAL,
            "height": FIDUCIAL,
        },
        {
            "shape": "circle",
            "corner": "lr",
            "x": WIDTH - MARGIN - FIDUCIAL,
            "y": HEIGHT - MARGIN - FIDUCIAL,
            "width": FIDUCIAL,
            "height": FIDUCIAL,
        },
    ]


def _with_write_ins(contest: dict) -> dict:
    cc = dict(contest)
    grouped = ballot_group(cc)
    if grouped:
        cc["group"] = grouped
    opts = list(contest.get("options") or [])
    if contest.get("write_in") and not any(o.get("write_in") for o in opts):
        opts.append(
            {
                "id": f"{contest['id']}:write-in",
                "name": "Write-in",
                "write_in": True,
                "sequence": [],
            }
        )
    cc["options"] = opts
    return cc


def _option_h(opt: dict) -> int:
    h = ROW_H
    if _party_label(opt):
        h += PARTY_LINE_H
    if opt.get("write_in"):
        h += WRITE_LINE_H
    return h


def col_x(col: int) -> int:
    """Left edge of contest column 0 (left) or 1 (right). Rail sits to the left."""
    return MARGIN + RAIL_W + COL_GUTTER + int(col) * (COL_W + COL_GUTTER)


def _instruction_rail() -> dict:
    """ClearVote-style how-to column. Not a contest. Same on every face of a style."""
    return {
        "x": MARGIN,
        "y": CONTENT_TOP,
        "width": RAIL_W,
        "height": USABLE,
        "title": "Instructions to voters",
        "lines": list(VOTER_INSTRUCTIONS),
    }


def _needs_group_header(current: list[dict], contest: dict) -> bool:
    if not contest.get("group"):
        return False
    if not current:
        return True
    return current[-1]["contest"].get("group") != contest.get("group")


def _pack_pages(contests: list[dict]) -> list[list[dict]]:
    """Greedy pack: fill left column, then right, then the next sheet.

    Chunk: contest, options (maybe a slice), continued, group_header, column.
    break_before starts a sheet. column_break moves a race from the left
    column into the right; it is a no-op when packing is already in the
    right column (use break_before for a new sheet). keep_together
    (default) will not split a race across leftover column space;
    Voluntary Voting System Guidelines 2.0 7.3-B.
    """
    pages: list[list[dict]] = []
    current: list[dict] = []
    col = 0
    used = 0

    def flush_page() -> None:
        nonlocal current, col, used
        if current:
            pages.append(current)
        current = []
        col = 0
        used = 0

    def col_has_content() -> bool:
        return any(c.get("column", 0) == col for c in current)

    def flush_column() -> None:
        nonlocal col, used
        if col + 1 < COL_COUNT:
            col += 1
            used = 0
        else:
            flush_page()

    def space_left() -> int:
        gap = CONTEST_GAP if col_has_content() else 0
        return USABLE - used - gap

    def last_in_col() -> list[dict]:
        for chunk in reversed(current):
            if chunk.get("column", 0) == col:
                return [chunk]
        return []

    for contest in contests:
        remaining = list(contest.get("options") or [])
        continued = False
        if contest.get("break_before") and current:
            flush_page()
        if contest.get("column_break") and col == 0 and col_has_content():
            flush_column()
        keep = contest.get("keep_together", True)
        group_header = _needs_group_header(last_in_col(), contest)
        hh = _header_h(_contest_display_name(contest, False))
        full_rows_h = hh + HEADER_GAP + (GROUP_H if group_header else 0)
        full_rows_h += sum(_option_h(o) for o in remaining)
        full_rows_h += BOX_PAD_Y
        if keep and remaining and col_has_content() and full_rows_h > space_left():
            flush_column()
            continued = False
            group_header = _needs_group_header(last_in_col(), contest)
        while True:
            sl = space_left()
            extra = GROUP_H if (group_header and not continued) else 0
            hh = _header_h(_contest_display_name(contest, continued))
            if not remaining:
                need = hh + HEADER_GAP + extra + BOX_PAD_Y
                if sl >= need:
                    gap = CONTEST_GAP if col_has_content() else 0
                    current.append(
                        {
                            "contest": contest,
                            "options": [],
                            "continued": continued,
                            "group_header": group_header and not continued,
                            "column": col,
                        }
                    )
                    used += gap + need
                    break
                if col_has_content():
                    flush_column()
                    group_header = _needs_group_header(last_in_col(), contest)
                    continue
                break
            overhead = hh + extra
            room = sl - overhead - HEADER_GAP - BOX_PAD_Y
            take = 0
            acc = 0
            for opt in remaining:
                oh = _option_h(opt)
                if acc + oh > room and take:
                    break
                if acc + oh > room and not take:
                    if col_has_content():
                        break
                    take = 1
                    acc = oh
                    break
                take += 1
                acc += oh
            if take < 1:
                if col_has_content():
                    flush_column()
                    group_header = _needs_group_header(last_in_col(), contest)
                    continue
                take = 1
            chunk_opts = remaining[:take]
            remaining = remaining[take:]
            gap = CONTEST_GAP if col_has_content() else 0
            h = overhead + sum(_option_h(o) for o in chunk_opts) + HEADER_GAP + BOX_PAD_Y
            current.append(
                {
                    "contest": contest,
                    "options": chunk_opts,
                    "continued": continued,
                    "group_header": group_header and not continued,
                    "column": col,
                }
            )
            used += gap + h
            continued = True
            group_header = False
            if remaining:
                flush_column()
                continue
            break
    if current:
        pages.append(current)
    if not pages:
        pages.append([])
    return pages


def _qr_box(corner: str, payload: str) -> dict:
    """UR and LL sit on the anti-fiducial diagonal. Square is UL; circle is LR."""
    if corner == "ur":
        x, y = WIDTH - MARGIN - BARCODE_H, MARGIN
    elif corner == "ll":
        x, y = MARGIN, HEIGHT - MARGIN - BARCODE_H
    else:
        raise ValueError(f"qr corner {corner}")
    return {
        "symbology": "qr",
        "corner": corner,
        "payload": payload,
        "x": x,
        "y": y,
        "width": BARCODE_H,
        "height": BARCODE_H,
    }


def face_barcodes(face: dict) -> list[dict]:
    many = face.get("barcodes") or []
    if many:
        return list(many)
    one = face.get("barcode") or {}
    return [one] if one else []


def _paint_chunks(
    chunks: list[dict],
    style_id: str,
    printed: str,
    page: int,
    page_count: int,
    identity: dict,
) -> dict:
    payload = f"{printed}/p{page}"
    barcodes = [_qr_box("ur", payload), _qr_box("ll", payload)]
    barcode = barcodes[0]
    y = CONTENT_TOP
    prev_col = None
    regions = []
    write_in_boxes = []
    contest_boxes = []
    group_boxes = []
    rules = []
    header_x = MARGIN + FIDUCIAL + int(0.15 * DPI)
    instrument = (identity.get("instrument") or "Official ballot").strip()
    jurisdiction = (identity.get("jurisdiction") or "").strip()
    election = (
        identity.get("election") or identity.get("election_name") or ""
    ).strip()
    title_y = MARGIN + 10
    labels = [
        {
            "kind": "title",
            "text": instrument,
            "x": header_x,
            "y": title_y,
        }
    ]
    y_id = title_y + _text_bottom(_font_bold(TITLE_FONT_PX), instrument) + 10
    if jurisdiction:
        labels.append(
            {
                "kind": "jurisdiction",
                "text": jurisdiction,
                "x": header_x,
                "y": y_id,
            }
        )
        y_id += _text_bottom(_font_bold(CONTEST_FONT_PX), jurisdiction) + 8
    if election:
        labels.append(
            {
                "kind": "election",
                "text": election,
                "x": header_x,
                "y": y_id,
            }
        )
        y_id += _text_bottom(_font(BODY_FONT_PX), election) + 8
    labels.append(
        {
            "kind": "page",
            "text": f"p. {page} / {page_count}",
            "x": header_x,
            "y": y_id,
        }
    )
    u_y = y_id + _text_bottom(_font(U_FONT_PX), "p.") + 8
    labels.append(
        {
            "kind": "u_note",
            "text": f"U {printed}",
            "x": header_x,
            "y": u_y,
        }
    )
    for chunk in chunks:
        col = int(chunk.get("column") or 0)
        x0 = col_x(col)
        if prev_col != col:
            y = CONTENT_TOP
            prev_col = col
        else:
            y += CONTEST_GAP
        contest = chunk["contest"]
        if chunk.get("group_header") and contest.get("group"):
            group_boxes.append(
                {
                    "text": contest["group"],
                    "x": x0,
                    "y": y,
                    "width": COL_W,
                    "height": GROUP_H,
                }
            )
            labels.append(
                {
                    "kind": "group",
                    "text": contest["group"],
                    "x": x0 + BOX_INSET,
                    "y": y
                    + max(0, (GROUP_H - _text_bottom(_font_bold(GROUP_FONT_PX), "Ag")) // 2),
                }
            )
            y += GROUP_H
        name = _contest_display_name(contest, chunk["continued"])
        vote_for = int(contest.get("vote_for") or 1)
        box_top = y
        ox = x0 + BOX_INSET
        title_y = y + HEADER_PAD_Y
        for line in _contest_title_lines(name):
            labels.append(
                {
                    "kind": "contest",
                    "text": line,
                    "x": ox,
                    "y": title_y,
                }
            )
            title_y += CONTEST_LINE_H
        title_y += VOTE_FOR_GAP
        labels.append(
            {
                "kind": "vote_for",
                "text": f"Vote for {vote_for}",
                "x": ox,
                "y": title_y,
            }
        )
        hh = _header_h(name)
        y += hh + HEADER_GAP
        for opt in chunk["options"]:
            regions.append(
                {
                    "@type": "ZTE.SelectionRegion",
                    "ballot_style_id": style_id,
                    "contest_id": contest["id"],
                    "option_id": opt["id"],
                    "page": page,
                    "x": ox,
                    "y": y,
                    "width": OVAL_W,
                    "height": OVAL_H,
                    "unit": "px",
                }
            )
            name_x = ox + OVAL_W + 18
            if opt.get("write_in"):
                labels.append(
                    {
                        "kind": "option",
                        "option_id": opt["id"],
                        "text": "Write-in",
                        "x": name_x,
                        "y": y,
                    }
                )
                write_in_boxes.append(
                    {
                        "@type": "ZTE.WriteInBox",
                        "contest_id": contest["id"],
                        "option_id": opt["id"],
                        "page": page,
                        "x": ox + OVAL_W + 18,
                        "y": y + OVAL_H + 6,
                        "width": COL_W - 2 * BOX_INSET - OVAL_W - 18,
                        "height": WRITE_LINE_H - 8,
                        "unit": "px",
                    }
                )
                y += _option_h(opt)
            else:
                seq = "".join(opt.get("sequence") or [])
                name = opt.get("name") or opt["id"]
                labels.append(
                    {
                        "kind": "option",
                        "option_id": opt["id"],
                        "text": name,
                        "sequence": seq,
                        "x": name_x,
                        "y": y,
                    }
                )
                party = _party_label(opt)
                if party:
                    labels.append(
                        {
                            "kind": "party",
                            "option_id": opt["id"],
                            "text": party,
                            "x": name_x,
                            "y": y + PARTY_LINE_H,
                        }
                    )
                y += _option_h(opt)
        y += BOX_PAD_Y
        contest_boxes.append(
            {
                "contest_id": contest["id"],
                "x": x0,
                "y": box_top,
                "width": COL_W,
                "height": y - box_top,
                "header_h": hh,
                "VoteVariation": contest.get("VoteVariation") or "n-of-m",
            }
        )
    return {
        "@type": "ZTE.BallotFace",
        "ballot_style_id": style_id,
        "page": page,
        "page_count": page_count,
        "dpi": DPI,
        "width": WIDTH,
        "height": HEIGHT,
        "unit": "px",
        "printed_code": printed,
        "fiducials": _fiducials(),
        "barcode": barcode,
        "barcodes": barcodes,
        "form_code": _form_code(style_id, page, page_count),
        "selection_regions": regions,
        "write_in_boxes": write_in_boxes,
        "contest_boxes": contest_boxes,
        "group_boxes": group_boxes,
        "instruction_rail": _instruction_rail(),
        "rules": rules,
        "labels": labels,
    }


def layout_ballot(spec: dict) -> tuple[dict | None, list[dict]]:
    """Turn a contest list into a ZTE.BallotBook (one or more letter faces)."""
    allow = spec.get("allow_list") or SLOPPY_EXAMPLE_ALLOW_LIST
    party_glyph = spec.get("party_glyph") or {}
    contests = [_with_write_ins(c) for c in spec.get("contests") or []]
    rows = []
    for contest in contests:
        for opt in contest.get("options") or []:
            if opt.get("write_in"):
                continue
            rows.append(
                {
                    "candidate_id": opt["id"],
                    "party_id": opt.get("party_id"),
                    "sequence": opt.get("sequence") or [],
                    "contest_id": contest.get("id"),
                    "name": opt.get("name") or opt.get("label") or "",
                }
            )
    errors = sequence_errors(rows, allow, party_glyph=party_glyph)
    if errors:
        return None, errors

    style_id = spec.get("ballot_style_id") or "style-1"
    printed = spec.get("printed_code") or ""
    if not printed:
        return None, [{"code": "missing_u", "message": "printed_code (U) required"}]
    timed = printed_u_error(printed)
    if timed:
        return None, [timed]

    packed = _pack_pages(contests)
    page_count = len(packed)
    identity = {
        "instrument": spec.get("instrument") or "Official ballot",
        "jurisdiction": spec.get("jurisdiction") or "",
        "election": spec.get("election")
        or spec.get("election_name")
        or spec.get("title")
        or "",
    }
    faces = [
        _paint_chunks(chunks, style_id, printed, i + 1, page_count, identity)
        for i, chunks in enumerate(packed)
    ]
    book = {
        "@type": "ZTE.BallotBook",
        "ballot_style_id": style_id,
        "printed_code": printed,
        "page_count": page_count,
        "faces": faces,
    }
    return book, []


def layout_style(spec: dict) -> tuple[dict | None, list[dict]]:
    """Ballot Definition geometry: barcode is style_id/p{page}, not a souvenir U."""
    style_id = spec.get("ballot_style_id") or "style-1"
    book, errors = layout_ballot({**spec, "printed_code": style_id})
    if not book:
        return None, errors
    book["template"] = True
    for face in book["faces"]:
        face["template"] = True
    return book, []


def printed_u_error(printed: str) -> dict | None:
    """UUID-shaped U must be random (v4). Version 7 would timestamp the sheet."""
    try:
        parsed = uuidlib.UUID(printed)
    except ValueError:
        return None
    if parsed.version == 7:
        return {
            "code": "timestamped_u",
            "message": "ballot U must be random, not UUIDv7",
        }
    if parsed.version != 4:
        return {
            "code": "bad_u_version",
            "message": "UUID-shaped ballot U must be version 4",
        }
    return None


def stamp_book(
    book: dict,
    printed: str,
    *,
    issue_key=None,
    payloads: dict[int, str] | None = None,
) -> dict:
    """Layer a sheet U onto a style book. Geometry stays; QR and U label change.

    Issued sheets put a jurisdiction signature in the QR (U stays random v4).
    """
    if not printed:
        raise ValueError("printed_code (U) required to stamp a sheet")
    timed = printed_u_error(printed)
    if timed:
        raise ValueError(timed["message"])
    out = deepcopy(book)
    out["printed_code"] = printed
    out["template"] = False
    style_id = out.get("ballot_style_id") or "style-1"
    for face in out.get("faces") or []:
        face["printed_code"] = printed
        face["template"] = False
        page = int(face.get("page") or 1)
        if payloads and page in payloads:
            payload = payloads[page]
        elif issue_key is not None:
            from sheet_sign import sign_sheet_payload

            payload = sign_sheet_payload(
                issue_key,
                printed,
                page,
                style_id,
                style_page_hash(face),
            )
        else:
            payload = f"{printed}/p{page}"
        if face.get("barcode"):
            face["barcode"] = {**face["barcode"], "payload": payload}
        if face.get("barcodes"):
            face["barcodes"] = [{**b, "payload": payload} for b in face["barcodes"]]
            face["barcode"] = next(
                (b for b in face["barcodes"] if b.get("corner") == "ur"),
                face["barcodes"][0],
            )
        for lab in face.get("labels") or []:
            if lab.get("kind") == "u_note":
                lab["text"] = f"U {printed}"
    return out


def style_page_hash(face: dict) -> str:
    """SHA-256 of geometry that does not include a sheet U."""
    barcode = face.get("barcode") or {}
    payload = {
        "ballot_style_id": face.get("ballot_style_id"),
        "page": face.get("page"),
        "page_count": face.get("page_count"),
        "dpi": face.get("dpi"),
        "width": face.get("width"),
        "height": face.get("height"),
        "fiducials": face.get("fiducials"),
        "barcode_boxes": [
            {k: b.get(k) for k in ("corner", "x", "y", "width", "height", "symbology")}
            for b in face_barcodes(face)
        ],
        "barcode_box": {
            k: barcode.get(k) for k in ("x", "y", "width", "height", "symbology")
        },
        "form_code": {
            k: (face.get("form_code") or {}).get(k)
            for k in (
                "symbology",
                "payload",
                "text",
                "text_x",
                "text_y",
                "x",
                "y",
                "width",
                "height",
            )
        },
        "selection_regions": face.get("selection_regions"),
        "write_in_boxes": face.get("write_in_boxes") or [],
        "contest_boxes": face.get("contest_boxes") or [],
        "group_boxes": face.get("group_boxes") or [],
        "instruction_rail": {
            k: (face.get("instruction_rail") or {}).get(k)
            for k in ("x", "y", "width", "height", "title", "lines")
        },
        "rules": face.get("rules") or [],
        "labels": [
            lab for lab in (face.get("labels") or []) if lab.get("kind") != "u_note"
        ],
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def overlay_rects(face: dict) -> list[tuple[int, int, int, int]]:
    """Pixel boxes that differ once U is layered (QR + U note)."""
    rects: list[tuple[int, int, int, int]] = []
    for b in face_barcodes(face):
        rects.append(
            (b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"])
        )
    for lab in face.get("labels") or []:
        if lab.get("kind") == "u_note":
            rects.append(
                (lab["x"], lab["y"], lab["x"] + U_NOTE_W, lab["y"] + U_NOTE_H)
            )
    return rects


def clear_style_page_cache() -> None:
    _STYLE_PAGE_CACHE.clear()


def render_style_page(face: dict) -> Image.Image:
    """Fiducials, contests, empty ovals, form code. No issued QR, no U label."""
    # RGB so Apple Color Emoji SBIX can paint; convert to L for the cache.
    im = Image.new("RGB", (face["width"], face["height"]), (255, 255, 255))
    d = ImageDraw.Draw(im)
    title_font = _font_bold(TITLE_FONT_PX)
    body_font = _font(BODY_FONT_PX)
    emoji_font = _emoji_font(EMOJI_FONT_PX)
    ink = (0, 0, 0)

    for f in face["fiducials"]:
        box = [f["x"], f["y"], f["x"] + f["width"], f["y"] + f["height"]]
        if f["shape"] == "square":
            d.rectangle(box, fill=ink)
        else:
            d.ellipse(box, fill=ink)

    rail = face.get("instruction_rail") or {}
    if rail.get("width"):
        rx, ry = int(rail["x"]), int(rail["y"])
        rw, rh = int(rail["width"]), int(rail["height"])
        d.rectangle([rx, ry, rx + rw, ry + rh], outline=ink, width=BOX_STROKE)
        rail_title = rail.get("title") or "Instructions to voters"
        rail_font = _font_bold(MIN_FONT_PX)
        rail_lines = _wrap_line(rail_title, rail_font, rw - 2 * BOX_INSET)
        rail_hh = HEADER_PAD_Y + max(1, len(rail_lines)) * CONTEST_LINE_H + HEADER_PAD_Y
        d.rectangle([rx, ry, rx + rw, ry + rail_hh], fill=HEADER_FILL)
        rty = ry + HEADER_PAD_Y
        for line in rail_lines:
            d.text((rx + BOX_INSET, rty), line, fill=ink, font=rail_font)
            rty += CONTEST_LINE_H
        ty = ry + rail_hh + HEADER_GAP
        line_font = _font(U_FONT_PX)
        max_w = rw - 2 * BOX_INSET
        for line in rail.get("lines") or []:
            for wrapped in _wrap_line(line, line_font, max_w):
                d.text((rx + BOX_INSET, ty), wrapped, fill=ink, font=line_font)
                ty += int(0.26 * DPI)
            ty += int(0.08 * DPI)

    form = face.get("form_code") or {}
    if form.get("payload"):
        d.text(
            (form["text_x"], form["text_y"]),
            form["text"],
            fill=ink,
            font=_font(U_FONT_PX),
        )
        dm = _data_matrix_image(form["payload"], int(form["width"]))
        im.paste(dm, (int(form["x"]), int(form["y"])))

    for box in face.get("group_boxes") or []:
        x, y0 = int(box["x"]), int(box["y"])
        w, h = int(box["width"]), int(box["height"])
        d.rectangle([x, y0, x + w, y0 + h], fill=HEADER_FILL)

    for box in face.get("contest_boxes") or []:
        x, y0 = int(box["x"]), int(box["y"])
        w, h = int(box["width"]), int(box["height"])
        hh = int(box.get("header_h") or HEADER_H)
        d.rectangle([x, y0, x + w, y0 + hh], fill=HEADER_FILL)
        d.rectangle(
            [x, y0, x + w, y0 + h],
            outline=ink,
            width=BOX_STROKE,
        )

    for lab in face["labels"]:
        if lab["kind"] == "u_note":
            continue
        if lab["kind"] == "contest":
            font = _font_bold(CONTEST_FONT_PX)
        elif lab["kind"] == "group":
            font = _font_bold(GROUP_FONT_PX)
        elif lab["kind"] == "vote_for":
            font = _font(VOTE_FOR_FONT_PX)
        elif lab["kind"] == "party":
            font = _font(PARTY_FONT_PX)
        elif lab["kind"] == "title":
            font = title_font
        elif lab["kind"] == "jurisdiction":
            font = _font_bold(CONTEST_FONT_PX)
        elif lab["kind"] == "election":
            font = _font(BODY_FONT_PX)
        elif lab["kind"] == "page":
            font = _font(U_FONT_PX)
        else:
            font = body_font
        fill = ink
        d.text((lab["x"], lab["y"]), lab["text"], fill=fill, font=font)
        seq = lab.get("sequence") or ""
        if not seq:
            continue
        gap = d.textbbox((lab["x"], lab["y"]), lab["text"] + "  ", font=font)
        if emoji_font is not None:
            d.text((gap[2], lab["y"]), seq, font=emoji_font, embedded_color=True)
        else:
            d.text((gap[2], lab["y"]), seq, fill=ink, font=font)

    for rule in face.get("rules") or []:
        d.line(
            [(rule["x"], rule["y"]), (rule["x2"], rule["y"])],
            fill=ink,
            width=1,
        )

    for r in face["selection_regions"]:
        box = [r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]]
        d.ellipse(box, outline=ink, width=4)

    for box in face.get("write_in_boxes") or []:
        d.rectangle(
            [
                box["x"],
                box["y"],
                box["x"] + box["width"],
                box["y"] + box["height"],
            ],
            outline=ink,
            width=2,
        )
    return im.convert("L")


def cached_style_page(face: dict) -> Image.Image:
    key = style_page_hash(face)
    hit = _STYLE_PAGE_CACHE.get(key)
    if hit is None:
        hit = render_style_page(face)
        _STYLE_PAGE_CACHE[key] = hit
    return hit


def render_overlay_page(face: dict) -> Image.Image:
    """QR and U note only. White elsewhere. Second print pass / overlay PDF."""
    im = Image.new("L", (face["width"], face["height"]), 255)
    return overlay_sheet_ids(im, face)


def overlay_sheet_ids(im: Image.Image, face: dict) -> Image.Image:
    """QR of U/p{page} plus the U note on a copy of the cached style page."""
    out = im.copy()
    d = ImageDraw.Draw(out)
    boxes = face_barcodes(face)
    payload = (boxes[0].get("payload") if boxes else None) or (
        (face.get("barcode") or {}).get("payload")
    )
    if payload:
        qr = segno.make(payload, error="m")
        qr_buf = BytesIO()
        qr.save(qr_buf, kind="png", scale=6, border=2)
        qr_buf.seek(0)
        qr_src = Image.open(qr_buf).convert("L")
        for barcode in boxes:
            qr_im = qr_src.resize(
                (barcode["width"], barcode["height"]),
                Image.Resampling.NEAREST,
            )
            out.paste(qr_im, (barcode["x"], barcode["y"]))
    small_font = _font(U_FONT_PX)
    for lab in face.get("labels") or []:
        if lab.get("kind") == "u_note":
            d.text((lab["x"], lab["y"]), lab["text"], fill=0, font=small_font)
    return out


def _apply_marks(
    im: Image.Image, face: dict, marked_option_ids: set[str] | None
) -> Image.Image:
    marked = marked_option_ids or set()
    if not marked:
        return im
    d = ImageDraw.Draw(im)
    for r in face["selection_regions"]:
        if r.get("option_id") in marked:
            box = [r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]]
            d.ellipse(box, fill=0)
    return im


def _render_face(face: dict, marked_option_ids: set[str] | None = None) -> Image.Image:
    base = cached_style_page(face)
    sheet = overlay_sheet_ids(base, face)
    return _apply_marks(sheet, face, marked_option_ids)


def style_page_png(face: dict) -> bytes:
    buf = BytesIO()
    cached_style_page(face).save(buf, format="PNG", dpi=(DPI, DPI))
    return buf.getvalue()


def overlay_page_png(face: dict) -> bytes:
    buf = BytesIO()
    render_overlay_page(face).save(buf, format="PNG", dpi=(DPI, DPI))
    return buf.getvalue()


def compose_print_layers(
    style: Image.Image,
    overlay: Image.Image,
    *,
    dx: int = 0,
    dy: int = 0,
    rotation_deg: float = 0.0,
    scale: float = 1.0,
) -> Image.Image:
    """Darker of style and a walked overlay. Lab two-pass misalignment."""
    base = style.convert("L")
    ov = overlay.convert("L")
    if abs(scale - 1.0) > 1e-9:
        nw = max(1, int(round(ov.width * scale)))
        nh = max(1, int(round(ov.height * scale)))
        ov = ov.resize((nw, nh), Image.Resampling.NEAREST)
    if rotation_deg:
        ov = ov.rotate(
            rotation_deg,
            resample=Image.Resampling.BICUBIC,
            fillcolor=255,
            expand=False,
        )
    layer = Image.new("L", base.size, 255)
    layer.paste(ov, (dx, dy))
    return ImageChops.darker(base, layer)


def _png_bytes(im: Image.Image) -> bytes:
    buf = BytesIO()
    im.convert("L").save(buf, format="PNG", dpi=(DPI, DPI))
    return buf.getvalue()


def compose_print_layers_png(
    style: Image.Image,
    overlay: Image.Image,
    **walk,
) -> bytes:
    return _png_bytes(compose_print_layers(style, overlay, **walk))


def _pdf_from_rasters(rasters: list[Image.Image]) -> bytes:
    rgb = [im.convert("RGB") for im in rasters]
    if not rgb:
        rgb = [Image.new("RGB", (WIDTH, HEIGHT), (255, 255, 255))]
    buf = BytesIO()
    rgb[0].save(
        buf,
        format="PDF",
        resolution=float(DPI),
        save_all=True,
        append_images=rgb[1:],
    )
    return buf.getvalue()


def paint_png(face: dict, marked_option_ids: set[str] | None = None) -> bytes:
    """Rasterize one BallotFace. Geometry comes from layout_ballot, not CSS."""
    buf = BytesIO()
    _render_face(face, marked_option_ids).save(buf, format="PNG", dpi=(DPI, DPI))
    return buf.getvalue()


def paint_book_pdf(
    book: dict, marked_option_ids: set[str] | None = None
) -> bytes:
    """Kitchen composite: style + overlay + marks. One PDF page per face."""
    faces = book.get("faces") or []
    return _pdf_from_rasters(
        [_render_face(f, marked_option_ids) for f in faces]
    )


def paint_style_pdf(book: dict) -> bytes:
    """Shell PDF: fiducials, names, empty ovals, form code. No issued QR."""
    faces = book.get("faces") or []
    return _pdf_from_rasters([cached_style_page(f) for f in faces])


def paint_overlay_pdf(book: dict) -> bytes:
    """Variable-data PDF: QR and U note only. White means no second-pass ink."""
    faces = book.get("faces") or []
    return _pdf_from_rasters([render_overlay_page(f) for f in faces])


def _stack_face_pngs(rasters: list[Image.Image]) -> bytes:
    out = Image.new("L", (WIDTH, HEIGHT * len(rasters)), 255)
    y = 0
    for im in rasters:
        out.paste(im, (0, y))
        y += HEIGHT
    buf = BytesIO()
    out.save(buf, format="PNG", dpi=(DPI, DPI))
    return buf.getvalue()


def paint_book_png(
    book: dict, marked_option_ids: set[str] | None = None
) -> bytes:
    """Stack every face in reading order for the clerk preview."""
    faces = book.get("faces") or []
    if not faces:
        return paint_png(
            {
                "@type": "ZTE.BallotFace",
                "width": WIDTH,
                "height": HEIGHT,
                "fiducials": _fiducials(),
                "barcode": _qr_box("ur", "empty"),
                "barcodes": [_qr_box("ur", "empty"), _qr_box("ll", "empty")],
                "labels": [],
                "selection_regions": [],
            }
        )
    return _stack_face_pngs(
        [_render_face(f, marked_option_ids) for f in faces]
    )


def occupancy_book_png(
    book: dict, marked_option_ids: set[str] | None = None
) -> bytes:
    """Style page plus filled ovals. No QR, no U note. Public ordinary raster."""
    faces = book.get("faces") or []
    if not faces:
        return paint_png(
            {
                "@type": "ZTE.BallotFace",
                "width": WIDTH,
                "height": HEIGHT,
                "fiducials": _fiducials(),
                "barcode": _qr_box("ur", "empty"),
                "barcodes": [_qr_box("ur", "empty"), _qr_box("ll", "empty")],
                "labels": [],
                "selection_regions": [],
            }
        )
    rasters = []
    for face in faces:
        im = cached_style_page(face).copy()
        rasters.append(_apply_marks(im, face, marked_option_ids))
    return _stack_face_pngs(rasters)


def marked_option_ids(wire: dict) -> set[str]:
    return {
        m["option_id"]
        for m in (wire.get("marks") or [])
        if m.get("state") == "mark" and m.get("option_id")
    }


def scrub_from_wire(
    style_book: dict,
    wire: dict,
    *,
    original_png_sha256: str,
    substituted_at: str | None = None,
    actor_key_id: str | None = None,
) -> tuple[bytes, dict]:
    """Paint a known WireBallot onto the cached style page.

    Qualification fixtures: counters prove they read boxes. Live public
    rasters are canonicalize_then_strip of a camera PNG, not this paint.
    """
    printed = wire.get("ballot_id") or ""
    png = occupancy_book_png(style_book, marked_option_ids(wire))
    cleaned = hashlib.sha256(png).hexdigest()
    faces = style_book.get("faces") or []
    rec: dict = {
        "@type": "ZTE.ImageSubstitution",
        "original_png_sha256": original_png_sha256,
        "cleaned_png_sha256": cleaned,
        "substituted_at": substituted_at
        or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ballot_id": printed,
        "wire_id": wire.get("id"),
        "ballot_style_id": style_book.get("ballot_style_id"),
        "style_page_sha256": [
            hashlib.sha256(style_page_png(f)).hexdigest() for f in faces
        ],
        "note": "Original is never deleted; public occupancy has no QR",
    }
    if actor_key_id:
        rec["actor_key_id"] = actor_key_id
    return png, rec
