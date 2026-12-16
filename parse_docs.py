"""Split data/raw/labour_law.pdf into one record per article and write data/articles.json.

The PDF is the MOHRE consolidated edition: Federal Decree-Law No. 33 of 2021 (with amendments)
followed by its Executive Regulations (Cabinet Resolution No. 1 of 2022). Each PDF page is a
two-page spread, so text is read column by column, top to bottom, using text positions.
Bold lines are headings: "Article (N)" starts an article; a line starting with the arrow is its title.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

from pypdf import PdfReader, mult

ROOT = Path(__file__).resolve().parent
PDF = ROOT / "data" / "raw" / "labour_law.pdf"
OUT = ROOT / "data" / "articles.json"

# 0-based PDF page ranges (inclusive). Pages 0-2 are covers and contents of the Law,
# 23-24 the cover and contents of the Regulations.
SOURCES = [
    ("Law", "Labour Law", 3, 22),
    ("Reg", "Executive Regulations", 25, 37),
]

ARTICLE_RE = re.compile(r"^Article\s*\((\d+)\)\s*\*?$")
PAGE_NO_RE = re.compile(r"^\d{1,3}(\s+\d{1,3})?$")
LIST_RE = re.compile(r"^(\d{1,2}\.|[a-z]\.|\([a-z0-9]{1,3}\)|•|-)\s")
END_RE = re.compile(r"\s*(His Highness Sheikh|Khalifa bin Zayed Al Nahyan|Issued by us at the Presidential Palace"
                    r"|Mohammed bin Rashid Al Maktoum|The Prime Minister).*$", re.S)


def clean(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).replace("/T_h", "Th").replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip()


def page_lines(page):
    """Visual lines of one spread: list of (bold, text, x) in reading order."""
    width, height = float(page.mediabox.width), float(page.mediabox.height)
    runs = []

    def visit(text, cm, tm, font, size):
        t = clean(text)
        if not t:
            return
        m = mult(tm, cm)
        x, y = m[4], m[5]
        if not (0 <= x <= width and 0 <= y <= height):
            return  # off-page leftovers (old text parked outside the visible area)
        bold = "Bold" in str((font or {}).get("/BaseFont", ""))
        runs.append((x, y, bold, t))

    page.extract_text(visitor_text=visit)
    lines = []
    for col in (0, 1):
        seen, cr = set(), []
        for r in runs:
            if (r[0] >= width / 2) != bool(col):
                continue
            key = (round(r[1]), r[3])
            if key in seen:
                continue  # duplicated overlay text drawn twice
            seen.add(key)
            cr.append(r)
        cr.sort(key=lambda r: (-r[1], r[0]))
        rows = []  # group runs into rows by y
        for r in cr:
            if rows and abs(rows[-1][0][1] - r[1]) < 2.5:
                rows[-1].append(r)
            else:
                rows.append([r])
        footnote = False
        entry = None  # open row of a two-column definitions table: [term parts, definition parts]
        term_x = def_x = None

        def flush():
            nonlocal entry
            if entry:
                term = clean(" ".join(entry[0])).lstrip("•").strip().rstrip(":").strip()
                lines.append((False, f"• {term}: {join_lines(entry[1])}", 0))
            entry = None

        for row in rows:
            row.sort(key=lambda r: r[0])
            # Definitions tables: a short term on the left and its definition 50+ points to the right.
            split = next((i for i in range(1, len(row)) if row[i][0] - row[0][0] > 50
                          and len(" ".join(r[3] for r in row[:i])) <= 30), None)
            if split is not None:
                left, right = row[:split], row[split:]
                if entry and clean(" ".join(entry[0])).endswith(":"):
                    flush()
                if entry is None:
                    entry = [[], []]
                term_x, def_x = left[0][0], right[0][0]
                entry[0] += [r[3] for r in left]
                entry[1].append(clean(" ".join(r[3] for r in right)))
                continue
            if entry is not None and len(row) == 1 and abs(row[0][0] - def_x) < 3:
                entry[1].append(row[0][3])
                continue
            if entry is not None and len(row) == 1 and abs(row[0][0] - term_x) < 3 and len(row[0][3]) <= 30:
                if clean(" ".join(entry[0])).endswith(":"):
                    flush()
                    entry = [[], []]
                entry[0].append(row[0][3])
                continue
            flush()
            term_x = def_x = None
            text = clean(" ".join(r[3] for r in row if r[3] != "►"))
            arrow = any(r[3] == "►" or r[3].startswith("►") for r in row)
            text = text.lstrip("►").strip()
            if not text:
                continue
            if row[0][1] < 35 and PAGE_NO_RE.match(text):
                continue  # page numbers
            if text[:1] in "*•" and re.search(r"amended in accordance|^. In accordance with Federal Decree-Law", text):
                footnote = True  # amendment footnote: drop it and the rest of the column
            if footnote:
                continue
            bold = all(r[2] for r in row)
            lines.append((bold, ("►" if arrow else "") + text, row[0][0]))
        flush()
    return lines


def join_lines(lines: list[str]) -> str:
    out = ""
    for ln in lines:
        if not out:
            out = ln
        elif LIST_RE.match(ln):
            out += "\n" + ln
        elif out.endswith("-") and not out.endswith(" -"):
            out = out[:-1] + ln if ln[:1].islower() else out + ln
        else:
            out += " " + ln
    return out.strip()


def parse_source(reader, code, name, first, last, problems):
    articles, cur, section = [], None, ""
    for pi in range(first, last + 1):
        for bold, text, _x in page_lines(reader.pages[pi]):
            m = ARTICLE_RE.match(text) if bold else None
            if m:
                if cur is not None and cur.get("_unnumbered") and not cur["lines"]:
                    articles.pop()  # the heading belonged to this article: it was printed above it
                cur = {"number": int(m.group(1)), "title": "", "lines": [], "section": section}
                articles.append(cur)
                continue
            if bold and text.startswith("►"):
                title = text[1:].strip()
                if cur is not None and not cur["lines"] and not cur["title"]:
                    cur["title"] = title
                    cur["_title_open"], cur["_title_x"] = True, _x
                elif cur is not None:
                    # A heading after an article's body: either a section heading printed above the next
                    # "Article (N)", or an article whose "Article (N)" line is missing from the PDF.
                    section = title
                    cur = {"number": cur["number"] + 1, "title": title, "lines": [], "section": title,
                           "_title_open": True, "_title_x": _x, "_unnumbered": True}
                    articles.append(cur)
                continue
            if (bold and cur is not None and cur.get("_title_open") and not cur["lines"]
                    and abs(_x - cur["_title_x"]) < 3):
                cur["title"] += " " + text  # title wrapped onto a second line
                continue
            if cur is None:
                continue  # preamble before Article (1)
            cur["_title_open"] = False
            cur["lines"].append(text)

    records = {}
    for a in articles:
        if a.get("_unnumbered"):
            problems.append(f"{code} Art. {a['number']} ('{a['title']}') has no 'Article (N)' heading in the PDF; "
                            f"numbered from its position")
        text = END_RE.sub("", join_lines(a["lines"])).strip()
        text = re.sub(r"\s+\*(?=\s|$)", "", text)  # amendment markers; the footnotes themselves are dropped
        title = clean(a["title"] or a["section"]) or f"Article {a['number']}"
        rec = {"source": code, "source_name": name, "number": a["number"], "title": title, "text": text}
        old = records.get(a["number"])
        if old is not None:
            keep = rec if len(text) > len(old["text"]) else old
            problems.append(f"{code} Art. {a['number']} appears twice (lengths {len(old['text'])} and "
                            f"{len(text)}); kept the longer one")
            records[a["number"]] = keep
        else:
            records[a["number"]] = rec
    nums = sorted(records)
    missing = [n for n in range(1, nums[-1] + 1) if n not in records] if nums else []
    if missing:
        problems.append(f"{code}: missing article numbers {missing}")
    return [records[n] for n in nums]


def main():
    if not PDF.exists():
        sys.exit(f"Missing {PDF}")
    reader = PdfReader(str(PDF))
    problems, allarts = [], []
    for code, name, first, last in SOURCES:
        arts = parse_source(reader, code, name, first, last, problems)
        print(f"{name}: {len(arts)} articles")
        allarts += arts
    for a in allarts:
        if len(a["text"]) < 80:
            print(f"SHORT {a['source']} Art. {a['number']} ({len(a['text'])} chars): {a['title']} | {a['text']}")
    for p in problems:
        print("NOTE", p)
    OUT.write_text(json.dumps(allarts, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK wrote {len(allarts)} articles -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
