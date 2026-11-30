"""Download the BPI Challenge 2019 XES log from 4TU.ResearchData (CC BY 4.0).
Verifies the MD5 published on the dataset page. Skips if already present."""
import hashlib, sys, urllib.request
from pathlib import Path

URL = "https://data.4tu.nl/file/35ed7122-966a-484e-a0e1-749b64e3366d/864493d1-3a58-47f6-ad6f-27f95f995828"
MD5 = "4eb909242351193a61e1c15b9c3cc814"
OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "BPI_Challenge_2019.xes"

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()

if OUT.exists() and md5(OUT) == MD5:
    print("raw file present and verified"); sys.exit(0)
OUT.parent.mkdir(parents=True, exist_ok=True)
print("downloading ~728 MB ...")
req = urllib.request.Request(URL, headers={"User-Agent": "p2p-controls-audit/0.1"})
with urllib.request.urlopen(req) as r, open(OUT, "wb") as f:
    while chunk := r.read(1 << 20):
        f.write(chunk)
got = md5(OUT)
if got != MD5:
    sys.exit(f"MD5 mismatch: {got}")
print("ok", OUT)
