#!/usr/bin/env python3
"""Writes random programs, builds each with Clang and with Coal's own machine code, and compares what they say. Arguments: how many, seed."""
import pathlib, random, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
many, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 40, int(sys.argv[2]) if len(sys.argv) > 2 else 1
rnd = random.Random(seed)
INTS = ["u8", "u16", "u32", "u64", "i8", "i16", "i32", "i64"]
class Program:
    def __init__(s): s.calcs = []; s.n = 0; s.fixed = 0
    def name(s, p="v"): s.n += 1; return f"{p}{s.n}"
    def const(s, t):
        if t == "f64": return rnd.choice(["0.5", "1.5", "-2.25", "3.0", "1000000.125", "0.1"])
        b = int(t[1:]); v = rnd.choice([0, 1, 2, 3, 7, 10, 100, (1 << (b-1))-1, rnd.getrandbits(b-1)]); return f"-{v}" if t[0] == "i" and v and rnd.random() < .3 else str(v)
    def expr(s, t, env, depth):
        """Something of type t."""
        own = [n for n, k in env.items() if k == t]
        if depth <= 0 or rnd.random() < .12: return rnd.choice(own) if own and rnd.random() < .85 else f"({s.const(t)} -> {t})"
        r = rnd.random()
        if r < .10:
            o = rnd.choice([k for k in INTS if k != t]) if t != "f64" else rnd.choice(["i32", "i64", "u32", "u64", "u8"])
            return f"({s.expr(o, env, depth-1)} -> {t})"
        if r < .15 and t in ("i32", "u64", "u8", "i64", "u16"): return f"({s.expr('f64', env, depth-1)} -> {t})"
        if r < .25: return f"({s.cond(env, depth-1)} ? {s.expr(t, env, depth-1)} ! {s.expr(t, env, depth-1)})"
        if r < .33 and s.calcs:
            ok = [c for c in s.calcs if c[2] == t]
            if ok: c = rnd.choice(ok); return f"(({', '.join(s.expr(k, env, depth-2) for k in c[1])}) -> {c[0]})"
        a, b = s.expr(t, env, depth-1), s.expr(t, env, depth-1)
        if t == "f64": return f"({a} {rnd.choice('+-*/')} {b})"
        op = rnd.choice(["+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>", "+", "-"])
        if op in "/%": b = f"({b} | 1)" if t[0] == "u" else rnd.choice(["3", "7", "10", "100"])
        if op in "/%" and rnd.random() < .5: b = rnd.choice(["2", "3", "5", "7", "10", "16", "60", "127"])
        if op in ("<<", ">>"): b = str(rnd.randrange(int(t[1:]))) if rnd.random() < .6 else f"({b} & {int(t[1:])-1})"
        return f"({a} {op} {b})"
    def cond(s, env, depth):
        if depth > 1 and rnd.random() < .3: return f"({s.cond(env, depth-1)} {rnd.choice(['and', 'or'])} {s.cond(env, depth-1)})"
        t = rnd.choice(INTS + ["f64"]); c = f"{s.expr(t, env, depth-1)} {rnd.choice(['<', '>', '<=', '>=', '==', '!='])} {s.expr(t, env, depth-1)}"
        return f"not ({c})" if rnd.random() < .15 else f"({c})"
    def calc(s):
        name, takes, t = s.name("calc"), [rnd.choice(INTS + ["f64", "f64"]) for _ in range(rnd.choice([2, 3, 4, 6, 11, 13]))], rnd.choice(INTS + ["f64"])
        env = {s.name("a"): k for k in takes}; body = s.block(dict(env), 1, 3, None); r = s.name("r")
        text = f"{name} <- ({', '.join(f'{n}:{k}' for n, k in env.items())}) -> {r}:{t} {{\n{body}    {s.expr(t, env, 3)} -> {r}\n}}\n"
        s.calcs.append((name, takes, t)); return text
    def block(s, env, level, size, place):
        pad = "    " * level; out = ""; env = dict(env); mine = {n: k for n, k in env.items() if n[0] == "v"}
        for _ in range(size):
            r = rnd.random()
            if r < .25 or not mine:
                t = rnd.choice(INTS + ["f64"]); n = s.name(); out += f"{pad}+{n}:{t} = {s.expr(t, env, 2)}\n"; env[n] = mine[n] = t
            elif r < .5: n = rnd.choice(list(mine)); out += f"{pad}{s.expr(mine[n], env, 3)} -> {n}\n"
            elif r < .65: out += f"{pad}? {s.cond(env, 2)} {{\n{s.block(env, level+1, 2, place)}{pad}}} ! {{\n{s.block(env, level+1, 1, place)}{pad}}}\n"
            elif r < .75 and level < 4: i = s.name("n"); out += f"{pad}*{i} : {rnd.randint(1, 9)} {{\n{s.block(dict(env, **{i: 'u64'}), level+1, 3, place)}{pad}}}\n"
            elif place:
                k = rnd.randrange(6)
                if k == 0: out += f"{pad}{s.expr('u32', env, 2)} -> {place}.list[{s.expr('u64', env, 1)} % 16]\n"
                if k == 1: n = s.name(); out += f"{pad}+{n}:u32 = {place}.list[{s.expr('u64', env, 1)} % 16]\n"; env[n] = mine[n] = "u32"
                if k == 2: out += f"{pad}({s.expr('i16', env, 2)}, {s.expr('f64', env, 2)}, {s.expr('u8', env, 2)}) -> {place}.keep\n"
                if k == 3: n = s.name(); out += f"{pad}+{n}:i16 = {place}.last.a\n"; env[n] = mine[n] = "i16"; m = s.name(); out += f"{pad}+{m}:f64 = {place}.last.b\n"; env[m] = mine[m] = "f64"
                if k == 4: n = rnd.choice(list(mine)); out += f'{pad}"{n} \\({n}) \\({s.expr("u32", env, 1)}:hex)\\n" -> {place}.say\n'
                if k == 5: out += f'{pad}? {place}.said == "{n if (n := rnd.choice(list(mine))) else ""} 0" {{ {s.expr("u32", env, 1)} -> {place}.list[3] }}\n'
        return out
    def text(s):
        calcs = "".join(s.calc() for _ in range(4))
        return f"""<- io {{ Out }}
Trio = (a:i16, b:f64, c:u8, name:note[24])
{calcs}
#Place(out) {{
    +items:u32[16] = 3
    +trio:Trio = 0
    +count:u64 = 0
    keep <- (a:i16, b:f64, c:u8) {{
        (a, b, c, "k\\(c)") -> trio
        count + 1 -> count
    }}
    last -> t:Trio {{ trio -> t }}
    said -> t:text {{ trio.name -> t }}
    say <- t:text {{
        ? count < 400 {{ t -> out }}
        count + 1 -> count
    }}
    all -> n:u64 {{
        0 -> n
        *i : 16 {{ n * 31 + items[i] -> n }}
        n * 31 + count -> n
        n ^ (trio.c -> u64) -> n
    }}
    put <- (i:u64, x:u32) {{ x -> items[i] }}
    at <- i:u64 -> x:u32 {{ items[i] -> x }}
}}
#Main(linux) {{
    +out = Out(linux @ 1)
    +p = Place(out)
{s.block({}, 1, 14, 'p').replace('.list[', '.list[')}    "\\(p.all) \\(p.last.b) \\(p.said)\\n" -> out
}}
"""
import re
def tidy(t):
    # p.list[i] is written through the two doors
    out = []
    for l in t.split("\n"):
        m = re.match(r"(\s*(?:\? .* \{ )?)(.*) -> p\.list\[(.*)\]( \})?$", l)
        if m: l = f"{m[1]}({m[3]}, {m[2]}) -> p.put{m[4] or ''}"
        m = re.match(r"(\s*\+\w+:u32 = )p\.list\[(.*)\]$", l)
        if m: l = f"{m[1]}({m[2]}) -> p.at"
        out.append(l)
    return "\n".join(out)
bad = refused = 0
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    for k in range(many):
        text = tidy(Program().text()); f = d/"twin.coal"; f.write_text(text)
        a = subprocess.run([root/"compiler/coal", "build", f, "--own", "-o", d/"own"], capture_output=True, text=True)
        if a.returncode == 1: refused += 1; why = a.stderr; continue
        b = subprocess.run([root/"compiler/coal", "build", f, "--clang", "-o", d/"clang"], capture_output=True, text=True)
        runs = [subprocess.run([d/n], capture_output=True, timeout=20) for n in ("own", "clang")] if not a.returncode and not b.returncode else []
        if not runs or (runs[0].stdout, runs[0].returncode) != (runs[1].stdout, runs[1].returncode):
            bad += 1; p = pathlib.Path(tempfile.gettempdir())/f"twin_{seed}_{k}.coal"; p.write_text(text); print(f"program {k} is not the same: {p}", a.stderr[:300] if a.returncode else "", [r.returncode for r in runs])
    if refused: print(f"{refused} were refused, the last one: {why[:400]}")
print(f"{many - refused} random programs, {bad} say something else than with Clang"); sys.exit(bad > 0 or refused > many // 4)
