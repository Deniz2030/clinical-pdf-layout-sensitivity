"""Scoring for the BIDMC benchmark documents. All methods are scored with the same functions."""
import re, unicodedata
from collections import Counter
TIME = re.compile(r"^\d{2}:\d{2}$")
def norm(s): return unicodedata.normalize("NFKC", "" if s is None else str(s))
def toks(s): return norm(s).split()
def cell(s): return " ".join(toks(s))

def expected_tokens(g):
    t = toks(g["title"])
    for k, v in g["fields"]: t += toks(f"{k}: {v}")
    for x in g["extra_text"]:
        if not (g["layout"] == "L6" and x == g["extra_text"][1]): t += toks(x)
    for r in g["summary"]:
        for c in r: t += toks(c)
    for i, tb in enumerate(g["tables"]):
        for j, r in enumerate(tb):
            rep = 1 + (g.get("header_repeats", 0) if (g["layout"] == "L4" and j == 0) else 0)
            for c in r: t += toks(c) * rep
    for m in g.get("merged", []):
        for c in m: t += toks(c)
    for c in g.get("captions", []): t += toks(c)
    return t

def text_metrics(text, g):
    out, ref = toks(text), expected_tokens(g)
    co, cr = Counter(out), Counter(ref); hit = sum((co & cr).values())
    P = hit / len(out) if out else 0.0; R = hit / len(ref); F = 2 * P * R / (P + R) if P + R else 0.0
    flat = "".join(out)                                  # spacing inside a field is not scored
    fields = sum(1 for k, v in g["fields"] if "".join(toks(f"{k}: {v}")) in flat)
    title = "".join(toks(g["title"])) in flat
    return dict(precision=P, recall=R, f1=F, n_out=len(out), n_ref=len(ref), fields=fields, title=bool(title))

def text_rows(text):
    """Rows of cells from plain text: one row per line, cells split at white space ('|' from OCR ruling lines removed)."""
    return [ln.replace("|", " ").split() for ln in norm(text).splitlines() if ln.strip()]

def _key(s): return "".join(s.split()).lower()
def _label(row, labels, exact=None):
    """Index after the row label if the row starts with one (label may span two cells, may follow group cells).
    Labels are compared without spaces and case, so that 'Spo2' or 'Kalphızı' still identify their row;
    exact label matches are counted separately in `exact`."""
    c = [cell(x) for x in row]; keys = [_key(l) for l in labels]
    for start in range(0, min(3, len(c))):
        for k in (1, 2):
            cand = " ".join(c[start:start + k]).strip()
            if cand and _key(cand) in keys:
                i = keys.index(_key(cand))
                if exact is not None and cand == labels[i]: exact[0] += 1
                return i, start + k
    return None, None

def readings(rows, g):
    """Rebuild {time: [hr, pulse, resp, spo2]} from rows of cells (from a table function or from text lines)."""
    labels = g["row_labels"]; got = {}; block = None; ex = [0]; nlab = 0
    for row in rows:
        c = [cell(x) for x in row]
        ntime = sum(1 for x in c if TIME.match(x))
        li, pos = _label(row, labels, ex)
        nlab += li is not None
        if ntime >= 2 and li == 0:                      # horizontal block: Time row
            block = c[pos:]; continue
        if ntime == 1:                                   # vertical layout: one reading per row
            i = next(k for k, x in enumerate(c) if TIME.match(x)); vals = c[i + 1:i + 5]
            got.setdefault(c[i], vals + [None] * (4 - len(vals))); block = None; continue
        if block is not None and li is not None and li >= 1:
            vals = c[pos:]
            if len(vals) == len(block):                  # only aligned rows can be assigned to times
                for t, v in zip(block, vals):
                    if TIME.match(t): got.setdefault(t, [None] * 4)[li - 1] = v
    keys = ["HR", "PULSE", "RESP", "SpO2"]; ok = 0; times = 0; full = 0
    for r in g["readings"]:
        e = got.get(r["time"])
        if e is None: continue
        times += 1; k = sum(1 for j, key in enumerate(keys) if e[j] is not None and e[j] == r[key]); ok += k; full += (k == 4)
    n = len(g["readings"])
    return dict(value_acc=ok / (4 * n), values_ok=ok, times_found=times, readings_exact=full, n_readings=n,
                labels_seen=nlab, labels_exact=ex[0])

def summary_cells(rows, g):
    """Cells of the summary table (unit, min, max, mean, SD per parameter): 20 cells, 8 of them decimals."""
    want = {r[0]: r[1:] for r in g["summary"][1:]}; labels = list(want); ok = 0; dec = 0; seen = set()
    for row in rows:
        li, pos = _label(row, labels)
        if li is None or labels[li] in seen: continue
        c = [x for x in (cell(y) for y in row[pos:]) if x]; w = want[labels[li]]
        if not c or c[0] != w[0]: continue              # the summary row is the one that carries the unit
        seen.add(labels[li])
        for j, (a, b) in enumerate(zip(c, w)):
            if a == b: ok += 1; dec += (j >= 3)
    return dict(summary_acc=ok / 20, summary_ok=ok, decimals_ok=dec)

def expected_tables(g): return {"L4": 2, "L6": 7}.get(g["layout"], 11)
