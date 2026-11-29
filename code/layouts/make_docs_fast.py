"""Generate the benchmark documents from BIDMC numerics records.
usage: python make_docs.py <bidmc_folder> <out_folder> [records...]
Per record: L1 ruled, L2 header as image, L3 borderless, L4 long table, L5 merged cells,
L6 two columns, L7 Turkish.  Writes .docx plus ground truth .json; PDF conversion is done separately."""
import sys, os, json, io
import numpy as np
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bidmc_read

SRC, OUT = sys.argv[1], sys.argv[2]
RECS = [int(a) for a in sys.argv[3:]] or list(range(1, 11))
STEP, NREAD, PER = 3, 150, 15
os.makedirs(OUT, exist_ok=True)

EN = dict(title="PATIENT MONITOR TREND REPORT", rec="Record ID", age="Age", years="years", sex="Sex",
          M="Male", F="Female", unit="Unit", unitv="MICU", length="Recording length", interval="Trend interval",
          nread="Readings", source="Source", sourcev="BIDMC PPG and Respiration Dataset v1.0.0 (PhysioNet)",
          lic="Licence", licv="ODC-By 1.0", summary="Summary of the recording", data="Trend data",
          rows=["Time", "HR", "Pulse", "Resp", "SpO2"], units=["bpm", "bpm", "/min", "%"],
          shead=["Parameter", "Unit", "Min", "Max", "Mean", "SD"], dec=".", block="Block", no="No",
          card="Cardiac", respg="Respiratory", readings="readings")
TR = dict(title="HASTA MONİTÖRÜ EĞİLİM RAPORU", rec="Kayıt No", age="Yaş", years="yıl", sex="Cinsiyet",
          M="Erkek", F="Kadın", unit="Birim", unitv="Dahiliye Yoğun Bakım", length="Kayıt süresi",
          interval="Eğilim aralığı", nread="Ölçüm sayısı", source="Kaynak",
          sourcev="BIDMC PPG and Respiration Dataset v1.0.0 (PhysioNet)", lic="Lisans", licv="ODC-By 1.0",
          summary="Kayıt özeti", data="Eğilim verisi", rows=["Zaman", "Kalp hızı", "Nabız", "Solunum", "SpO2"],
          units=["atım/dk", "atım/dk", "soluk/dk", "%"],
          shead=["Parametre", "Birim", "En düşük", "En yüksek", "Ortalama", "Std. sapma"], dec=",", block="Blok",
          no="No", card="Kalp", respg="Solunum", readings="ölçüm")
KEYS = ["HR", "PULSE", "RESP", "SpO2"]

def fmt(v): return "" if np.isnan(v) else str(int(round(v)))
def content(rec, L):
    x = bidmc_read.read(rec, SRC); d = x["data"]
    idx = [i * STEP for i in range(NREAD)]
    times = [f"{t // 60:02d}:{t % 60:02d}" for t in idx]
    series = [[fmt(d[k][i]) for i in idx] for k in KEYS]
    fields = [(L["rec"], f"BIDMC-{rec:02d}"), (L["age"], f"{x['age']} {L['years']}"), (L["sex"], L[x["sex"]]),
              (L["unit"], L["unitv"]), (L["length"], f"{x['n']} s"), (L["interval"], f"{STEP} s"),
              (L["nread"], str(NREAD)), (L["source"], L["sourcev"]), (L["lic"], L["licv"])]
    summ = [L["shead"]]
    for k, name, u in zip(KEYS, L["rows"][1:], L["units"]):
        v = d[k]
        summ.append([name, u, fmt(np.nanmin(v)), fmt(np.nanmax(v)), f"{np.nanmean(v):.1f}".replace(".", L["dec"]),
                     f"{np.nanstd(v, ddof=1):.2f}".replace(".", L["dec"])])
    return dict(x=x, times=times, series=series, fields=fields, summary=summ)

def base_doc():
    doc = Document(); s = doc.sections[0]
    s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    s.left_margin = s.right_margin = Cm(1.5); s.top_margin = s.bottom_margin = Cm(1.5)
    st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(8)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    st.paragraph_format.space_after = Pt(2); st.paragraph_format.space_before = Pt(0)
    return doc
def para(doc, text, bold=False, size=None, align=None, after=None):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold
    if size: r.font.size = Pt(size)
    if align: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if text == "": r.font.size = Pt(3)
    return p
def table(doc, rows, widths, ruled=True, bold_first_col=True, header_row=False, repeat=False, keep=True):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.alignment = WD_TABLE_ALIGNMENT.LEFT
    if ruled: t.style = "Table Grid"
    t.autofit = False
    tblPr = t._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(f'<w:tblCellMar {nsdecls("w")}><w:left w:w="40" w:type="dxa"/><w:right w:w="40" w:type="dxa"/></w:tblCellMar>'))
    for j, w in enumerate(widths): t.columns[j].width = Cm(w)
    cells = t._cells  # cache unmerged cells once; identical row-major indexing
    for i, row in enumerate(rows):
        for j, txt in enumerate(row):
            c = cells[i * len(rows[0]) + j]; c.width = Cm(widths[j]); p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0); r = p.add_run(txt)
            if keep and i < len(rows) - 1: p.paragraph_format.keep_with_next = True
            r.bold = (bold_first_col and j == 0) or (header_row and i == 0)
    if repeat: t.rows[0]._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    return t
def header_text(doc, C, L):
    para(doc, L["title"], bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)
    f = C["fields"]
    for grp in (f[0:4], f[4:7], f[7:9]):
        para(doc, "    ".join(f"{k}: {v}" for k, v in grp))
def header_image(C, L, path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(860 / 120, 440 / 120), dpi=120); fig.patch.set_facecolor("white")
    fig.text(0.5, 0.93, L["title"], ha="center", va="center", fontsize=12, fontweight="bold", family="DejaVu Serif")
    f = C["fields"]; y = 0.83
    for grp in (f[0:4], f[4:7], f[7:9]):
        fig.text(0.03, y, "    ".join(f"{k}: {v}" for k, v in grp), fontsize=8.5, family="DejaVu Serif", va="center"); y -= 0.065
    ax = fig.add_axes([0.03, 0.05, 0.94, 0.55]); hr = C["x"]["data"]["HR"]
    ax.plot(np.arange(len(hr)), hr, color="black", lw=1.0)
    ax.set_xticks(np.arange(0, 481, 30)); ax.set_yticks(np.linspace(np.nanmin(hr) - 2, np.nanmax(hr) + 2, 9))
    ax.grid(True, color="black", lw=0.4, ls=":"); ax.tick_params(labelbottom=False, labelleft=False, length=0)
    ax.set_xlim(0, 480)
    for s in ax.spines.values(): s.set_linewidth(1.0)
    fig.savefig(path, dpi=120); plt.close(fig)
def summary(doc, C, L, ruled=True):
    para(doc, L["summary"], bold=True, size=9, after=2)
    table(doc, C["summary"], [3.0, 2.2, 2.0, 2.0, 2.0, 2.0], ruled=ruled, header_row=True); para(doc, "", after=4)
def blocks(C, L):
    out = []
    for b in range(NREAD // PER):
        sl = slice(b * PER, (b + 1) * PER)
        out.append([[L["rows"][0]] + C["times"][sl]] + [[L["rows"][i + 1]] + C["series"][i][sl] for i in range(4)])
    return out
W16 = [1.8] + [1.07] * 15

def build(rec, lay):
    L = TR if lay == "L7" else EN; C = content(rec, L); doc = base_doc(); B = blocks(C, L)
    gt = dict(id=f"bidmc{rec:02d}_{lay}", record=rec, layout=lay, language="tr" if lay == "L7" else "en",
              title=L["title"], fields=C["fields"], summary=C["summary"], row_labels=L["rows"],
              readings=[dict(time=C["times"][i], **{k: C["series"][j][i] for j, k in enumerate(KEYS)}) for i in range(NREAD)],
              header_is_image=(lay == "L2"), extra_text=[L["summary"], L["data"]])
    if lay == "L2":
        img = f"{OUT}/bidmc{rec:02d}_L2_header.png"; header_image(C, L, img)
        doc.add_picture(img, width=Cm(18.0)); doc.paragraphs[-1].paragraph_format.space_after = Pt(6)
    else:
        header_text(doc, C, L)
    ruled = lay != "L3"
    if lay != "L6": summary(doc, C, L, ruled); para(doc, L["data"], bold=True, size=9, after=2)
    if lay in ("L1", "L2", "L3", "L7"):
        for tb in B: table(doc, tb, W16, ruled=ruled); para(doc, "", after=4)
        gt["tables"] = B
    elif lay == "L4":
        rows = [[L["no"]] + L["rows"]] + [[str(i + 1), C["times"][i]] + [C["series"][j][i] for j in range(4)] for i in range(NREAD)]
        table(doc, rows, [1.5, 2.5, 2.5, 2.5, 2.5, 2.5], bold_first_col=False, header_row=True, repeat=True, keep=False)
        gt["tables"] = [rows]
    elif lay == "L5":
        gt["tables"] = []; gt["merged"] = []
        for b, tb in enumerate(B):
            title = f"{L['block']} {b + 1} ({tb[0][1]}–{tb[0][-1]})"
            rows = [[title] + [""] * 16, [""] + tb[0], [L["card"]] + tb[1], [""] + tb[2], [L["respg"]] + tb[3], [""] + tb[4]]
            t = table(doc, rows, [1.9, 1.1] + [0.98] * 15, bold_first_col=True)
            t.cell(0, 0).merge(t.cell(0, 16)); t.cell(2, 0).merge(t.cell(3, 0)); t.cell(4, 0).merge(t.cell(5, 0))
            for c in (t.cell(0, 0), t.cell(2, 0), t.cell(4, 0)):
                for p in c.paragraphs[1:]: p._p.getparent().remove(p._p)
            para(doc, "", after=4); gt["tables"].append(tb); gt["merged"].append([title, L["card"], L["respg"]])
    elif lay == "L6":
        summary(doc, C, L)
        doc.add_paragraph()._p.get_or_add_pPr().append(parse_xml(
            f'<w:sectPr {nsdecls("w")}><w:type w:val="continuous"/><w:pgSz w:w="11906" w:h="16838"/>'
            f'<w:pgMar w:top="850" w:right="850" w:bottom="850" w:left="850" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>'))
        gt["tables"] = []; gt["captions"] = []
        for b in range(6):
            sl = range(b * 25, (b + 1) * 25)
            cap = f"{L['block']} {b + 1}: {L['readings']} {b * 25 + 1}–{(b + 1) * 25}"
            para(doc, cap, bold=True, after=2)
            rows = [L["rows"]] + [[C["times"][i]] + [C["series"][j][i] for j in range(4)] for i in sl]
            table(doc, rows, [1.7, 1.6, 1.6, 1.6, 1.6], bold_first_col=False, header_row=True); para(doc, "", after=4)
            gt["tables"].append(rows); gt["captions"].append(cap)
        sp = doc.sections[-1]._sectPr
        for c in sp.findall(qn("w:cols")): sp.remove(c)
        sp.append(parse_xml(f'<w:cols {nsdecls("w")} w:num="2" w:space="400"/>'))
        t0 = sp.find(qn("w:type"))
        if t0 is None: sp.insert(0, parse_xml(f'<w:type {nsdecls("w")} w:val="continuous"/>'))
    doc.save(f"{OUT}/{gt['id']}.docx"); json.dump(gt, open(f"{OUT}/{gt['id']}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for r in RECS:
    for lay in ("L1", "L2", "L3", "L4", "L5", "L6", "L7"): build(r, lay)
print("built", len(RECS) * 7, "documents")
