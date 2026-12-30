#!/usr/bin/env python3
"""Damages real programs at random. The compiler has to accept them or say what is wrong at a real
place in the file; it must never crash, hang, or hand broken code to LLVM. Arguments: rounds, seed."""
import pathlib, random, re, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
rounds, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1500, int(sys.argv[2]) if len(sys.argv) > 2 else 1
rnd = random.Random(seed)
files = [f for d in ("examples", "examples/small-os", "lib", "os", "programs", "tests") for f in sorted((root/d).glob("*.coal"))]
WORDS = re.compile(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)\'|//[^\n]*|\w+|\.\.|\?\?|!!|->|~>|<~|<-|=>|==|!=|<=|>=|<<|>>|\s+|.')
pool = ["leave", "next", "done", "fail", "\"x\"", "0", "1", "-1", "256", "18446744073709551615", "i32", "u8", "text", "true", "->", "~>", "<~", "=>", "!", "?", "*", "+", "-", "{", "}", "(", ")", "[", "]", "..", ".", "$stack:8", "self", "\n"]
bad = accepted = built = 0
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    for f in files: (d/f.name).write_text(f.read_text())
    for n in range(rounds):
        f = rnd.choice(files); whole = f.read_text()
        if "#Main" not in whole and "#Kernel" not in whole:
            # Tests become places, so that everything in them is compiled as well.
            count = iter(range(1000)); whole = re.sub(r'(?m)^test "[^"]*" \{', lambda _: f"#Test{next(count)}(linux) <- go:u8 {{", whole) + "\n#Main(linux) { }\n"
        src = WORDS.findall(whole)
        for _ in range(rnd.choice((1, 1, 1, 2, 4))):
            i = rnd.randrange(len(src)); how = rnd.randrange(5)
            if how == 0: del src[i]
            elif how == 1: src.insert(i, src[rnd.randrange(len(src))])
            elif how == 2: src[i] = rnd.choice(pool)
            elif how == 3: j = rnd.randrange(len(src)); src[i], src[j] = src[j], src[i]
            else: src[i] = src[rnd.randrange(len(src))]
        text = "".join(src); p = d/f"fuzz_{f.name}"; p.write_text(text)
        verb = "ir"
        try: r = subprocess.run([root/"compiler/coal", verb, p], capture_output=True, text=True, timeout=20, errors="replace")
        except subprocess.TimeoutExpired: print(f"round {n}: hangs on {f.name}"); (root/f"tests/found_{seed}_{n}.coal").write_text(text); bad += 1; continue
        if r.returncode == 0:
            accepted += 1
            (d/"x.ll").write_text(r.stdout)
            c = subprocess.run(["clang", "-O1", "-Wno-override-module", "-c", d/"x.ll", "-o", d/"x.o"], capture_output=True, text=True)
            built += 1
            own = subprocess.run([root/"compiler/coal", "build", p, "--own", "-o", d/"x.own"], capture_output=True, text=True, timeout=60, errors="replace")
            if own.returncode and "bytes of stack" not in own.stderr and "wants more than" not in own.stderr: print(f"round {n}: no machine code for {f.name}: {own.returncode} {own.stderr[:300]}"); (root/f"tests/found_{seed}_{n}.coal").write_text(text); bad += 1
            if c.returncode: print(f"round {n}: broken code from {f.name}: {c.stderr[:300]}"); (root/f"tests/found_{seed}_{n}.coal").write_text(text); bad += 1
        elif r.returncode not in (0, 1) or (r.returncode == 1 and not re.search(r"\.coal:\d+:\d+: ", r.stderr)):
            print(f"round {n}: crash on {f.name}: {r.returncode} {r.stderr[:400]}"); (root/f"tests/found_{seed}_{n}.coal").write_text(text); bad += 1
print(f"{rounds} damaged programs, {accepted} still fine and compiled, {bad} problems"); sys.exit(bad != 0)
