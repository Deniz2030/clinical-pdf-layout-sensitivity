"""Independent frozen-schema parser/scorer for stored Tesseract predictions; no OCR rerun."""
import csv,json,pathlib,sys,re,unicodedata,collections,copy
ROOT=pathlib.Path(sys.argv[1]); CP=pathlib.Path(sys.argv[2]); OUT=pathlib.Path(__file__).parent
KEYS=('HR','PULSE','RESP','SpO2'); EN=('Time','HR','Pulse','Resp','SpO2'); TR=('Zaman','Kalp hızı','Nabız','Solunum','SpO2')
def canon(v):return ' '.join(unicodedata.normalize('NFKC','' if v is None else str(v)).split())
def key(v):return ''.join(v.split()).lower()
def infer(rows,lang):
 labels={key(v):i for i,v in enumerate(TR if lang=='tr' else EN)}; got={}; triples=[]; block=None
 for row in rows:
  c=[canon(v) for v in row]; ts=[i for i,v in enumerate(c) if re.fullmatch(r'\d{2}:\d{2}',v)]; m=None
  for start in range(min(3,len(c))):
   for n in (1,2):
    if key(' '.join(c[start:start+n])) in labels:
     m=(labels[key(' '.join(c[start:start+n]))],start+n);break
   if m is not None:break
  if len(ts)>=2 and m and m[0]==0: block=c[m[1]:];continue
  if len(ts)==1:
   i=ts[0]; vals=c[i+1:i+5];got.setdefault(c[i],dict(zip(KEYS,vals)));triples.extend((c[i],k,v) for k,v in zip(KEYS,vals) if v);block=None;continue
  if block is not None and m and m[0]>0 and len(c[m[1]:])==len(block):
   for t,v in zip(block,c[m[1]:]):
    if re.fullmatch(r'\d{2}:\d{2}',t):
     k=KEYS[m[0]-1];got.setdefault(t,{})[k]=v
     if v:triples.append((t,k,v))
 return got,collections.Counter(triples)
def score(pred,ref):
 got,t=pred; actual=collections.Counter((r['time'],k,canon(r[k])) for r in ref for k in KEYS if canon(r[k]));tp=sum((actual&t).values());fp=sum(t.values())-tp;fn=sum(actual.values())-tp
 ok=sum(got.get(r['time'],{}).get(k,None)==r[k] for r in ref for k in KEYS);return dict(values_ok=ok,tp=tp,fp=fp,fn=fn,f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0)
def rows(text):return [v.replace('|',' ').split() for v in unicodedata.normalize('NFKC',text).splitlines() if v.strip()]
result=[]
for p in sorted((CP/'full_ocr').glob('*.json')):
 g=json.loads((ROOT/'data/layout_reports/ground_truth'/p.name).read_text());lang='tr' if g['layout']=='L7' else 'en';assert tuple(g['row_labels'])==(TR if lang=='tr' else EN)
 for r in json.loads(p.read_text()):
  pred=infer(rows(r['raw_text']),lang);s=score(pred,g['readings']);result.append(dict(id=g['id'],config=r['cfg'],expected=r['values_ok'],**s,match=s['values_ok']==r['values_ok']))
assert len(result)==324
with open(OUT/'INDEPENDENT_SCORE_COMPARISON.csv','w') as f:w=csv.DictWriter(f,fieldnames=list(result[0]));w.writeheader();w.writerows(result)
print('matching',sum(r['match'] for r in result),'of',len(result))
ref=[dict(time='00:00',HR='70',PULSE='71',RESP='15',SpO2='98'),dict(time='00:03',HR='72',PULSE='73',RESP='16',SpO2='')]; original=[['00:00','70','71','15','98'],['00:03','72','73','16','']]
cases=[('perfect',original,8,7,0,0),('duplicate',original+[original[0]],8,7,4,0),('extra time',original+[['09:59','70','71','15','98']],8,7,4,0),('wrong variable',[['00:00','71','70','15','98'],original[1]],6,5,2,2),('wrong time',[['09:59','70','71','15','98'],original[1]],4,3,4,4),('missing row',[original[0]],4,4,0,3),('wrong blank',[original[0],['00:03','72','73','16','99']],7,7,1,0),('unicode normalization',[['００:００','７０','71','15','98'],original[1]],8,7,0,0)]
edge=[]
for name,rr,*expect in cases:
 x=score(infer(rr,'en'),ref);observed=[x[k] for k in ('values_ok','tp','fp','fn')];edge.append(dict(case=name,expected=str(expect),observed=str(observed),status='PASS' if observed==expect else 'FAIL',f1=x['f1']))
with open(OUT/'METRIC_EDGE_CASE_TESTS.csv','w') as f:w=csv.DictWriter(f,fieldnames=list(edge[0]));w.writeheader();w.writerows(edge)
print('edge cases',edge)
assert all(x['status']=='PASS' for x in edge)
