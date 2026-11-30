import pymupdf
import re, sys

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


def fixch(c, font):
    if font.startswith("F") and not font.startswith("DejaVu"):
        return FIX.get(ord(c), c)
    return c


def span_ok(font):
    return font != "F54" and not font.startswith("DejaVu")


def extract_lines(doc, pno):
    """Return list of dicts: baseline_y, x0, x1, size, fonts, text."""
    d = doc[pno].get_text("rawdict")
    lines = []
    for block in d["blocks"]:
        if block["type"] != 0:
            continue
        for line in block["lines"]:
            chars = []
            fonts = set()
            size = 12.0
            for span in line["spans"]:
                if not span_ok(span["font"]):
                    continue
                fonts.add(span["font"])
                size = max(size, span["size"]) if chars else span["size"]
                for ch in span["chars"]:
                    chars.append(
                        (
                            ch["bbox"],
                            fixch(ch["c"], span["font"]),
                            span["size"],
                            span["font"],
                        )
                    )
            if not chars:
                continue
            chars.sort(key=lambda t: t[0][0])
            out = ""
            prev_x1 = None
            prev_size = size
            for bbox, c, csize, cfont in chars:
                if prev_x1 is not None:
                    gap = bbox[0] - prev_x1
                    if gap > 0.22 * prev_size and not out.endswith(" "):
                        out += " "
                out += c
                prev_x1 = bbox[2]
                prev_size = csize
            x0 = min(c[0][0] for c in chars)
            x1 = max(c[0][2] for c in chars)
            y0 = min(c[0][1] for c in chars)
            lines.append(
                {
                    "y": y0,
                    "x0": x0,
                    "x1": x1,
                    "size": size,
                    "fonts": fonts,
                    "text": out.strip(),
                    "page": pno + 1,
                }
            )
    lines.sort(key=lambda l: (l["y"], l["x0"]))
    return lines


if __name__ == "__main__":
    doc = pymupdf.open("D-Kuras/Manuscript.pdf")
    pno = int(sys.argv[1]) - 1
    for l in extract_lines(doc, pno):
        fs = ",".join(sorted(l["fonts"]))
        print(
            f"p{l['page']} y={l['y']:6.1f} x0={l['x0']:6.1f} x1={l['x1']:6.1f} sz={l['size']:.0f} [{fs}] {l['text'][:95]}"
        )
