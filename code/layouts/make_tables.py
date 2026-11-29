"""Rebuild the summary tables of the article from the per-document results.

    python make_tables.py <bidmc_results.json> <docling_bidmc_scored.json> <icdar_results.json> <docling_icdar_scored.json> <out.json>

values: value accuracy (%) of every configuration on layouts L1-L9, mean over test recordings 03-10 (Table 3, Figure 2).
icdar:  per method [P, R, F1] (%) over the 67 competition documents, the same for the EU and US parts, tables returned,
        and seconds per page (total time / total pages) (Table 5, Figure 3). F1 is computed per document, then averaged.
"""
import sys, json, statistics as st
BR, DB, IR, DI, OUT = sys.argv[1:6]
LAY = [f"L{k}" for k in range(1, 10)]
NAMES = {("text", "pypdf", "D"): "pypdf, text", ("text", "pdfminer.six", "D"): "pdfminer.six, text (default)",
         ("text", "pdfminer.six", "T"): "pdfminer.six, text (char_margin=30)", ("text", "pdfplumber", "D"): "pdfplumber, text",
         ("text", "PyMuPDF", "D"): "PyMuPDF, text (default)", ("text", "PyMuPDF", "T"): "PyMuPDF, text (sort=True)",
         ("tables", "pdfplumber", "D"): "pdfplumber, tables (lines)", ("tables", "pdfplumber", "X"): "pdfplumber, tables (text)",
         ("tables", "PyMuPDF", "D"): "PyMuPDF, find_tables", ("tables", "Camelot", "D"): "Camelot lattice (line_scale=15)",
         ("tables", "Camelot", "T"): "Camelot lattice (line_scale=40)", ("tables", "Camelot", "S"): "Camelot stream",
         ("text", "pytesseract", "D"): "OCR, 300 dpi, threshold, PSM 6", ("text", "pytesseract", "T"): "OCR, 300 dpi, greyscale, PSM 4",
         ("text", "pytesseract", "L"): "OCR with line removal, 200 dpi, PSM 4", ("routed", "Routed pipeline", "R"): "Routed pipeline"}

rows = json.load(open(BR)); values = {}
for key, name in NAMES.items():
    if name == "Routed pipeline": continue
    values[name] = [100 * st.mean(r["value_acc"] for r in rows if (r["task"], r["library"], r["cfg"]) == key and r["layout"] == L and r["record"] >= 3) for L in LAY]
dl = json.load(open(DB))
values["Docling (default)"] = [100 * st.mean(r["tab"]["value_acc"] for r in dl if r["layout"] == L and r["record"] >= 3) for L in LAY]
values["Routed pipeline"] = [100 * st.mean(r["value_acc"] for r in rows if r["task"] == "routed" and r["layout"] == L and r["record"] >= 3) for L in LAY]

f1 = lambda p, r: 0.0 if p + r == 0 else 2 * p * r / (p + r)
def prf(items):
    return [100 * st.mean(x["precision"] for x in items), 100 * st.mean(x["recall"] for x in items), 100 * st.mean(f1(x["precision"], x["recall"]) for x in items)]
docs = [x for x in json.load(open(IR)) if x["split"].startswith("competition")]
icdar = []
dd = json.load(open(DI))
icdar.append(["Docling (default)", prf(dd), prf([x for x in dd if x["split"].endswith("eu")]), prf([x for x in dd if x["split"].endswith("us")]),
              sum(x["n_tables"] for x in dd), sum(x["seconds"] for x in dd) / sum(x["pages"] for x in dd)])
for (lib, cfg), name in [(("Camelot", "S"), "Camelot stream"), (("pdfplumber", "D"), "pdfplumber, lines"), (("Camelot", "T"), "Camelot lattice (line_scale=40)"),
                         (("Camelot", "D"), "Camelot lattice (line_scale=15)"), (("PyMuPDF", "D"), "PyMuPDF, find_tables"), (("pdfplumber", "X"), "pdfplumber, text")]:
    it = [(x, next(r for r in x["rows"] if r["library"] == lib and r["cfg"] == cfg)) for x in docs]
    one = lambda sel: [dict(precision=r["precision"], recall=r["recall"]) for x, r in it if sel(x)]
    icdar.append([name, prf(one(lambda x: True)), prf(one(lambda x: x["split"].endswith("eu"))), prf(one(lambda x: x["split"].endswith("us"))),
                  sum(r["n_tables"] for _, r in it), sum(r["ms"] for _, r in it) / 1000 / sum(x["pages"] for x, _ in it)])
json.dump(dict(values=values, icdar=icdar), open(OUT, "w"), indent=1)
print(f"{'':40s}" + "".join(f"{L:>7s}" for L in LAY))
for k, v in values.items(): print(f"{k:40s}" + "".join(f"{x:7.1f}" for x in v))
print(); [print(f"{x[0]:34s} P {x[1][0]:5.1f}  R {x[1][1]:5.1f}  F1 {x[1][2]:5.1f}  tables {x[4]}") for x in icdar]
