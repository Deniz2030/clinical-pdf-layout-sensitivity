from pathlib import Path, PurePosixPath
import zipfile, hashlib, json, csv, collections, statistics, shutil, re, ast, sys, subprocess, copy, os, importlib.util, platform
import fitz
from docx import Document
D=Path('/mnt/data'); O=D/'paper2_v1_execution'; A=D/'clinical-pdf-layout-benchmark(3).zip'; E=O/'extracted'; E.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def write(name, x): (O/name).write_text(json.dumps(x,indent=2,ensure_ascii=False))
def table(name,rows):
 if not rows:return
 with open(O/name,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
manifest=[]; archives=[]
for a in [A,D/'Paper2_OCR_Verification_and_Scientific_Strengthening_Checkpoint03.zip',D/'Paper2_Scientific_Revision_and_OCR_Verification_Checkpoint04.zip']:
 with zipfile.ZipFile(a) as z:
  names=[i.filename for i in z.infolist()]; assert len(names)==len(set(names)); assert z.testzip() is None
  for i in z.infolist():
   p=PurePosixPath(i.filename); assert not p.is_absolute() and '..' not in p.parts and not (i.external_attr>>16 & 0o170000)==0o120000 and not i.flag_bits&1
   if i.is_dir():continue
   data=z.read(i); manifest.append(dict(archive=a.name,member=i.filename,bytes=i.file_size,sha256=hashlib.sha256(data).hexdigest(),status='INTEGRITY_TESTED; semantic coverage tracked separately'))
   if a==A:
    out=E/p;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data)
  archives.append(dict(file=a.name,sha256=sha(a),bytes=a.stat().st_size,members=len(names),integrity='PASS'))
R=E/'clinical-pdf-layout-benchmark'; L=R/'data/layout_reports'; Q=R/'results/layouts'; GT={p.stem:json.loads(p.read_text()) for p in (L/'ground_truth').glob('*.json')}
assert set(GT)=={f'bidmc{i:02}_L{j}' for i in range(1,11) for j in range(1,10)}
rows=[]
for p in sorted(list((L/'pdf').glob('*.pdf'))+list((L/'real_scans').glob('*.pdf'))):
 key=p.stem.split('_scan')[0];g=GT[key];
 with fitz.open(p) as doc:
  pages=len(doc); texts=[len(x.get_text().strip()) for x in doc]; images=[len(x.get_images()) for x in doc]
  assert pages==g['pages']; assert len(g['readings'])==150; assert len({x['time'] for x in g['readings']})==150
  if '_scan' in p.stem or g['layout'] in ['L8','L9']: assert not any(texts)
  rows.append(dict(file=str(p.relative_to(R)),id=key,record=g['record'],layout=g['layout'],split='selection' if g['record']<3 else 'test',pages=pages,text_chars=str(texts),image_counts=str(images),slots=600,sha256=sha(p),gt_sha256=sha(L/'ground_truth'/(key+'.json'))))
for rec in range(1,11):
 v=[g['readings'] for g in GT.values() if g['record']==rec]; assert len(v)==9 and all(x==v[0] for x in v)
assert len(rows)==120
for p in (R/'code').rglob('*.py'):ast.parse(p.read_text())
table('INPUT_AND_MEMBER_MANIFEST.csv',manifest);table('DATASET_METHOD_COVERAGE.csv',rows)
# Load inspected pure scoring module; raw OCR checkpoint payloads directly from ZIP, not prior summaries.
sys.path.insert(0,str(R/'code/layouts'));import scoring_layouts as S
main=json.loads((Q/'bidmc_results.json').read_text()); lookup={(x['id'],x['cfg']):x for x in main if x['library']=='pytesseract'}
rr=[]; tuning=collections.defaultdict(list); outputs={}
with zipfile.ZipFile(D/'Paper2_Scientific_Revision_and_OCR_Verification_Checkpoint04.zip') as z:
 for n in z.namelist():
  if '/full_ocr/' not in n or not n.endswith('.json'):continue
  for x in json.loads(z.read(n)):
   key=x['id']; cfg=x['cfg'];g=GT[key]; y=S.readings(S.text_rows(x['raw_text']),g); assert y['values_ok']==x['values_ok']; a=lookup.get((key,cfg));
   if a: assert a['values_ok']==y['values_ok']
   rr.append(dict(id=key,config=cfg,recomputed=y['values_ok'],checkpoint=x['values_ok'],main_archive=a['values_ok'] if a else '',scope='stored raw OCR rescoring; prior fresh inference provenance not re-executed'))
   outputs[(key,cfg)]=x['raw_text']
   if g['record']<=2 and (cfg=='L' or cfg.startswith('tune_')):tuning['200_4' if cfg=='L' else cfg[5:]].append(y['value_acc'])
assert len(rr)==324 and sum(x['main_archive']!='' for x in rr)==270
archive_tune=json.loads((Q/'tune_ocr.json').read_text());tt=[dict(config=k,n=len(v),recomputed=statistics.mean(v),archived=archive_tune[k]['value_acc']) for k,v in sorted(tuning.items())]; assert all(x['n']==18 for x in tt)
table('PREDICTION_AND_SCORE_RECONCILIATION.csv',rr);table('TUNING_RECONCILIATION.csv',tt)
# Rebuild summary from archived per-report outcomes with inspected native make_tables script.
IR=R/'results/icdar2013';cmd=[sys.executable,str(R/'code/layouts/make_tables.py'),str(Q/'bidmc_results.json'),str(Q/'docling_bidmc_scored.json'),str(IR/'icdar_results.json'),str(IR/'docling_icdar_scored.json'),str(O/'REBUILT_SUMMARY.json')]; p=subprocess.run(cmd,capture_output=True,text=True,check=True);(O/'make_tables.log').write_text(' '.join(cmd)+'\n'+p.stdout+p.stderr); a=json.loads((O/'REBUILT_SUMMARY.json').read_text()); b=json.loads((Q/'summary_tables.json').read_text());
def flatten(v):
 if isinstance(v,dict): return [x for q in v.values() for x in flatten(q)]
 if isinstance(v,list): return [x for q in v for x in flatten(q)]
 return [v]
u,v=flatten(a),flatten(b); assert len(u)==len(v); delta=max(abs(x-y) for x,y in zip(u,v) if isinstance(x,(int,float))); assert all(round(x,1)==round(y,1) if isinstance(x,(int,float)) else x==y for x,y in zip(u,v)); write('SUMMARY_REBUILD_COMPARISON.json',dict(exact_json=a==b,max_numeric_absolute_difference=delta,published_one_decimal_agreement=True))
# independent group means/counts for the main headline claims
rapid={k:json.loads((Q/k).read_text())['test_rows'] for k in ['routed_rapidocr3.json','routed_rapidocr3_deskew.json']}; phys=json.loads((Q/'real_scans.json').read_text()); vals=[]
for k,v in rapid.items():
 for layout in ['L8','L9']:
  a=[x for x in v if x['layout']==layout]; vals.append(dict(claim=k+' '+layout,n=len(a),mean=statistics.mean(x['values_ok']/600 for x in a)))
for d in [False,True]:
 a=[x for x in phys if x['engine'].lower().startswith('rapid') and x['deskew']==d and x['layout']=='L1' and '_scanB_' in x['file']];
 if a: vals.append(dict(claim=f'RapidOCR physical ruled B deskew={d}',n=len(a),mean=statistics.mean(x['values_ok']/600 for x in a)))
for j in range(1,8):
 a=[x for x in main if x['record']>=3 and x['task']=='routed' and x['layout']==f'L{j}'];vals.append(dict(claim=f'Routed L{j}',n=len(a),mean=statistics.mean(x['values_ok']/600 for x in a)))
table('HEADLINE_CHECKS.csv',vals)
# Clean OCR smoke with no access to the report-specific reference in recognition. Freeze input and settings before run.
import cv2,numpy as np,pytesseract
from PIL import Image
from pdf2image import convert_from_path
os.environ['OMP_THREAD_LIMIT']='1';cv2.setNumThreads(1)
# Use exact archived line-removal algorithm, inspected before AST isolation.
f=R/'code/layouts/bench_layouts.py'; node=next(x for x in ast.parse(f.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='delines');exec(compile(ast.Module(body=[node],type_ignores=[]),str(f),'exec'))
key='bidmc03_L1';pdf=L/'pdf'/(key+'.pdf'); td=R/'environment/tessdata';cfg=f'--tessdata-dir "{td}" --oem 1 --psm 4';lang='eng'; fresh=[]
for i in [1,2]:
 text='\n'.join(pytesseract.image_to_string(delines(im,200),lang=lang,config=cfg) for im in convert_from_path(str(pdf),dpi=200)); out=O/f'fresh_ocr_repeat_{i}.txt';out.write_text(text); fresh.append(text)
# Reference first enters scoring here; prediction already frozen on disk.
g=GT[key];score=S.readings(S.text_rows(fresh[0]),g); altered=copy.deepcopy(g)
for x in altered['readings']:
 for k in ['HR','PULSE','RESP','SpO2']:x[k]='99999'
negative=S.readings(S.text_rows(fresh[0]),altered)['values_ok']; assert negative==0 and score['values_ok']>0
rep=dict(id=key,config='200 dpi / PSM4 / line removal / eng',pdf_sha256=sha(pdf),tessdata_sha256=sha(td/'eng.traineddata'),tesseract=str(pytesseract.get_tesseract_version()),python=sys.version,platform=platform.platform(),repeat_token_exact=fresh[0]==fresh[1],checkpoint_text_exact=fresh[0]==outputs[key,'L'],values_ok=score['values_ok'],archived_values_ok=lookup[key,'L']['values_ok'],altered_reference_values_ok=negative,output_sha256=[sha(O/f'fresh_ocr_repeat_{i}.txt') for i in [1,2]],note='one report, two fresh OCR runs; reference-value negative control limited to this case')
write('REPEAT_RUN_COMPARISON.json',rep)
# Manuscript overlap: compare paragraph-normalized exact matches and 8-word sequences; bibliography omitted.
a=Document(D/'paper1_source.docx');b=Document(D/'Clinical_Table_Layout_Sensitivity_Revised_V2_Authors.docx')
def paras(doc):
 out=[]
 for p in doc.paragraphs:
  t=p.text.strip();
  if t.lower()=='references':break
  if len(t.split())>=15:out.append(t)
 return out
def grams(t):
 w=re.findall(r'\w+',t.lower());return {tuple(w[i:i+8]) for i in range(len(w)-7)}
pa,pb=paras(a),paras(b);ga=set().union(*(grams(t) for t in pa)); gb=set().union(*(grams(t) for t in pb)); overlap=dict(paper1_sha256=sha(D/'paper1_source.docx'),paper2_sha256=sha(D/'Clinical_Table_Layout_Sensitivity_Revised_V2_Authors.docx'),long_paragraph_exact_matches=len(set(pa)&set(pb)),shared_8grams=len(ga&gb),paper2_8grams=len(gb),note='text only; not plagiarism screening, code/data/figure overlap not cleared');write('PAPER1_PAPER2_OVERLAP_LEDGER.json',overlap)
write('AUDIT_SUMMARY.json',dict(archives=archives,pdf_count=len(rows),generated_count=90,physical_count=30,ground_truth_count=len(GT),archived_rows_rescored=len(rr),main_count_matches=270,tuning=tt,summary_rebuild_exact=False,summary_rebuild_one_decimal=True,summary_max_delta=delta,headline=vals,fresh=rep,overlap=overlap,available_engines={k:bool(importlib.util.find_spec(k)) for k in ['rapidocr','docling','easyocr','onnxruntime']}));print(json.dumps({'archive':archives[0],'rescore':len(rr),'fresh':rep,'headline':vals,'overlap':overlap},indent=2))
