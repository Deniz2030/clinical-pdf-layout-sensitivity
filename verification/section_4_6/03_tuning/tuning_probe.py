import sys,json,pathlib,statistics,csv
root=pathlib.Path(sys.argv[1]); cp=pathlib.Path(sys.argv[2]); sys.path.insert(0,str(root/'code/layouts'));import scoring_layouts as E
base=json.loads((root/'results/layouts/tune_ocr.json').read_text()); out=[]
for mode,key in [('current',lambda s: ''.join(s.split()).lower()),('case_sensitive',lambda s: ''.join(s.split())),('case_sensitive_space',lambda s:s),('lower_space',lambda s:s.lower())]:
 E._key=key
 for cfg in base:
  scores={};fs=[]
  for p in sorted((cp/'full_ocr').glob('bidmc0[12]_*.json')):
   g=json.loads((root/'data/layout_reports/ground_truth'/p.name).read_text());r=next(x for x in json.loads(p.read_text()) if x['cfg']==('L' if cfg=='200_4' else 'tune_'+cfg)); scores.setdefault(g['layout'],[]).append(E.readings(E.text_rows(r['raw_text']),g)['value_acc']);fs.append(E.text_metrics(r['raw_text'],g)['f1'])
  v={k:statistics.mean(v) for k,v in scores.items()}; n=sum(abs(v[k]-base[cfg]['by_layout'][k])<1e-10 for k in v); out.append(dict(mode=mode,config=cfg,mean=statistics.mean(v.values()),archived=base[cfg]['value_acc'],matching_layouts=n,token_f1=statistics.mean(fs),archived_f1=base[cfg]['f1'],**v))
with open(pathlib.Path(__file__).with_name('TUNING_SCORER_PROBE.csv'),'w') as f:w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for r in out:print(r['mode'],r['config'],r['mean'],r['archived'],r['matching_layouts'])
