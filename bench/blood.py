#!/usr/bin/env python3
"""The same programs in Coal and in Blood (0.0.26, release build). Writes BLOOD.md.
Uses the programs of run.py's `work` folder for Coal, so run that one first. Argument: runs."""
import hashlib, os, pathlib, random, re, resource, shutil, statistics, subprocess, sys, tempfile, time
here = pathlib.Path(__file__).resolve().parent; work = here / "work"
runs = int(sys.argv[1]) if len(sys.argv) > 1 else 15
coal_bin = str(here.parent / "compiler/coal")
def sh(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode: sys.exit(" ".join(cmd) + "\n" + r.stdout + r.stderr)
def blood(name, src):
    d = work / f"blood_{name}"; d.mkdir(exist_ok=True)
    (d / "package.blood").write_text(f'Package {{\n    name: "{name}"\n    version: "0.1.0"\n    entry: "{name}.main"\n}}\n')
    (d / "main.blood").write_text(f"namespace {name}\n\n" + src)
    sh(["blood", "build", f"{name}.main", "-o", f"../{name}"], d)
def coal(name, src): (work / f"{name}.coal").write_text(src); sh([coal_bin, "build", f"{name}.coal", "-o", f"./{name}"], work)

N = 2_000_000; MSG = "this is one small message, 40 bytes lon\\n"
IO = "needs { std.sys.Stdio } fails { std.sys.IoError }"
HELLO_COAL = '#Out(file) <- text { text -> file }\n#Main(linux) {\n    +out = Out(linux @ 1)\n    "hello\\n" -> out\n}\n'
HELLO_BLOOD = f'pub fn main() -> u8 {IO} {{\n    std.sys.Stdio.write_out("hello\\n")?\n    0\n}}\n'
coal("hello_coal", HELLO_COAL); blood("hello_blood", HELLO_BLOOD)
blood("msg_blood_now", f'pub fn main() -> u8 {IO} {{\n    for _ in 0u64..{N}u64 {{ std.sys.Stdio.write_out("{MSG}")? }}\n    0\n}}\n')
blood("msg_blood_buf", f'pub fn main() -> u8 {IO} {{\n    let w = std.io.StdoutWriter.new()\n    for _ in 0u64..{N}u64 {{ w.write_str("{MSG}")? }}\n    w.finish()?\n    0\n}}\n')
random.seed(1); SIZE = 65536
TEXT = "".join(random.choice("abcdefghijklmnopqrstuvwxyz ") for _ in range(SIZE))
def state(name, step, rounds, wrap):
    blood(name, f'''priv const TEXT: str = "{TEXT}"
priv struct State {{ h: u32, round: u64 }}
{"@overflow(wrap)" if wrap else ""}
priv fn State.take(mut s: State, t: [u8]) {{
    for b in t {{ {step} }}
    s.round += 1
}}
pub fn main() -> u8 {IO} {{
    let s = State {{ h: 7, round: 0 }}
    for _ in 0u64..{rounds}u64 {{ s.take(TEXT) }}
    std.sys.Stdio.write_out("${{s.h}}\\n")?
    0
}}
''')
state("hash_blood", "s.h = s.h * 31 + b.to_u32()", 10000, True)
state("sum_blood", "s.h += b.to_u32()", 200000, True)
# The default: every step is checked. A smaller sum, because the big one would stop with an overflow.
state("sum_blood_checked", "s.h += b.to_u32()", 500, False)
state("sum_blood_small", "s.h += b.to_u32()", 500, True)
want = subprocess.run([str(work/"sum_blood_small")], capture_output=True, text=True).stdout.strip()
coal("sum_coal_small", f'''#Out(file) <- text {{ text -> file }}
#State(out) {{
    +h:u32 = 7
    +round:u64 = 0
    <- text {{
        *b : text {{ h + b -> h }}
        round + 1 -> round
        ? round == 500 {{ ? h == {want} {{ "{want}\\n" -> out }} ! {{ "wrong\\n" -> out }} }}
    }}
}}
#Main(linux) {{
    +out = Out(linux @ 1)
    +state = State(out)
    *i : 500 {{ "{TEXT}" -> state }}
}}
''')
# Reaching an array through a changing index, checked in both.
coal("sieve_coal", '''#Out(file) <- text { text -> file }
#Main(linux) {
    +out = Out(linux @ 1)
    +hits:u32[4096] = 0
    +x:u32 = 1
    *i : 200000000 {
        x * 1664525 + 1013904223 -> x
        hits[x >> 20] + 1 -> hits[x >> 20]
    }
    ? hits[7] > 40000 { "ok\\n" -> out }
}
''')
blood("sieve_blood", f'''@overflow(wrap)
pub fn main() -> u8 {IO} {{
    let hits: [u32; 4096] = [0; 4096]
    let x: u32 = 1
    for _ in 0u64..200000000u64 {{
        x = x * 1664525 + 1013904223
        let at = (x >> 20).to_u64()
        hits[at] = hits[at] + 1
    }}
    if hits[7] > 40000 {{ std.sys.Stdio.write_out("ok\\n")? }}
    0
}}
''')
JOBS = [("2 million messages to a file in RAM, sent one by one", "/dev/shm/coal_vs", [("Coal `->`", "msg_now"), ("Blood `write_out`", "msg_blood_now")]),
 ("2 million messages to a file in RAM, bundled, 64 KB", "/dev/shm/coal_vs", [("Coal `~>`", "msg_soon64k"), ("Blood `StdoutWriter`", "msg_blood_buf")]),
 ("2 million messages to /dev/null, bundled, 64 KB", "/dev/null", [("Coal `~>`", "msg_soon64k"), ("Blood `StdoutWriter`", "msg_blood_buf")]),
 ("Hashing 655 MB", None, [("Coal", "hash_coal"), ("Blood, wrapping", "hash_blood")]),
 ("Summing 13 GB", None, [("Coal", "sum_coal"), ("Blood, wrapping", "sum_blood")]),
 ("Summing 33 MB, Blood with its default overflow check", None, [("Coal", "sum_coal_small"), ("Blood, wrapping", "sum_blood_small"), ("Blood, checked", "sum_blood_checked")]),
 ("200 million counts in an array, index checked in both", None, [("Coal", "sieve_coal"), ("Blood, wrapping", "sieve_blood")])]
os.sched_setaffinity(0, {max(os.sched_getaffinity(0))})
def once(exe, path):
    with open(path, "wb") as f:
        t = time.perf_counter_ns(); p = subprocess.Popen([str(work/exe)], stdout=f); _, st, ru = os.wait4(p.pid, 0); t = time.perf_counter_ns() - t
    p.returncode = 0
    if st: sys.exit(f"{exe} failed: {st}")
    return t/1e6, ru.ru_maxrss, "" if path == "/dev/null" else hashlib.sha256(open(path, "rb").read()).hexdigest()
def med(v): return statistics.median(v)
md = [f"# Coal against Blood\n\nBlood 0.0.26 release build, {runs} runs each, interleaved, one core. Milliseconds, lower is better.\n"]
for title, out, exes in JOBS:
    T = {e: [] for _, e in exes}; same = set()
    for _ in range(runs):
        for _, e in exes: t, m, h = once(e, out or str(work/"out.txt")); T[e].append(t); same.add(h)
    if len(same) != 1: sys.exit(title + ": the programs disagree")
    md.append(f"\n## {title}\n\n| Version | Median | Fastest | Slowest |\n|---|---|---|---|")
    md += [f"| {l} | {med(T[e]):.2f} | {min(T[e]):.2f} | {max(T[e]):.2f} |" for l, e in exes]
H = {"hello_coal": [], "hello_blood": []}
def memory(exe):
    """Peak memory (VmHWM) of a program that is stopped in its write, because the pipe is already full."""
    r, w = os.pipe(); os.set_blocking(w, False)
    try:
        while True: os.write(w, b"x" * 4096)
    except BlockingIOError: pass
    try:
        while True: os.write(w, b"x")
    except BlockingIOError: pass
    os.set_blocking(w, True); p = subprocess.Popen([str(work/exe)], stdout=w)
    for _ in range(200):
        time.sleep(0.01)
        if open(f"/proc/{p.pid}/stat").read().rsplit(")", 1)[1].split()[0] == "S": break
    st = open(f"/proc/{p.pid}/status").read(); sm = open(f"/proc/{p.pid}/smaps_rollup").read()
    p.kill(); p.wait(); os.close(r); os.close(w)
    own = sum(int(x) for x in re.findall(r"Private_(?:Clean|Dirty):\s+(\d+)", sm))
    return int(re.search(r"VmHWM:\s+(\d+)", st)[1]), own
for _ in range(500):
    for e in H: H[e].append(once(e, "/dev/null")[0])
M = {e: memory(e) for e in H}
os.sched_setaffinity(0, set(range(os.cpu_count())))
def building(cmd, cwd, touch, src):
    v = []
    for i in range(7):
        touch.write_text(src.replace("hello\\n", f"hello {i}\\n")); t = time.perf_counter(); sh(cmd, cwd); v.append((time.perf_counter()-t)*1000)
    touch.write_text(src); return med(v)
bc = building([coal_bin, "build", "hello_coal.coal", "-o", "./tmp_coal"], work, work/"hello_coal.coal", HELLO_COAL)
bb = building(["blood", "build", "hello_blood.main", "-o", "../tmp_blood"], work/"blood_hello_blood", work/"blood_hello_blood/main.blood", "namespace hello_blood\n\n"+HELLO_BLOOD)
def stripped(e):
    with tempfile.TemporaryDirectory() as d: shutil.copy(work/e, d+"/x"); subprocess.run(["strip", d+"/x"], check=True); return os.path.getsize(d+"/x")
md.append("\n## Hello\n\n| | Coal | Blood |\n|---|---|---|")
md.append(f"| start to end, median of 500 (ms) | {med(H['hello_coal']):.2f} | {med(H['hello_blood']):.2f} |")
md.append(f"| peak memory (KB) | {M['hello_coal'][0]} | {M['hello_blood'][0]} |")
md.append(f"| of that not shared with other programs (KB) | {M['hello_coal'][1]} | {M['hello_blood'][1]} |")
md.append(f"| file (bytes) | {os.path.getsize(work/'hello_coal')} | {os.path.getsize(work/'hello_blood')} |")
md.append(f"| file, stripped (bytes) | {stripped('hello_coal')} | {stripped('hello_blood')} |")
md.append(f"| build after a change, median of 7 (ms) | {bc:.0f} | {bb:.0f} |")
if os.path.exists("/dev/shm/coal_vs"): os.remove("/dev/shm/coal_vs")
(here/"BLOOD.md").write_text("\n".join(md)+"\n"); print("\n".join(md))
