"""Compare your re-run results with the published ones, number by number.

    python compare_results_strict.py <your_results_folder> <authenticated_original_results_folder> [--tol 0.1]

Both folders must have the layout of results/ in this repository (layouts/..., icdar2013/...).
Strict mode: missing or extra aggregate keys, invalid numbers, and numeric mismatches cause nonzero exit. It does not prove per-document or fresh inference coverage. The Docling batch run is compared on L1-L7 only, because the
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



# Strict aggregate checks: never permit an empty comparison to pass.
import math, hashlib
from pathlib import Path
expected = json.loads((Path(__file__).resolve().parent / "HISTORICAL_AGGREGATE_BASELINE_SHA256.json").read_text())
for rel, digest in expected.items():
    src = Path(PUB) / rel
    if not src.is_file() or hashlib.sha256(src.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"FAIL: missing or unauthenticated original baseline file: {rel}")
A, B = flat(MY), flat(PUB)
if len(B) != 323:
    raise SystemExit(f"FAIL: historical baseline must contain all 323 aggregate keys; found {len(B)}")
missing = sorted(set(B) - set(A)); extra = sorted(set(A) - set(B)); differences = []; invalid = []
for k in sorted(set(A) & set(B)):
    a,b=A[k],B[k]; av=a if isinstance(a,tuple) else (a,); bv=b if isinstance(b,tuple) else (b,)
    if len(av)!=len(bv) or not all(isinstance(x,(float,int)) and math.isfinite(x) for x in av+bv): invalid.append(k);continue
    if max(abs(x-y) for x,y in zip(av,bv))>TOL: differences.append(k)
if not math.isfinite(TOL) or TOL<0: raise SystemExit('FAIL: invalid tolerance')
report=dict(expected=len(B),observed=len(A),matched=len(set(A)&set(B))-len(differences)-len(invalid),missing=missing,extra=extra,different=differences,invalid=invalid,tolerance=TOL,scope='aggregate only; fresh per-document coverage must be independently demonstrated')
print(json.dumps(report,indent=2));raise SystemExit(0 if B and not (missing or extra or differences or invalid) else 1)
