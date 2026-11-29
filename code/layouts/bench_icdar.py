"""Table extraction on the ICDAR 2013 Table Competition set (corrected annotations), scored with
adjacency relations between neighbouring non-blank cells (Gobel et al., 2013), per table region.
usage: python bench_icdar.py <dataset_root> <out_dir> <part> <nparts>"""
import sys, os, glob, json, time, unicodedata, warnings, logging, xml.etree.ElementTree as ET
from collections import Counter
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
ROOT, OUT, PART, NP = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
os.makedirs(OUT, exist_ok=True)

def norm(s): return "".join(unicodedata.normalize("NFKC", s or "").split())
def relations(grid):
    """grid[r][c] = (cell_id, text) or None. Returns Counter of (text_a, text_b, direction)."""
    rel = set(); R = len(grid); C = max((len(r) for r in grid), default=0)
    g = [[(row[c] if c < len(row) else None) for c in range(C)] for row in grid]
    for r in range(R):
        for c in range(C):
            a = g[r][c]
            if not a or not a[1]: continue
            for dr, dc, d in ((0, 1, "h"), (1, 0, "v")):
                rr, cc = r + dr, c + dc
                while rr < R and cc < C:
                    b = g[rr][cc]
                    if b and b[0] != a[0] and b[1]:
                        rel.add((a[0], b[0], d, a[1], b[1])); break
                    if b and b[0] != a[0] and not b[1]: pass
                    rr += dr; cc += dc
    return Counter((x[3], x[4], x[2]) for x in rel)
def gt_relations(xml):
    total = Counter(); ntab = 0; ncell = 0
    for ti, tb in enumerate(ET.parse(xml).getroot().findall("table")):
        ntab += 1
        for ri, reg in enumerate(tb.findall("region")):
            cells = reg.findall("cell"); ncell += len(cells)
            if not cells: continue
            def span(c):
                r0, c0 = int(c.get("start-row")), int(c.get("start-col"))
                return r0, c0, int(c.get("end-row", r0)), int(c.get("end-col", c0))
            R = max(span(c)[2] for c in cells) + 1; C = max(span(c)[3] for c in cells) + 1
            grid = [[None] * C for _ in range(R)]
            for k, c in enumerate(cells):
                r0, c0, r1, c1 = span(c); txt = norm(c.findtext("content"))
                for r in range(r0, r1 + 1):
                    for cc in range(c0, c1 + 1): grid[r][cc] = ((ti, ri, k), txt)
            total += relations(grid)
    return total, ntab, ncell
def out_relations(tables):
    total = Counter()
    for ti, tb in enumerate(tables):
        grid = [[((ti, r, c), norm("" if v is None else str(v))) for c, v in enumerate(row)] for r, row in enumerate(tb)]
        total += relations(grid)
    return total

import pdfplumber, pymupdf, camelot
def tb_plumber(p):
    with pdfplumber.open(p) as pdf: return [t for pg in pdf.pages for t in pg.extract_tables()]
def tb_plumber_text(p):
    ts = {"vertical_strategy": "text", "horizontal_strategy": "text"}
    with pdfplumber.open(p) as pdf: return [t for pg in pdf.pages for t in pg.extract_tables(table_settings=ts)]
def tb_mupdf(p): return [t.extract() for pg in pymupdf.open(p) for t in pg.find_tables().tables]
def _cam(p, **kw): return [t.df.values.tolist() for t in camelot.read_pdf(p, pages="all", **kw)]
METHODS = [("pdfplumber", "D", tb_plumber), ("pdfplumber", "X", tb_plumber_text), ("PyMuPDF", "D", tb_mupdf),
           ("Camelot", "D", lambda p: _cam(p, flavor="lattice")), ("Camelot", "T", lambda p: _cam(p, flavor="lattice", line_scale=40)),
           ("Camelot", "S", lambda p: _cam(p, flavor="stream"))]
if __name__ == "__main__":
    pdfs = sorted(glob.glob(f"{ROOT}/*/*.pdf"))
    for k, p in enumerate(pdfs):
        if k % NP != PART: continue
        name = os.path.basename(p)[:-4]; split = os.path.basename(os.path.dirname(p)); key = f"{split}__{name}"; outp = f"{OUT}/{key}.json"
        if os.path.exists(outp): continue
        gt, ntab, ncell = gt_relations(p[:-4] + "-str.xml")
        res = dict(id=name, split=split, gt_tables=ntab, gt_cells=ncell, gt_relations=sum(gt.values()), pages=len(pymupdf.open(p)), rows=[])
        for lib, cfg, fn in METHODS:
            t0 = time.perf_counter()
            try: tabs = fn(p); err = None
            except Exception as e: tabs = []; err = repr(e)[:200]
            ms = (time.perf_counter() - t0) * 1000
            o = out_relations(tabs); hit = sum((o & gt).values()); no = sum(o.values()); ng = sum(gt.values())
            res["rows"].append(dict(library=lib, cfg=cfg, ms=ms, error=err, n_tables=len(tabs), correct=hit, detected=no,
                                    precision=hit / no if no else 0.0, recall=hit / ng if ng else 0.0))
            json.dump([[["" if v is None else str(v) for v in r] for r in t] for t in tabs], open(f"{OUT}/{key}__{lib}_{cfg}.tables.json", "w"))
        json.dump(res, open(outp, "w")); print(name, "done", flush=True)
