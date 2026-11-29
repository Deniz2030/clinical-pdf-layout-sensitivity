"""Merge the per-document files written by bench_layouts.py or bench_icdar.py into one result file.

    python merge_results.py layouts <bench_layouts_out_dir> <bidmc_results.json>
    python merge_results.py icdar   <bench_icdar_out_dir>   <icdar_results.json>
"""
import sys, os, json, glob
kind, D, OUT = sys.argv[1:4]
if kind == "layouts":
    rows = []
    for f in sorted(glob.glob(os.path.join(D, "bidmc*.json"))):
        d = json.load(open(f))
        for r in d["rows"]: rows.append(dict(r, id=d["id"], record=d["record"], layout=d["layout"]))
    print(len(rows), "rows from", len(glob.glob(os.path.join(D, "bidmc*.json"))), "documents")
elif kind == "icdar":
    rows = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(D, "*.json"))) if not f.endswith(".tables.json")]
    print(len(rows), "documents")
else: sys.exit(__doc__)
json.dump(rows, open(OUT, "w"))
