"""Rescore Docling OCR-engine outputs (layouts L2, L8, L9) after normalising time stamps.

OCR engines often read the colon of a time stamp "mm:ss" as a point ("00.03") or a zero as the letter O.
This script repairs only tokens that are time stamps by position (the row starting with "Time") so that
the reading values themselves are never changed, then scores with the same functions as score_docling_engines.py.

    python score_docling_timenorm.py <docling_output_folder> <docs_folder> <out.json>
"""
import sys, json, glob, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scoring_layouts as E

D, DOCS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
TOK = re.compile(r"^[0-9Oo]{2}[.:,;][0-9Oo]{2}$")


def fix_tok(t):
    s = t.strip()
    if TOK.match(s): return s[:2].replace("O", "0").replace("o", "0") + ":" + s[3:].replace("O", "0").replace("o", "0")
    return t


def fix_row(cells):
    """Only rows whose first non-empty cell is 'Time' are touched."""
    first = next((c.strip() for c in cells if str(c).strip()), "")
    return [fix_tok(str(c)) for c in cells] if first.lower() == "time" else cells


def strip_md(md):
    out = []
    for ln in md.splitlines():
        s = ln.strip()
        if s.startswith("|") and set(s) <= set("|-: "): continue
        if s.startswith("<!--") or s.startswith("!["): continue
        if s.startswith("|"): ln = "|".join(fix_row(ln.split("|")[1:-1]))
        else:
            w = ln.split()
            if w and w[0].lower() == "time": ln = " ".join(fix_tok(x) for x in w)
        out.append(ln.replace("|", " ").replace("**", "").replace("#", " ").replace("\\_", "_"))
    return "\n".join(out)


def hdr(h):
    if not h: return []
    pre = os.path.commonprefix(h)
    if "." in pre and len(pre) > 6: pre = pre[:pre.rfind(".") + 1]; return [[x[len(pre):] for x in h]]
    return [h]


rows = []
for j in sorted(glob.glob(f"{DOCS}/*.json")):
    g = json.load(open(j, encoding="utf-8")); i = g.get("id")
    if not i or not os.path.exists(f"{D}/{i}.md"): continue
    txt = strip_md(open(f"{D}/{i}.md", encoding="utf-8").read())
    tabs = [hdr(t["header"]) + t["rows"] for t in json.load(open(f"{D}/{i}_tables.json", encoding="utf-8"))]
    tr = [fix_row(list(map(str, r))) for t in tabs for r in t]; xr = E.text_rows(txt)
    rows.append(dict(id=i, record=g["record"], layout=g["layout"],
                     tab=dict(**E.readings(tr, g), **E.summary_cells(tr, g)), txt=dict(**E.readings(xr, g), **E.summary_cells(xr, g))))
json.dump(rows, open(OUT, "w"), indent=1)
for L in sorted({r["layout"] for r in rows}):
    t = [r for r in rows if r["layout"] == L and r["record"] >= 3]
    if t: print(os.path.basename(D.rstrip("/")), L, "values % table", round(100 * sum(r["tab"]["value_acc"] for r in t) / len(t), 1),
                "text", round(100 * sum(r["txt"]["value_acc"] for r in t) / len(t), 1), "times", round(sum(r["tab"]["times_found"] for r in t) / len(t), 1))
