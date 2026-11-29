from pathlib import Path
import csv, math
r=Path(__file__).resolve().parents[1]/"replication"
def read(stage):
    with (r/f"stage_{stage}_aggregate_comparison.csv").open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))
def close(a,b):assert math.isclose(float(a),float(b),abs_tol=1e-8,rel_tol=1e-8),(a,b)
b=read("2B");c=read("2C");d=read("2D")
for x in b:
    for k in ("value_acc","f1","summary_acc"):close(float(x[f"{k}_fresh_pp"])-float(x[f"{k}_historical_pp"]),x[f"{k}_delta_pp"])
close(max(abs(float(x["value_acc_delta_pp"])) for x in b),0.5666666666666664)
for x in c:
    for k in ("tab.value_acc","txt.value_acc","tab.summary_acc","txt.summary_acc","text.f1"):
        if x[f"{k}.fresh"] and x[f"{k}.historical"]:close(100*(float(x[f"{k}.fresh"])-float(x[f"{k}.historical"])),x[f"{k}.delta_pp"])
    assert x["expected"]==x["paired"]
for x in d:
    for k in ("precision","recall","f1"):close(100*(float(x[f"fresh_{k}"])-float(x[f"historical_{k}"])),x[f"{k}_delta_pp"])
    assert x["expected"]==x["paired"]==x["successful"] and int(x["failed"])==int(x["missing"])==0
comp={x["method"]:x for x in d if x["cohort"]=="competition"}
assert len(comp)==7
close(comp["Docling"]["fresh_f1"],0.8723332765850786);close(comp["Camelot S"]["fresh_f1"],0.6049743662423888)
assert int(comp["Docling"]["fresh_n_tables"])==156
print(f"PASS: {len(b)} RapidOCR, {len(c)} Docling clinical and {len(d)} ICDAR aggregate rows checked; stored comparisons, not fresh inference")
