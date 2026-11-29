"""Score Docling output on the ICDAR 2013 competition documents with the same adjacency relations as bench_icdar.py.

    python score_docling_icdar.py <dataset_root> <docling_out_eu> <docling_out_us> <out.json>

<dataset_root> is the corrected ICDAR 2013 set (folders competition-dataset-eu and competition-dataset-us with
<name>.pdf and <name>-str.xml); the Docling folders are written by run_docling_batch.py (<name>_tables.json, timings.jsonl).
Each Docling table is scored as its header row (as exported) followed by its body rows.
"""
import sys, os, json, glob
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT, DEU, DUS, OUT = sys.argv[1:5]
src = open(os.path.join(HERE, "bench_icdar.py"), encoding="utf-8").read().split("import pdfplumber")[0]
ns = {"__name__": "scorer"}; _argv = sys.argv; sys.argv = ["x", ROOT, os.path.dirname(os.path.abspath(OUT)), "0", "1"]
exec(src, ns); sys.argv = _argv
import pymupdf

rows = []
for split, D in (("competition-dataset-eu", DEU), ("competition-dataset-us", DUS)):
    T = {}
    if os.path.exists(os.path.join(D, "timings.jsonl")):
        for l in open(os.path.join(D, "timings.jsonl"), encoding="utf-8"): x = json.loads(l); T[x["id"]] = x
    for pdf in sorted(glob.glob(os.path.join(ROOT, split, "*.pdf"))):
        name = os.path.basename(pdf)[:-4]; tj = os.path.join(D, name + "_tables.json")
        if not os.path.exists(tj): print("missing Docling output:", name); continue
        gt, ntab, ncell = ns["gt_relations"](pdf[:-4] + "-str.xml")
        tabs = [([t["header"]] if t["header"] else []) + t["rows"] for t in json.load(open(tj, encoding="utf-8"))]
        o = ns["out_relations"](tabs); hit = sum((o & gt).values()); no = sum(o.values()); ng = sum(gt.values())
        rows.append(dict(id=name, split=split, gt_tables=ntab, n_tables=len(tabs), correct=hit, detected=no, gt_relations=ng,
                         precision=hit / no if no else 0.0, recall=hit / ng if ng else 0.0,
                         seconds=T.get(name, {}).get("seconds"), pages=len(pymupdf.open(pdf))))
json.dump(rows, open(OUT, "w"), indent=0)
f1 = lambda p, r: 0.0 if p + r == 0 else 2 * p * r / (p + r)
print(len(rows), "documents; mean F1", round(100 * sum(f1(r["precision"], r["recall"]) for r in rows) / max(len(rows), 1), 1))
