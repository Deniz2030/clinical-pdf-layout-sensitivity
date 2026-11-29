import sys, json, glob, os, re
import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__))
DOCS = _os.environ.get("LAYOUT_DOCS", "docs")   # folder that holds the report PDFs and their reference JSON files together
RES = _os.environ.get("LAYOUT_RES", "res")      # output folder
_os.makedirs(RES, exist_ok=True)
sys.path.insert(0, HERE); import scoring_layouts as E
D = sys.argv[1]
T = {}
for l in open(f"{D}/timings.jsonl"):
    x = json.loads(l); T[x["id"]] = x
def strip_md(md):
    out = []
    for ln in md.splitlines():
        s = ln.strip()
        if s.startswith("|") and set(s) <= set("|-: "): continue
        if s.startswith("<!--") or s.startswith("!["): continue
        out.append(ln.replace("|", " ").replace("**", "").replace("#", " ").replace("\\_", "_"))
    return "\n".join(out)
rows = []
for j in sorted(glob.glob(f"{DOCS}/*.json")):
    g = json.load(open(j, encoding="utf-8")); i = g["id"]
    if not os.path.exists(f"{D}/{i}.md"): continue
    txt = strip_md(open(f"{D}/{i}.md", encoding="utf-8").read())
    def hdr(h):
        """export_to_dataframe joins a merged title row and the column header as 'title.header'; undo that."""
        if not h: return []
        pre = os.path.commonprefix(h)
        if "." in pre and len(pre) > 6: pre = pre[:pre.rfind(".") + 1]; return [[x[len(pre):] for x in h]]
        return [h]
    tabs = [hdr(t["header"]) + t["rows"] for t in json.load(open(f"{D}/{i}_tables.json", encoding="utf-8"))]
    tr = [r for t in tabs for r in t]; xr = E.text_rows(txt)
    rows.append(dict(id=i, record=g["record"], layout=g["layout"], seconds=T[i].get("seconds"), n_tables=len(tabs), pictures=T[i].get("pictures"),
                     expected_tables=E.expected_tables(g), text=E.text_metrics(txt, g),
                     tab=dict(**E.readings(tr, g), **E.summary_cells(tr, g)), txt=dict(**E.readings(xr, g), **E.summary_cells(xr, g))))
json.dump(rows, open(_os.path.join(RES, "docling_engine_scores_" + os.path.basename(D) + ".json"), "w"))
L = [f"L{k}" for k in range(1, 10)]; test = [r for r in rows if r["record"] >= 3]
def line(name, f, fmt="{:6.1f}"):
    v = [[f(r) for r in test if r["layout"] == l] for l in L]; m = [sum(x) / len(x) for x in v]
    print(f"{name:28s}" + " ".join(fmt.format(x) for x in m) + "  " + fmt.format(sum(m) / len(m)))
print(len(rows), "docs; test", len(test)); print(" " * 28 + " ".join(f"{l:>6s}" for l in L) + "    mean")
line("values % (table function)", lambda r: r["tab"]["value_acc"] * 100)
line("values % (text lines)", lambda r: r["txt"]["value_acc"] * 100)
line("summary % (table function)", lambda r: r["tab"]["summary_acc"] * 100)
line("decimals ok /8 (tables)", lambda r: r["tab"]["decimals_ok"], "{:6.2f}")
line("text F1 %", lambda r: r["text"]["f1"] * 100)
line("text P %", lambda r: r["text"]["precision"] * 100)
line("text R %", lambda r: r["text"]["recall"] * 100)
line("fields /9", lambda r: r["text"]["fields"], "{:6.2f}")
line("tables found", lambda r: r["n_tables"], "{:6.1f}")
line("seconds", lambda r: r["seconds"], "{:6.1f}")
