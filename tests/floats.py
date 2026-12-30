#!/usr/bin/env python3
"""Shows and reads random decimal numbers and compares every digit and every bit with Python."""
import pathlib, random, struct, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
count = int(sys.argv[1]) if len(sys.argv) > 1 else 5000; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1; r = random.Random(seed)
def bits(x): return struct.pack(">d", x).hex().lstrip("0") or "0"
def shortest(x):
    s = repr(x); neg = s.startswith("-"); s = s.lstrip("-")
    if "e" in s: d, e = s.split("e"); e = int(e)
    else: d, e = s, 0
    a, _, b = d.partition("."); digits = a+b; point = len(a)+e; lead = len(digits)-len(digits.lstrip("0")); digits = digits.lstrip("0").rstrip("0"); point -= lead
    if not digits: out = "0"
    elif point > 21 or point < -5: out = digits[0]+("."+digits[1:] if len(digits) > 1 else "")+"e"+str(point-1)
    elif point <= 0: out = "0."+"0"*-point+digits
    elif point >= len(digits): out = digits+"0"*(point-len(digits))
    else: out = digits[:point]+"."+digits[point:]
    return "-"*neg+out
def fixed(x, n):
    s = f"{x:.{n}f}"
    return s[1:] if s.startswith("-") and not s.strip("-0.") else s
def one():
    k = r.randrange(9)
    if k == 0: return repr(struct.unpack(">d", struct.pack(">Q", r.getrandbits(64) & ~(1 << 62) if r.random() < .5 else r.getrandbits(64)))[0])
    if k == 1: return f"{r.randrange(-10**6, 10**6)/100}"
    if k == 2: return "".join(r.choice("0123456789") for _ in range(r.randrange(1, 40)))+"."+"".join(r.choice("0123456789") for _ in range(r.randrange(0, 40)))
    if k == 3: return f"{r.randrange(10**r.randrange(1, 25))}e{r.randrange(-345, 310)}"
    if k == 4: return repr(2.0**r.randrange(-1074, 1023))
    if k == 5:  # exactly between two numbers, where rounding is decided
        from decimal import Decimal, getcontext; getcontext().prec = 1200
        m = r.getrandbits(52) | 1 << 52; e = r.randrange(-1074, 900); return format((Decimal(2*m+1)*(Decimal(2)**(e-1))) if e > 0 else Decimal(2*m+1)/(Decimal(2)**(1-e)), "f" if abs(e) < 200 else "e")
    if k == 6: return repr(r.getrandbits(52)*5e-324)
    if k == 7: return f"{r.randrange(-1000, 1000)}.{r.choice(['5', '25', '125', '05', '005', '0005', '15'])}"
    return repr(r.uniform(-1000, 1000))
want, given = [], []
for _ in range(count):
    t = one()
    try: x = float(t)
    except ValueError: continue
    if x != x or abs(x) == float("inf"): continue
    if len(t) > 1990: continue
    given.append(t); want.append(f"{bits(x)} {shortest(x)} {fixed(x, 0)} {fixed(x, 3)} {fixed(x, 17)}")
with tempfile.TemporaryDirectory() as d:
    f = pathlib.Path(d)/"f.coal"
    f.write_text('''<- io { Out, Lines }
<- float { Reader }

#Main(linux) {
    +out = Out(linux @ 1)
    +in = Lines[2000](linux @ 0)
    +read = Reader()
    * in.next {
        +x = in.line -> read ! {
            "refused\\n" ~> out
            next
        }
        "\\(x.bits:hex) \\(x) \\(x:.0) \\(x:.3) \\(x:.17)\\n" ~> out
    }
    <~ out
}
''')
    subprocess.run([root/"compiler/coal", "build", f, "-o", d+"/f"], check=True, stderr=subprocess.DEVNULL)
    got = subprocess.run([d+"/f"], input="\n".join(given)+"\n", capture_output=True, text=True); lines = got.stdout.split("\n")[:-1]
bad = [(a, b, c) for a, b, c in zip(given, want, lines) if b != c]
for b in bad[:5]: print(f"given {b[0][:90]}\nPython {b[1][:200]}\nCoal   {b[2][:200]}")
if len(lines) != len(given): print("it stopped after", len(lines), got.stderr[-200:]); bad.append(0)
print(f"{len(given)-len(bad)} of {len(given)} decimal numbers are the same as in Python"); sys.exit(bool(bad))
