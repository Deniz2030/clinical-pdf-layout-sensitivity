"""Retrieve a pinned ICDAR dataset snapshot; no network action in the self-test."""
import argparse, pathlib, re, tarfile, tempfile, zipfile, shutil, os, hashlib
REPO='bsmock/ICDAR-2013-Table-Competition-Corrected'
PIN='bdb9585690d261e568fd86e3db78df5f24fbf3ae'
ARCHIVE_SHA256='fbea3d39d186256c56cca5640c197af458d06e1f73210adb78526b92068c193a'
def safe_target(root,name):
    if '\\' in name: raise ValueError('backslash in archive member')
    n=pathlib.PurePosixPath(name)
    if n.is_absolute() or '..' in n.parts or not n.parts or ':' in n.parts[0]: raise ValueError('unsafe path: '+name)
    root=root.resolve(); p=(root/pathlib.Path(*n.parts)).resolve()
    if p!=root and root not in p.parents: raise ValueError('unsafe target')
    return p
def unpack_zip(path,dest):
    with zipfile.ZipFile(path) as z:
        names=set(); total=0
        for m in z.infolist():
            p=safe_target(dest,m.filename); total+=m.file_size
            if p in names or (m.external_attr>>16)&0o170000==0o120000 or m.flag_bits&1: raise ValueError('unsafe or duplicate member')
            names.add(p)
        if total>4*1024**3: raise ValueError('uncompressed limit exceeded')
        for m in z.infolist():
            p=safe_target(dest,m.filename)
            if m.is_dir():p.mkdir(parents=True,exist_ok=True)
            else:
                p.parent.mkdir(parents=True,exist_ok=True)
                with z.open(m) as a, p.open('xb') as b:shutil.copyfileobj(a,b)
def unpack_tar(path,dest):
    with tarfile.open(path) as t:
        names=set();total=0
        for m in t.getmembers():
            p=safe_target(dest,m.name);total+=m.size
            if p in names or not (m.isfile() or m.isdir()):raise ValueError('unsafe or duplicate member')
            names.add(p)
        if total>4*1024**3:raise ValueError('uncompressed limit exceeded')
        for m in t.getmembers():
            p=safe_target(dest,m.name)
            if m.isdir():p.mkdir(parents=True,exist_ok=True)
            else:
                p.parent.mkdir(parents=True,exist_ok=True)
                with t.extractfile(m) as a,p.open('xb') as b:shutil.copyfileobj(a,b)
def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        d=pathlib.Path(tmp);good=d/'good.zip';bad=d/'bad.zip'
        with zipfile.ZipFile(good,'w') as z:z.writestr('safe/a.txt','fixture')
        with zipfile.ZipFile(bad,'w') as z:z.writestr('../outside.txt','bad')
        unpack_zip(good,d/'good');assert (d/'good/safe/a.txt').read_text()=='fixture'
        try:unpack_zip(bad,d/'bad')
        except ValueError:pass
        else:raise AssertionError('unsafe archive accepted')
        assert not (d/'outside.txt').exists()
    print('PASS: valid fixture; traversal negative control rejected. Network retrieval not tested.')
def main():
    a=argparse.ArgumentParser();a.add_argument('output',nargs='?');a.add_argument('--revision');a.add_argument('--self-test',action='store_true');x=a.parse_args()
    if x.self_test:selftest();return
    if not x.output or not x.revision or not re.fullmatch('[0-9a-fA-F]{40}',x.revision):a.error('output and actual immutable 40-character dataset commit required')
    if x.revision.lower()!=PIN:a.error('use the verified data-bearing revision '+PIN)
    from huggingface_hub import snapshot_download
    dest=pathlib.Path(x.output);dest.mkdir(parents=True,exist_ok=False)
    root=pathlib.Path(snapshot_download(repo_id=REPO,repo_type='dataset',revision=x.revision,local_dir=dest/'snapshot'))
    archives=[p for p in root.rglob('*') if p.is_file() and p.name.endswith(('.zip','.tar','.tgz','.tar.gz'))]
    if len(archives)!=1:raise SystemExit('FAIL: expected one verified data archive')
    for p in archives:
        if hashlib.sha256(p.read_bytes()).hexdigest()!=ARCHIVE_SHA256:raise SystemExit('FAIL: pinned archive checksum mismatch')
        if p.name.endswith(('.zip','.tar','.tgz','.tar.gz')):
            target=p.parent/(p.name+'.unpacked');target.mkdir(exist_ok=False)
            if p.name.endswith('.zip'):unpack_zip(p,target)
            else:unpack_tar(p,target)
    print('Retrieved pinned snapshot:',x.revision,'; inspect partition and annotations against original study before replay.')
if __name__=='__main__':main()
