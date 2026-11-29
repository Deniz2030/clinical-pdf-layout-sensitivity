"""Acquire or verify the 20 version-1.0.0 BIDMC source files. No source data bundled."""
import argparse, hashlib, json, os, tempfile
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[2]
BASE="https://physionet.org/files/bidmc/1.0.0/"
EXPECTED=json.loads((Path(__file__).parent/"SHA256_EXPECTED.json").read_text())
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",type=Path)
    p.add_argument("--verify-only",action="store_true")
    a=p.parse_args(); out=a.destination.resolve()
    if out==ROOT or ROOT in out.parents: p.error("Use a private destination outside the repository")
    if not a.verify_only: out.mkdir(parents=True,exist_ok=True)
    errors=[]
    for name, expected in sorted(EXPECTED.items()):
        dest=out/name
        if dest.is_symlink(): errors.append(name+": symlink rejected"); continue
        if dest.exists():
            if not dest.is_file() or digest(dest)!=expected: errors.append(name+": existing file failed integrity; not overwritten")
            continue
        if a.verify_only: errors.append(name+": missing"); continue
        temp=None
        try:
            with urlopen(BASE+name,timeout=30) as response:
                final=urlparse(response.geturl())
                if final.scheme!="https" or final.hostname!="physionet.org": raise ValueError("unexpected redirect")
                data=response.read(100001)
            if len(data)>100000 or hashlib.sha256(data).hexdigest()!=expected: raise ValueError("size or digest mismatch")
            with tempfile.NamedTemporaryFile(dir=out,delete=False) as f: temp=Path(f.name);f.write(data)
            # Do not overwrite any existing file, even if it appears during download.
            os.link(temp,dest)
        except Exception as exc: errors.append(name+": "+str(exc))
        finally:
            if temp is not None: temp.unlink(missing_ok=True)
    for err in errors: print("FAIL:",err)
    if errors: return 1
    print(f"PASS: {len(EXPECTED)} source files match pinned SHA-256 digests")
    return 0
if __name__=="__main__": raise SystemExit(main())
