"""Compare independent OCR counts with supplied main benchmark; summarize complete tuning separately."""
import sys,json,csv,collections,statistics
from pathlib import Path
root=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2]).resolve()
orig=json.load(open(root/'results/layouts/bidmc_results.json')); lookup={(r['id'],r['cfg']):r for r in orig if r['library']=='pytesseract'}
rows=[x for p in sorted((out/'full_ocr').glob('*.json')) for x in json.load(open(p))]; assert len({(x['id'],x['cfg']) for x in rows})==len(rows)
comp=[]
for x in rows:
 if x['cfg'] not in ('D','T','L'):continue
 a=lookup[(x['id'],x['cfg'])];comp.append(dict(id=x['id'],record=x['record'],layout=x['layout'],cfg=x['cfg'],original_values_ok=a['values_ok'],new_values_ok=x['values_ok'],original_value_acc=a['value_acc'],new_value_acc=x['value_acc'],exact_count_match=x['values_ok']==a['values_ok']))
with (out/'full_ocr_comparison.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(comp[0]));w.writeheader();w.writerows(comp)
tuning=[]; original_tune=json.load(open(root/'results/layouts/tune_ocr.json'))
for cfg,k in [('L','200_4'),('tune_200_6','200_6'),('tune_300_4','300_4'),('tune_300_6','300_6')]:
 rr=[x for x in rows if x['record']<=2 and x['cfg']==cfg];assert len(rr)==18,(cfg,len(rr));tuning.append(dict(config=k,n=len(rr),archived_tune_value_acc=original_tune[k]['value_acc'],rerun_value_acc=statistics.mean(x['value_acc'] for x in rr),rerun_token_f1=statistics.mean(x['f1'] for x in rr),by_layout={l:statistics.mean(x['value_acc'] for x in rr if x['layout']==l) for l in sorted({x['layout'] for x in rr})}))
(out/'tuning_recomputed.json').write_text(json.dumps(tuning,indent=2));summary=dict(total_fresh_runs=len(rows),expected_total=324,full_page_runs=len(comp),expected_full_page_runs=270,full_page_exact_count_matches=sum(x['exact_count_match'] for x in comp),test_runs=sum(x['record']>=3 for x in comp),expected_test_runs=216,by_config={k:dict(completed=sum(x['cfg']==k for x in comp),expected=90,exact_matches=sum(x['cfg']==k and x['exact_count_match'] for x in comp)) for k in ['D','T','L']},tuning_runs=72,selected_original=max(original_tune,key=lambda k:original_tune[k]['value_acc']),selected_rerun=max(tuning,key=lambda x:x['rerun_value_acc'])['config'],tuning_selected_matches_main=sum(x['exact_count_match'] and x['record']<=2 and x['cfg']=='L' for x in comp))
(out/'full_ocr_verification.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
