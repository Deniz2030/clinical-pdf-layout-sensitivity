"""Compare your re-run results with the published ones, number by number.

    python compare_results.py <your_results_folder> <published_results_folder> [--tol 0.1]

Both folders must have the layout of results/ in this repository (layouts/..., icdar2013/...).
Only files that exist in your folder are compared. The Docling batch run is compared on L1-L7 only, because the
article reports Docling on the scanned layouts L8 and L9 from the runs with explicitly selected OCR engines. Every number is a percentage; a difference larger than
--tol percentage points is listed. Run times are not compared (they depend on the computer).
"""
import sys, os, json, statistics as st
MY, PUB = sys.argv[1], sys.argv[2]
TOL = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 0.1
LAY = [f"L{k}" for k in range(1, 10)]


def load(base, rel):
    p = os.path.join(base, rel)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def flat(base):
    f = {}
    s = load(base, "layouts/summary_tables.json")
    if s:
        for m, v in s["values"].items():
            for L, x in zip(LAY, v):
                if m == "Docling (default)" and L in ("L8", "L9"): continue   # not reported: L8/L9 come from the engine runs (step 6)
                f[f"Table 3 | {m} | {L}"] = x
        for row in s["icdar"]:
            for part, i in (("all", 1), ("EU", 2), ("US", 3)):
                for k, j in (("P", 0), ("R", 1), ("F1", 2)): f[f"Table 5 | {row[0]} | {part} {k}"] = row[i][j]
            f[f"Table 5 | {row[0]} | tables returned"] = row[4]
    for name, rel in (("RapidOCR 3 on scans", "layouts/routed_rapidocr3.json"), ("RapidOCR 3 on deskewed scans", "layouts/routed_rapidocr3_deskew.json")):
        d = load(base, rel)
        if d: [f.__setitem__(f"Table 3 | Routed, {name} | {L}", 100 * v) for L, v in d["value_acc"].items()]
    d = load(base, "layouts/scan_tesseract_deskew.json")
    if d: [f.__setitem__(f"Table 3 | Routed, Tesseract on scans | {k}", v) for k, v in d["value_acc"].items()]
    for eng in ("rapidocr", "easyocr", "default"):
        d = load(base, f"layouts/docling_engines/scores_timenorm/{eng}.json")
        if d:
            for L in ("L2", "L8", "L9"):
                t = [r["tab"]["value_acc"] for r in d if r["layout"] == L and r["record"] >= 3]
                if t: f[f"Table 3 | Docling ({eng}), time stamps normalised | {L}"] = 100 * st.mean(t)
    d = load(base, "layouts/stats_clustered.json")
    if d:
        for m, v in d["ci"].items():
            for L, x in v.items(): f[f"Section 4.1-4.2 CI | {m} | {L}"] = (x["mean"], x["lo"], x["hi"])
    d = load(base, "layouts/stats_real_scans.json")
    if d:
        for k, x in d["ci"].items(): f[f"Table 4 | {k}"] = (x["mean"], x["lo"], x["hi"])
    d = load(base, "layouts/tune_ocr.json")
    if d: [f.__setitem__(f"OCR tuning | {k}", 100 * v["value_acc"]) for k, v in d.items()]
    return f


A, B = flat(MY), flat(PUB)
same = diff = 0; missing = []
for k, a in A.items():
    if k not in B: missing.append(k); continue
    b = B[k]; av = a if isinstance(a, tuple) else (a,); bv = b if isinstance(b, tuple) else (b,)
    d = max(abs(x - y) for x, y in zip(av, bv))
    if d <= TOL: same += 1
    else: diff += 1; print(f"DIFFERENT  {k}:  yours {a}  published {b}")
print(f"\n{same} numbers agree within {TOL} points, {diff} differ, {len(B) - len(A)} published numbers not (yet) re-run.")
if missing: print("not in the published results:", missing[:5])
