#!/usr/bin/env python3
"""Random calculations in every number type, compared with what Python gets. Arguments: how many, seed."""
import pathlib, random, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
many, rnd = int(sys.argv[1]) if len(sys.argv) > 1 else 400, random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
def wrap(x, t):
    bits = int(t[1:]); x &= (1 << bits)-1
    return x - (1 << bits) if t[0] == "i" and x >> (bits-1) else x
def cut(a, b): q = abs(a)//abs(b); return q if (a < 0) == (b < 0) else -q
def value(t):
    bits = int(t[1:]); edge = [0, 1, 2, 3, (1 << bits)-1, 1 << (bits-1), (1 << (bits-1))-1, bits-1, bits, bits+1]
    return wrap(rnd.choice(edge) if rnd.random() < .5 else rnd.getrandbits(bits), t)
def make(t, names, depth):
    if depth == 0 or rnd.random() < .15: n = rnd.choice(list(names)); return n, names[n]
    a, x = make(t, names, depth-1); b, y = make(t, names, depth-1); bits = int(t[1:])
    op = rnd.choice(["+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>", "?"])
    if op in "/%" and y == 0: op = "+"
    if op == "?": return f"({a} < {b} ? {a} ! {b})", x if x < y else y
    r = {"+": lambda: x+y, "-": lambda: x-y, "*": lambda: x*y, "/": lambda: cut(x, y), "%": lambda: x-cut(x, y)*y, "&": lambda: x & y,
         "|": lambda: x | y, "^": lambda: x ^ y, "<<": lambda: x << (y % bits), ">>": lambda: x >> (y % bits)}[op]()
    return f"({a} {op} {b})", wrap(r, t)
lines, checks = [], 0
for n in range(many):
    t = rnd.choice(["u8", "u16", "u32", "u64", "i8", "i16", "i32", "i64"]); names = {f"v{k}": value(t) for k in range(4)}
    e, want = make(t, names, rnd.randint(1, 4)); to = rnd.choice(["u8", "u16", "u32", "u64", "i8", "i16", "i32", "i64"])
    # The door keeps the values away from the compiler, so this checks the machine code as well as the folding.
    lines.append(f"#C{n} <- (" + ", ".join(f"{k}:{t}" for k in names) + f") {{\n    +r:{t} = {e}\n    ? r != {want} {{ fail \"{n}\" }}\n    +c = r -> {to}\n    ? c != {wrap(want, to)} {{ fail \"{n} as {to}\" }}\n}}")
    # Half of the values come out of memory, so that they are no secret to one of the two code generators, and one to the other.
    given = [str(v) for v in names.values()]
    if n % 2: lines.append(f"t{n}:{t} = [{', '.join(given)}]"); given = [f"t{n}[{k}]" for k in range(4)]
    lines.append(f'test "{n}: {t} {e} = {want}" {{\n    +c = C{n}()\n    (' + ", ".join(given) + f") -> c\n}}"); checks += 1
with tempfile.TemporaryDirectory() as d:
    f = pathlib.Path(d)/"numbers.coal"; f.write_text("\n".join(lines)+"\n")
    r = subprocess.run([root/"compiler/coal", "test", f], capture_output=True, text=True); good = r.stdout.count("ok   ")
    if good != checks:
        print("\n".join([l for l in r.stdout.splitlines() if not l.startswith("ok ")][:12]), r.stderr[:1500])
        if r.returncode: pathlib.Path(tempfile.gettempdir(), "coal-numbers.coal").write_text(f.read_text())
print(f"{good} of {checks} random calculations are the same as in Python"); sys.exit(good != checks)
