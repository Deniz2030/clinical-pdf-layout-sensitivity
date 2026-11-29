"""Decode BIDMC numerics records (WFDB format 16) into physical values."""
import re, numpy as np
def read(rec, folder):
    hea = open(f"{folder}/bidmc{rec:02d}n.hea").read().splitlines()
    name, nsig, fs, n = hea[0].split()[:4]; nsig, n = int(nsig), int(n)
    sig = []
    for ln in hea[1:1 + nsig]:
        p = ln.split(); m = re.match(r"([\d.]+)\((-?\d+)\)/(\S+)", p[2])
        sig.append(dict(name=p[-1].rstrip(","), gain=float(m.group(1)), base=int(m.group(2)), unit=m.group(3),
                        init=int(p[5]), checksum=int(p[6])))
    info = dict(re.findall(r"<(\w+)>: (\S+)", hea[-1]))
    d = np.fromfile(f"{folder}/bidmc{rec:02d}n.dat", dtype="<i2").reshape(-1, nsig)
    assert d.shape[0] == n
    out = {}
    for i, s in enumerate(sig):
        cs = int(np.int16(d[:, i].astype(np.int64).sum() & 0xFFFF)) if True else 0
        s["checksum_ok"] = (np.int64(d[:, i].astype(np.int64).sum()).astype(np.int16) == np.int16(s["checksum"]))
        s["init_ok"] = int(d[0, i]) == s["init"]
        v = (d[:, i].astype(float) - s["base"]) / s["gain"]; v[d[:, i] == -32768] = np.nan
        out[s["name"]] = v
    return dict(rec=rec, age=info.get("age"), sex=info.get("sex"), location=info.get("location"),
                source=info.get("source"), sig=sig, data=out, n=n)
if __name__ == "__main__":
    import sys
    for r in range(1, 11):
        x = read(r, sys.argv[1]); row = [f"{r:02d}", x["age"], x["sex"], x["source"].split("/")[-2]]
        for k, v in x["data"].items():
            s = next(q for q in x["sig"] if q["name"] == k)
            frac = np.nanmax(np.abs(v - np.round(v)))
            row.append(f"{k}:{np.nanmin(v):.0f}-{np.nanmax(v):.0f} m{np.nanmean(v):.1f} nan{int(np.isnan(v).sum())} fr{frac:.3f} {'ok' if s['checksum_ok'] and s['init_ok'] else 'BAD'}")
        print(" | ".join(row))
