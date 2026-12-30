#!/usr/bin/env python3
"""Feeds random and damaged JSON to programs/json.coal: it has to accept what Python accepts, and mean the same."""
import json, pathlib, random, re, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent; count = int(sys.argv[1]) if len(sys.argv) > 1 else 1000; r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
def word(): return "".join(r.choice(['a', 'b', '"', '\\', '\n', '\t', 'ä', '€', '🔥', '/', '\x01', ' ', '{', ']', ',']) for _ in range(r.randrange(8)))
def value(d=0):
    k = r.randrange(8 if d < 6 else 6)
    if k == 0: return r.choice([True, False, None])
    if k == 1: return r.randrange(-10**r.randrange(1, 19), 10**r.randrange(1, 19))
    if k == 2: return r.uniform(-1, 1)*10**r.randrange(-300, 300)
    if k < 6: return word()
    if k == 6: return [value(d+1) for _ in range(r.randrange(5))]
    return {word(): value(d+1) for _ in range(r.randrange(5))}
def no(x): raise ValueError(x)
def strict(t):
    x = json.loads(t, parse_constant=no, object_pairs_hook=lambda p: ("object", p))
    def halves(v):
        if isinstance(v, str): v.encode("utf-8")
        elif isinstance(v, (list, tuple)): [halves(i) for i in v]
    halves(x); return x
bad = 0
with tempfile.TemporaryDirectory() as d:
    subprocess.run([root/"compiler/coal", "build", root/"programs/json.coal", "-o", d+"/json"], check=True, stderr=subprocess.DEVNULL)
    for i in range(count):
        t = json.dumps(value(), ensure_ascii=r.random() < .5, indent=r.choice([None, 1])); raw = t.encode()
        if i % 2:
            b = bytearray(raw)
            for _ in range(r.randrange(1, 4)):
                at = r.randrange(len(b)+1); what = r.choice([b"", b"\"", b",", b"]", b"}", b"[", b"{", b":", b"\\", b"0", b"-", b".", b"e", b" ", b"\n", b"u", b"true"])
                b[at:at+r.randrange(3)] = what
            raw = bytes(b)
        try: want = ("yes", strict(raw.decode()))
        except UnicodeDecodeError: continue
        except (ValueError, UnicodeEncodeError): want = ("no", None)
        p = subprocess.run([d+"/json"], input=raw, capture_output=True)
        try: got = ("yes", strict(p.stdout.decode())) if p.returncode == 0 else ("no", None) if p.returncode == 1 else ("crash", p.returncode)
        except Exception as e: got = ("nonsense", str(e))
        if got != want:
            bad += 1
            if bad < 5: print("given", raw[:300], "\nPython", str(want)[:200], "\nCoal  ", str(got)[:200], p.stderr[:200])
print(f"{count-bad} of {count} documents are understood like in Python"); sys.exit(bool(bad))
