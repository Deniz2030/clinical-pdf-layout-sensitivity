"""Summarize fresh OCR runs, matched skew pilot and equal-patient sensitivity of original and new results."""
import sys,json,csv,glob,statistics as st,collections,os,hashlib
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve(); OUT=Path(sys.argv[2]).resolve(); sys.path.insert(0,str(OUT)); import rerun_tesseract as R
E=R.E; CL={3:'a',4:'b',5:'c',6:'d',7:'d',8:'d',9:'d',10:'e'}
def rows(folder):return [x for p in sorted(folder.glob('*.json')) for x in json.load(open(p))]
def mean(r,k):return 100*st.mean(x[k] for x in r)
def equal(r,k):return 100*st.mean(st.mean(x[k] for x in r if CL[x['record']]==p) for p in sorted({CL[x['record']] for x in r}))
def summary(r,ar):
 d=collections.defaultdict(list); a=collections.defaultdict(list)
 def key(x):return (x.get('kind','physical' if 'file' in x else 'simulated'),x['layout'],x['file'].split('_scan')[1][0] if '_scan' in x.get('file','') else '-',x['deskew'])
 for x in r:d[key(x)].append(x)
 for x in ar:a[key(x)].append(x)
 return [dict(kind=k[0],layout=k[1],scan=k[2],deskew=k[3],n=len(v),original_value_acc=mean(a[k],'value_acc') if a[k] else None,value_acc=mean(v,'value_acc'),equal_patient_acc=equal(v,'value_acc'),triplet_precision=mean(v,'triplet_precision'),triplet_recall=mean(v,'triplet_recall'),triplet_f1=mean(v,'triplet_f1')) for k,v in sorted(d.items())]
res=ROOT/'results/layouts'; gt=ROOT/'data/layout_reports/ground_truth'; r=rows(OUT/'tesseract_outputs'); controlled=rows(OUT/'controlled_outputs'); orig=json.load(open(res/'scan_tesseract_deskew.json'))['rows']+[x for x in json.load(open(res/'real_scans.json')) if x['engine']=='tesseract']; summaries=summary(r,orig)
assert len(r)==92 and len(controlled)==20
for x in summaries: print(x['kind'],x['layout'],x['scan'],x['deskew'],*[round(x[k],2) for k in ['original_value_acc','value_acc','equal_patient_acc','triplet_precision','triplet_recall','triplet_f1']])
# Matched fixed-resolution rotation: baseline A, synthetic angle, same angle corrected.
cs=[]
for L in ['L1','L3']:
 base=[x for x in r if x['kind']=='physical' and x['layout']==L and '_scanA_' in x['file'] and not x['deskew']]; before=[x for x in controlled if x['layout']==L and not x['deskew']]; after=[x for x in controlled if x['layout']==L and x['deskew']]; cs.append(dict(layout=L,n=len(base),baseline=mean(base,'value_acc'),rotated=mean(before,'value_acc'),deskewed=mean(after,'value_acc'),rotated_triplet_f1=mean(before,'triplet_f1'),deskewed_triplet_f1=mean(after,'triplet_f1')))
print('CONTROLLED',cs)
# All archived original methods: recording-vs-patient weighting and leave-one-cluster-out ranges.
a=json.load(open(res/'bidmc_results.json')); groups=collections.defaultdict(list)
for x in a:
 if x['record']>=3:groups[(x['task'],x['library'],x['cfg'],x['layout'])].append(x)
for fname in ['routed_rapidocr3','routed_rapidocr3_deskew']:
 for x in json.load(open(res/(fname+'.json')))['test_rows']:
  groups[('ocr',fname,'-',x['layout'])].append(x)
for x in json.load(open(res/'scan_tesseract_deskew.json'))['rows']:
 groups[('ocr','Tesseract_deskew_control',str(x['deskew']),x['layout'])].append(x)
pat=[]
for k,v in sorted(groups.items()):
 if len(v)!=8:continue
 vals={p:mean([x for x in v if CL[x['record']]==p],'value_acc') for p in sorted(set(CL.values()))}; loo=[st.mean(q for p,q in vals.items() if p!=omit) for omit in vals]; pat.append(dict(task=k[0],library=k[1],configuration=k[2],layout=k[3],record_weighted=mean(v,'value_acc'),patient_weighted=st.mean(vals.values()),delta=st.mean(vals.values())-mean(v,'value_acc'),leave_one_patient_out_min=min(loo),leave_one_patient_out_max=max(loo),patient_values=vals))
print('largest weighting differences:',sorted(pat,key=lambda x:abs(x['delta']),reverse=True)[:5])
# Ground truth integrity and triplet scorer tests. No claim of patient independence beyond archive clusters.
byrec=collections.defaultdict(list); missing=0
for p in sorted(gt.glob('*.json')):
 g=json.load(open(p)); byrec[g['record']].append(g); assert len(g['readings'])==150; missing+=sum(not E.cell(z[k]) for z in g['readings'] for k in ['HR','PULSE','RESP','SpO2'])
assert len(byrec)==10 and all(len(gs)==9 and all(g['readings']==gs[0]['readings'] for g in gs) for gs in byrec.values())
clean=[]
for gs in byrec.values():
 for g in gs:
  rr=[row for tab in g['tables'] for row in tab]; m=R.triplets(rr,g); clean.append((g['id'],m)); assert E.readings(rr,g)['value_acc']==1
# Metric validation on a complete report: true extra timestamp, duplicate, and wrong value.
g=next(g for g in byrec[3] if g['layout']=='L6'); rr=[row for tab in g['tables'] for row in tab]; m=R.triplets(rr,g); assert m['triplet_f1']==1
bad=['99:59','1','2','3','4']; x=R.triplets(rr+[bad],g); assert x['triplet_fp']==4 and E.readings(rr+[bad],g)['value_acc']==1
orig_row=next(r for r in rr if E.TIME.match(str(r[0])) and all(str(y) for y in r[1:5])); y=R.triplets(rr+[orig_row],g); assert y['triplet_fp']==4
assert x['triplet_f1']<1 and y['triplet_f1']<1
print('GT',len(clean),'missing',missing,'perfect triplet',sum(m['triplet_f1']==1 for _,m in clean),'metric tests',x,y)
# Angle reproducibility and per-document accuracy match.
lookup={(x.get('file',x['id']),x['deskew']):x for x in orig}; exact=sum(x['values_ok']==lookup[(x['file'] if x['kind']=='physical' else x['id'],x['deskew'])]['values_ok'] for x in r); angle_equal=sum(x['page_angles']==lookup[(x['file'],x['deskew'])]['page_angles'] for x in r if x['kind']=='physical');print('exact rows',exact,'angle match',angle_equal)
for name,items in [('tesseract_summary',summaries),('controlled_skew_summary',cs),('patient_sensitivity',pat)]:
 (OUT/(name+'.json')).write_text(json.dumps(items,indent=2));
 with open(OUT/(name+'.csv'),'w') as f:w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
(OUT/'metric_validation.json').write_text(json.dumps(dict(report_count=len(clean),missing_slots_across_layouts=missing,identical_measurements_within_record=True,perfect_triplet_count=sum(m['triplet_f1']==1 for _,m in clean),extra_measurements=x,duplicate_measurements=y,legacy_extra_accuracy=E.readings(rr+[bad],g)['value_acc'],exact_ocr_rows=exact,angle_equal_rows=angle_equal),indent=2))
