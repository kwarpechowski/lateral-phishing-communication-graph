# -*- coding: utf-8 -*-
"""Convert Manuscript.pdf -> Manuscript.md (figures rendered to PNG, tables to MD)."""

import pymupdf
import re, os
from collections import Counter

SRC = "D-Kuras/Manuscript.pdf"
OUT = "D-Kuras/Manuscript.md"
FIGDIR = "D-Kuras/figures"

FIX = {
    0x10: "\u201c",
    0x11: "\u201d",
    0x15: "\u2013",
    0x16: "\u2014",
    0x1B: "ff",
    0x1C: "fi",
    0x1D: "fl",
    0x1E: "ffi",
    0x88: "\u2022",
    0xAA: "\u0142",
    0xAB: "\u0144",
    0xB1: "\u015b",
}
SUP = {
    "0": "\u2070",
    "1": "\u00b9",
    "2": "\u00b2",
    "3": "\u00b3",
    "4": "\u2074",
    "5": "\u2075",
    "6": "\u2076",
    "7": "\u2077",
    "8": "\u2078",
    "9": "\u2079",
    "\u2212": "\u207b",
    "-": "\u207b",
    "+": "\u207a",
    "=": "\u207c",
    "(": "\u207d",
    ")": "\u207e",
    "n": "\u207f",
    "i": "\u2071",
    "a": "\u1d43",
    "b": "\u1d47",
    "T": "\u1d40",
    "*": "*",
    "\u2217": "*",
}
SUB = {
    "0": "\u2080",
    "1": "\u2081",
    "2": "\u2082",
    "3": "\u2083",
    "4": "\u2084",
    "5": "\u2085",
    "6": "\u2086",
    "7": "\u2087",
    "8": "\u2088",
    "9": "\u2089",
    "+": "\u208a",
    "\u2212": "\u208b",
    "-": "\u208b",
    "=": "\u208c",
    "(": "\u208d",
    ")": "\u208e",
    "a": "\u2090",
    "e": "\u2091",
    "h": "\u2095",
    "i": "\u1d62",
    "j": "\u2c7c",
    "k": "\u2096",
    "l": "\u2097",
    "m": "\u2098",
    "n": "\u2099",
    "o": "\u2092",
    "p": "\u209a",
    "r": "\u1d63",
    "s": "\u209b",
    "t": "\u209c",
    "u": "\u1d64",
    "v": "\u1d65",
    "x": "\u2093",
}
KEEP_PREFIX = {
    "re",
    "pre",
    "co",
    "non",
    "multi",
    "cross",
    "fine",
    "well",
    "half",
    "post",
    "top",
    "bias",
    "self",
    "sub",
    "super",
    "high",
    "next",
    "bandit",
    "discovery",
    "seed",
    "two",
    "three",
    "best",
    "late",
    "over",
    "under",
    "hyper",
    "semi",
    "anti",
    "open",
    "deep",
}
BOLD_FONTS = {"F39", "F40"}

TABLE_HEADERS = {
    "Table 1": [
        "Strategy",
        "Digits",
        "Letter",
        "Fashion",
        "C-10",
        "C-100",
        "IN16",
        "Regret",
        "Overest.",
        "Deploy.",
    ],
    "Table 2": [
        "Strategy",
        "Runs to target (saving)",
        "Top-10 (300 r)",
        "Overstated (300 r)",
        "Deploy. (300 r)",
        "Top-10 (1,000 r)",
        "Overstated (1,000 r)",
        "Deploy. (1,000 r)",
    ],
    "Table A1": [
        "Landscape",
        "Configs",
        "Seeds",
        "U* (%)",
        "Mean U (%)",
        "s.d. top 5% (pp)",
        "Seed s.d. (pp)",
        "Lead (pp)",
        "\u03c1",
        "LO\u2081",
        "LO\u2082",
        "Spearman",
    ],
    "Table A2": [
        "Strategy",
        "Distinct",
        "Runs of shipped",
        "Selection",
        "Overest.",
        "Distinct",
        "Runs of shipped",
        "Selection",
        "Overest.",
    ],
    "Table A3": [
        "Noise multiplier",
        "Runs",
        "Random search",
        "REA",
        "REA + gate",
        "Iterate\u2013test loop",
    ],
    "Table A4": [
        "Runs",
        "Strategy",
        "Digits",
        "Letter",
        "Fashion",
        "C-10",
        "C-100",
        "IN16",
    ],
    "Table A5": [
        "Comparison",
        "Landscape",
        "Diff. (pp)",
        "P",
        "P (Holm, MLP)",
        "P (Holm, all)",
    ],
    "Table A6": [
        "Strategy",
        "Regret",
        "Overest.",
        "Rank",
        "Regret",
        "Overest.",
        "Rank",
        "Runs",
        "Re-used",
    ],
    "Table A7": [
        "Strategy",
        "Block 0",
        "Block 1",
        "Block 2",
        "Mean",
        "Overest.",
        "Re-used",
    ],
    "Table A8": [
        "Strategy",
        "Regret",
        "Overest.",
        "Deploy.",
        "Regret",
        "Overest.",
        "Deploy.",
    ],
}

# (page, caption y-range, data y-range)
TABLES = {
    "Table 1": (17, (130, 200), (240, 480)),
    "Table 2": (22, (130, 225), (260, 372)),
    "Table A1": (34, (430, 492), (518, 655)),
    "Table A2": (35, (155, 200), (243, 400)),
    "Table A3": (35, (463, 505), (526, 680)),
    "Table A4": (36, (130, 150), (172, 688)),
    "Table A5": (37, (140, 190), (216, 425)),
    "Table A6": (37, (425, 490), (520, 690)),
    "Table A7": (38, (165, 226), (242, 452)),
    "Table A8": (38, (450, 502), (534, 690)),
}

SKIP_RANGES = {
    6: [(195, 252), (445, 478)],
    10: [(350, 377)],
    11: [(120, 312)],
    17: [(140, 480)],
    22: [(140, 372)],
    34: [(443, 660)],
    35: [(165, 400), (474, 680)],
    36: [(140, 688)],
    37: [(150, 425), (440, 690)],
    38: [(177, 452), (463, 690)],
}

EQ_SPOTS = {
    6: [
        (
            189.6,
            "$$U^* - U(\\hat{p}_t) = \\underbrace{U^* - \\max_{p\\in T_t} U(p)}_{\\text{discovery loss}} + \\underbrace{\\max_{p\\in T_t} U(p) - U(\\hat{p}_t)}_{\\text{selection loss}} \\qquad (1)$$",
        ),
        (438.9, "$$\\rho = \\tilde{\\sigma}/s \\qquad (2)$$"),
    ],
    10: [
        (
            348.5,
            "$$\\bar{y}_a - \\bar{y}_b < z\\,\\hat{\\sigma}\\sqrt{1/n_a + 1/n_b} \\qquad (3)$$",
        )
    ],
}

doc = pymupdf.open(SRC)


def ok_span(font):
    return font != "F54" and not font.startswith("DejaVu")


def get_chars(page):
    d = page.get_text("rawdict")
    chars = []
    for block in d["blocks"]:
        if block["type"] != 0:
            continue
        for line in block["lines"]:
            for span in line["spans"]:
                if not ok_span(span["font"]):
                    continue
                f = span["font"]
                for ch in span["chars"]:
                    c = ch["c"]
                    if f.startswith("F") and not f.startswith("DejaVu"):
                        c = FIX.get(ord(c), c)
                    chars.append({"b": ch["bbox"], "c": c, "sz": span["size"], "f": f})
    return chars


def chars_to_text(chars, wrap_bold=False):
    if not chars:
        return ""
    szs = Counter(round(c["sz"], 1) for c in chars)
    dom = szs.most_common(1)[0][0]
    dom_chars = [c for c in chars if abs(c["sz"] - dom) < 0.6]
    baseline = max(c["b"][3] for c in dom_chars)
    pieces = []
    prev = None
    for c in sorted(chars, key=lambda c: c["b"][0]):
        if prev is not None:
            gap = c["b"][0] - prev["b"][2]
            if gap > 0.22 * prev["sz"]:
                last = pieces[-1] if pieces else ""
                lastch = last if isinstance(last, str) else last[0]
                if not lastch.endswith(" "):
                    pieces.append(" ")
        ch = c["c"]
        if c["sz"] < dom - 1.5:
            if c["b"][3] < baseline - dom * 0.22:
                ch = SUP.get(ch, ch)
            else:
                ch = SUB.get(ch, ch)
        pieces.append((ch, c["f"] in BOLD_FONTS))
        prev = c
    # merge into text, wrapping bold runs
    out = []
    i = 0
    while i < len(pieces):
        p = pieces[i]
        if isinstance(p, str):
            out.append(p)
            i += 1
            continue
        if p[1] and wrap_bold:
            j = i
            while j < len(pieces) and (isinstance(pieces[j], str) or pieces[j][1]):
                j += 1
            run = "".join(x if isinstance(x, str) else x[0] for x in pieces[i:j])
            lead = ""
            while run.startswith(" "):
                run = run[1:]
                lead += " "
            trail = ""
            while run.endswith(" "):
                run = run[:-1]
                trail += " "
            out.append(lead + "**" + run + "**" + trail)
            i = j
        else:
            out.append(p[0])
            i += 1
    return "".join(out).strip()


def visual_rows(chars, ytol=6.0):
    rows = []
    for c in sorted(chars, key=lambda c: c["b"][1]):
        placed = False
        for r in rows:
            cy = (c["b"][1] + c["b"][3]) / 2
            rs = [(x["b"][1] + x["b"][3]) / 2 for x in r]
            if abs(cy - sum(rs) / len(rs)) < ytol:
                r.append(c)
                placed = True
                break
        if not placed:
            rows.append([c])
    out = []
    for r in rows:
        y0 = min(x["b"][1] for x in r)
        out.append((y0, r))
    out.sort(key=lambda t: t[0])
    return out


def row_info(row, wrap_bold=False):
    return {
        "y": min(c["b"][1] for c in row),
        "x0": min(c["b"][0] for c in row),
        "x1": max(c["b"][2] for c in row),
        "size": Counter(round(c["sz"], 1) for c in row).most_common(1)[0][0],
        "fonts": set(c["f"] for c in row),
        "text": chars_to_text(row, wrap_bold=wrap_bold),
    }


# ---------- vocabulary ----------
all_rows = []
for pno in range(len(doc)):
    for y, r in visual_rows(get_chars(doc[pno])):
        info = row_info(r)
        info["page"] = pno + 1
        all_rows.append(info)
vocab = set()
for info in all_rows:
    for w in re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", info["text"]):
        vocab.add(w.lower())


def hyphen_join(prev_text, next_text):
    if not prev_text.endswith("-"):
        return prev_text + " " + next_text
    A = prev_text[:-1]
    m = re.search(r"([A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*)$", A)
    m2 = re.match(r"^([A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*)", next_text)
    if not m or not m2:
        return prev_text + next_text
    fragA, fragB = m.group(1), m2.group(1)
    joined = (fragA + fragB).lower()
    hyph = (fragA + "-" + fragB).lower()
    last_word = re.split(r"[-']", fragA)[-1].lower()
    if joined in vocab:
        return prev_text[:-1] + next_text
    if hyph in vocab:
        return prev_text + next_text
    if last_word in KEEP_PREFIX:
        return prev_text + next_text
    if next_text[:1].isupper() or next_text[:1].isdigit():
        return prev_text + next_text
    return prev_text[:-1] + next_text


def is_pagenum(info):
    return bool(re.fullmatch(r"\d{1,3}", info["text"] or "")) and info["y"] > 675


# ---------- figure rendering ----------
FIG_REGIONS = [
    ("figure-1", 13, (105, 118, 505, 240)),
    ("figure-2", 14, (105, 118, 505, 348)),
    ("figure-3", 15, (78, 40, 510, 252)),
    ("figure-4", 18, (105, 118, 505, 320)),
    ("figure-5", 20, (78, 36, 502, 296)),
    ("figure-6", 23, (105, 118, 505, 254)),
    ("figure-A1", 34, (110, 160, 500, 292)),
]
os.makedirs(FIGDIR, exist_ok=True)
for name, pno, clip in FIG_REGIONS:
    pix = doc[pno - 1].get_pixmap(
        matrix=pymupdf.Matrix(2.5, 2.5), clip=pymupdf.Rect(*clip)
    )
    pix.save(f"{FIGDIR}/{name}.png")
print("figures rendered")


# ---------- table extraction ----------
TABLE_CENTERS = {
    "Table 1": [
        148,
        216.4,
        248.45,
        284.2,
        316.75,
        345.45,
        374.2,
        406.25,
        443.35,
        483.2,
    ],
    "Table 2": [143, 223, 284.6, 336.4, 368.85, 405.4, 457, 489.7],
    "Table A1": [
        136,
        187.35,
        224,
        244.55,
        276.45,
        317.5,
        358.8,
        385.6,
        409.5,
        437.65,
        464.6,
        489.65,
    ],
    "Table A2": [140, 216.85, 253.2, 292.85, 332.35, 372.15, 410.55, 450.15, 489.75],
    "Table A3": [119.6, 201.65, 289.5, 333.4, 405.05, 491.85],
    "Table A4": [117.25, 175, 243.85, 291.35, 338.75, 386.15, 433.65, 481.05],
    "Table A5": [149, 244, 337, 389, 441, 491.5],
    "Table A6": [132, 210.05, 263.7, 301, 333.65, 387.3, 424.55, 453.6, 491.65],
    "Table A7": [138, 223.65, 277.55, 331.35, 377.7, 434.4, 491.55],
    "Table A8": [138, 213.95, 271.65, 326.05, 377.65, 435.25, 489.7],
}


def extract_table(name):
    pno, cap_range, data_range = TABLES[name]
    chars = get_chars(doc[pno - 1])
    sel = [c for c in chars if data_range[0] <= c["b"][1] <= data_range[1]]
    grids = []
    for y, r in visual_rows(sel, ytol=4.5):
        r = sorted(r, key=lambda c: c["b"][0])
        cells = [[r[0]]]
        for c in r[1:]:
            if c["b"][0] - max(x["b"][2] for x in cells[-1]) > 8:
                cells.append([c])
            else:
                cells[-1].append(c)
        rowcells = []
        for cell in cells:
            txt = chars_to_text(cell)
            if any(x["f"] == "F77" for x in cell) and txt:
                txt = f"**{txt}**"
            rowcells.append(
                ((min(x["b"][0] for x in cell) + max(x["b"][2] for x in cell)) / 2, txt)
            )
        grids.append(rowcells)
    if name in TABLE_CENTERS:
        centers = TABLE_CENTERS[name]
    else:
        # cluster columns by cell center
        xs = sorted(x0 for g in grids for x0, _ in g)
        clusters = []
        for x in xs:
            if clusters and x - sum(clusters[-1]) / len(clusters[-1]) <= 12:
                clusters[-1].append(x)
            else:
                clusters.append([x])
        centers = [sum(c) / len(c) for c in clusters]
    out = []
    for g in grids:
        row = [""] * len(centers)
        for x0, txt in g:
            idx = min(range(len(centers)), key=lambda i: abs(centers[i] - x0))
            row[idx] = (row[idx] + " " + txt).strip() if row[idx] else txt
        out.append(row)
    return out


def caption_text(name):
    pno, cap_range, _ = TABLES[name]
    rows = []
    chars = get_chars(doc[pno - 1])
    sel = [c for c in chars if cap_range[0] <= c["b"][1] <= cap_range[1]]
    for y, r in visual_rows(sel, ytol=5):
        rows.append(chars_to_text(r))
    txt = ""
    for r in rows:
        if not r:
            continue
        txt = hyphen_join(txt, r) if txt else r
    return re.sub(r"\s+", " ", txt)


# ---------- flow ----------
elements = []
open_para = []  # list of (text, y)
in_refs = False
last_row_y = 0


def flush_para():
    global open_para
    if open_para:
        text = open_para[0][0]
        for nxt in open_para[1:]:
            text = hyphen_join(text, nxt[0])
        text = re.sub(r"\s+", " ", text).strip()
        sz = open_para[0][2] if len(open_para[0]) > 2 else 12
        fonts = open_para[0][3] if len(open_para[0]) > 3 else set()
        x0 = open_para[0][4] if len(open_para[0]) > 4 else 0
        if text:
            elements.append(
                {"kind": "para", "text": text, "size": sz, "fonts": fonts, "x0": x0}
            )
        open_para = []


for pno in range(1, len(doc) + 1):
    chars = get_chars(doc[pno - 1])
    skip = SKIP_RANGES.get(pno, [])
    eqs = EQ_SPOTS.get(pno, [])
    rows = []
    for y, r in visual_rows(chars):
        info = row_info(r, wrap_bold=True)
        if is_pagenum(info):
            continue
        if any(lo <= info["y"] <= hi for lo, hi in skip):
            continue
        rows.append(info)
    for info in rows:
        t = info["text"]
        if not t:
            continue
        fonts = info["fonts"]
        only_bold = bool(fonts) and fonts.issubset(BOLD_FONTS)
        if "F52" in fonts and info["size"] > 15:
            flush_para()
            if elements and elements[-1]["kind"] == "title":
                elements[-1]["text"] += " " + t
            else:
                elements.append({"kind": "title", "text": t})
            continue
        if re.match(r"^Table [A-Z]?\d+:", t) and "F37" in fonts:
            flush_para()
            m = re.match(r"^(Table [A-Z]?\d+):", t)
            elements.append({"kind": "tablecap", "name": m.group(1)})
            continue
        if re.match(r"^Figure [A-Z]?\d+:", t) and "F37" in fonts:
            flush_para()
            elements.append({"kind": "figcap", "text": t})
            continue
        if only_bold and info["size"] >= 12:
            flush_para()
            if t.replace("*", "").strip() == "References":
                in_refs = True
            elements.append(
                {"kind": "heading", "text": t, "level": 1 if "F39" in fonts else 2}
            )
            continue
        if "F40" in fonts and re.match(r"^\*?\*?Keywords", t.replace("*", "")):
            flush_para()
        if pno == 1 and (fonts & {"F50", "F74", "F51"}) and info["size"] < 12:
            flush_para()
            elements.append({"kind": "affil", "text": t})
            continue
        if pno == 1 and info["y"] > 680:
            flush_para()
            elements.append({"kind": "footnote", "text": t})
            continue
        if t.startswith("\u2022"):
            flush_para()
            elements.append({"kind": "bullet", "text": t[1:].strip()})
            last_row_y = info["y"]
            continue
        # bullet continuation (deep indent right after a bullet)
        if (
            elements
            and elements[-1]["kind"] == "bullet"
            and info["x0"] > 135
            and info["y"] - last_row_y < 22
        ):
            elements[-1]["text"] = hyphen_join(elements[-1]["text"], t)
            last_row_y = info["y"]
            continue
        if in_refs and re.match(r"^\[\d+\]", t):
            flush_para()
            open_para.append((t, info["y"], info["size"], fonts, info["x0"]))
            last_row_y = info["y"]
            continue
        # paragraph logic
        newpara = False
        if not open_para:
            newpara = True
        elif in_refs:
            newpara = False  # continuation of a reference entry
        elif info["x0"] > 120.5:
            newpara = True
        elif info["y"] - open_para[-1][1] > 26:
            newpara = True
        if newpara:
            flush_para()
        open_para.append((t, info["y"], info["size"], fonts, info["x0"]))
        last_row_y = info["y"]
        # equations fire after the row that ends the lead-in sentence
        for after_y, eq in eqs:
            if abs(info["y"] - after_y) < 2.0:
                flush_para()
                elements.append({"kind": "eq", "text": eq})
    flush_para()

# merge wrapped headings
merged = []
for e in elements:
    do_merge = False
    if merged and e["kind"] == "heading" and merged[-1]["kind"] == "heading":
        a = e["text"].replace("*", "")[:1]
        b = merged[-1]["text"].replace("*", "")[:1]
        if a.islower() or (not a.isdigit() and not b.isdigit()):
            do_merge = True
    if do_merge:
        merged[-1]["text"] += " " + e["text"]
    else:
        merged.append(e)
elements = merged

# merge figure-caption continuation paras (caption-sized = size < 11)
merged = []
for e in elements:
    if (
        merged
        and merged[-1]["kind"] == "figcap"
        and e["kind"] == "para"
        and e.get("size", 12) < 11
    ):
        merged[-1]["text"] = hyphen_join(merged[-1]["text"], e["text"])
    elif merged and merged[-1]["kind"] == "figcap" and e["kind"] == "figcap":
        merged[-1]["text"] = hyphen_join(merged[-1]["text"], e["text"])
    else:
        merged.append(e)
elements = merged

# merge page-continuation paragraphs
final = []
for e in elements:
    if (
        final
        and e["kind"] == "para"
        and final[-1]["kind"] == "para"
        and final[-1].get("size", 12) >= 11
    ):
        prev = final[-1]["text"]
        if prev[-1:] not in ".!?:;" and e["text"][:1].islower():
            final[-1]["text"] = hyphen_join(prev, e["text"])
            continue
    final.append(e)
elements = final

# ---------- markdown ----------
lines = []
i = 0
while i < len(elements):
    e = elements[i]
    k = e["kind"]
    if k == "title":
        lines += ["# " + e["text"], ""]
    elif k == "affil":
        txt = re.sub(r"^([\u1d43\u1d47])(\S)", r"\1 \2", e["text"])
        lines.append(txt + "  ")
    elif k == "footnote":
        txt = e["text"]
        if txt.startswith("*"):
            txt = "\\" + txt
        lines += ["", "---", "", txt, ""]
    elif k == "heading":
        lvl = "##" if e["level"] == 1 else "###"
        txt = e["text"].replace("**", "")
        lines += ["", f"{lvl} {txt}", ""]
    elif k == "bullet":
        txt = e["text"]
        j = i + 1
        while (
            j < len(elements)
            and elements[j]["kind"] == "para"
            and elements[j].get("x0", 999) > 135
            and elements[j].get("size", 12) >= 11
        ):
            txt = hyphen_join(txt, elements[j]["text"])
            j += 1
        i = j - 1
        lines += [f"- {txt}", ""]
    elif k == "eq":
        lines += ["", e["text"], ""]
    elif k == "figcap":
        m = re.match(r"^(Figure [A-Z]?\d+):", e["text"])
        name = m.group(1)
        fn = name.lower().replace(" ", "-")
        lines += ["", f"![{name}](figures/{fn}.png)", "", f"*{e['text']}*", ""]
    elif k == "tablecap":
        name = e["name"]
        cap = caption_text(name)
        cap = re.sub(r"^Table [A-Z]?\d+:\s*", "", cap)
        grid = extract_table(name)
        hdr = TABLE_HEADERS[name]
        lines += ["", f"**{name}:** {cap}", ""]
        lines.append("| " + " | ".join(hdr) + " |")
        lines.append("|" + "|".join(["---"] * len(hdr)) + "|")
        for row in grid:
            row = list(row) + [""] * (len(hdr) - len(row))
            lines.append("| " + " | ".join(row[: len(hdr)]) + " |")
        lines.append("")
    elif k == "para":
        lines += [e["text"], ""]
    i += 1

md = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
with open(OUT, "w", encoding="utf-8") as f:
    f.write(md)
print("written", OUT, len(md), "chars")
