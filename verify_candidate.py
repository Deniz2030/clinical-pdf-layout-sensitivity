from pathlib import Path
import json,hashlib,sys
root=Path(__file__).resolve().parent
m=json.loads((root/'MANIFEST_SHA256.json').read_text())
actual={str(p.relative_to(root)).replace('\\','/'):p for p in root.rglob('*') if p.is_file() and p.name!='MANIFEST_SHA256.json' and '__pycache__' not in p.parts}
errors=[]
for n,r in m.items():
 p=actual.get(n)
 if p is None or p.stat().st_size!=r['bytes'] or hashlib.sha256(p.read_bytes()).hexdigest()!=r['sha256']:errors.append(n)
errors+=sorted(set(actual)-set(m))
print('FAIL: '+', '.join(errors) if errors else f'PASS: {len(m)} files match manifest')
sys.exit(bool(errors))
