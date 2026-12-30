#!/usr/bin/env python3
"""Compares lib/math.coal with Python's own functions, in steps between two neighbouring numbers."""
import math as m, pathlib, random, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent; count = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
names = {"exp": (m.exp, lambda: r.uniform(-740, 709)), "ln": (m.log, lambda: 10**r.uniform(-320, 308)), "log10": (m.log10, lambda: 10**r.uniform(-300, 300)), "sin": (m.sin, lambda: r.choice([r.uniform(-10, 10), r.uniform(-1.6e6, 1.6e6), r.randrange(1000)*m.pi/2])),
         "cos": (m.cos, lambda: r.choice([r.uniform(-10, 10), r.uniform(-1.6e6, 1.6e6), r.randrange(1000)*m.pi/2])), "tan": (m.tan, lambda: r.uniform(-100, 100)), "atan": (m.atan, lambda: r.uniform(-1, 1)*10**r.uniform(-5, 20)), "down": (lambda x: float(m.floor(x)), lambda: r.uniform(-1e3, 1e3)), "up": (lambda x: float(m.ceil(x)), lambda: r.uniform(-1e3, 1e3)),
         "pow": (lambda x: x**7.3, lambda: 10**r.uniform(-30, 30))}
allowed = {"exp": 1, "ln": 1, "log10": 3, "sin": 1, "cos": 1, "tan": 3, "atan": 1, "down": 0, "up": 0, "pow": 60}
body = "".join(f'        ? kind == "{n}" {{ "\\({"(x, 7.3)" if n == "pow" else "x"} -> {n})\\n" ~> out }}\n' for n in names)
src = f'''<- io {{ Out, Lines }}
<- float {{ Reader }}
<- text {{ word, after_word }}
<- math {{ {", ".join(names)} }}

#Main(linux) {{
    +out = Out(linux @ 1)
    +in = Lines[200](linux @ 0)
    +read = Reader()
    * in.next {{
        +kind = in.line -> word
        +x = in.line -> after_word -> read
{body}    }}
    <~ out
}}
'''
with tempfile.TemporaryDirectory() as d:
    f = pathlib.Path(d)/"m.coal"; f.write_text(src); subprocess.run([root/"compiler/coal", "build", f, "-o", d+"/m"], check=True, stderr=subprocess.DEVNULL)
    asks = [(n, names[n][1]()) for n in names for _ in range(count)]
    out = subprocess.run([d+"/m"], input="".join(f"{n} {x!r}\n" for n, x in asks), capture_output=True, text=True); got = out.stdout.split()
if len(got) != len(asks): print("it stopped", out.stderr[-300:]); sys.exit(1)
bad = 0
for n in names:
    worst = (0, 0)
    for (k, x), g in zip(asks, got):
        if k == n: want = names[n][0](x); worst = max(worst, (abs(float(g)-want)/m.ulp(want) if want else abs(float(g))/5e-324, x))
    if worst[0] > allowed[n]: bad = 1
    if worst[0] > allowed[n] or "-v" in sys.argv: print(f"{n}: at most {worst[0]:.0f} steps away, at {worst[1]!r}")
print(f"{len(asks)} results of the math module "+("are NOT all" if bad else "are")+" as close to Python's as promised"); sys.exit(bad)
