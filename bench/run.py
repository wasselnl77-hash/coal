#!/usr/bin/env python3
"""Same job in our language and in C, same LLVM, same machine. Writes RESULTS.md.
Runs are interleaved and pinned to one core; median, fastest and slowest are reported."""
import hashlib, os, pathlib, random, statistics, subprocess, sys, time
here = pathlib.Path(__file__).resolve().parent
work = here / "work"; work.mkdir(exist_ok=True)
runs = int(sys.argv[1]) if len(sys.argv) > 1 else 15
CC = ["clang", "-O3", "-march=native"]

def sh(cmd): subprocess.run(cmd, check=True, cwd=work, stderr=subprocess.PIPE)
def coal(name, src):
    (work / f"{name}.coal").write_text(src); sh([str(here.parent / "compiler/coal"), "build", f"{name}.coal", "-o", f"./{name}"])
def c(name, **files):
    for f, t in files.items(): (work / f"{name}_{f}.c").write_text(t)
    sh(CC + [f"{name}_{f}.c" for f in files] + ["-o", name])

N = 2_000_000
MSG = "this is one small message, 40 bytes long"[:39] + "\\n"
def messages(arrow, queue, end):
    return f'''#Out(file) <- text $queue:{queue} {{ text -> file }}
#Main(linux) {{
    +out = Out(linux @ 1)
    *i : {N} {{ "{MSG}" {arrow} out }}
{end}}}
'''
coal("msg_now", messages("->", 4096, ""))
coal("msg_soon4k", messages("~>", 4096, "    <~ out\n"))
coal("msg_soon64k", messages("~>", 65536, "    <~ out\n"))
c("msg_write", main=f'''#include <unistd.h>
#include <string.h>
int main(void) {{ const char *m = "{MSG}"; for (long i = 0; i < {N}; i++) if (write(1, m, strlen(m)) < 0) return 1; }}
''')
c("msg_stdio", main=f'''#include <stdio.h>
int main(void) {{ for (long i = 0; i < {N}; i++) if (fputs("{MSG}", stdout) < 0) return 1; return fflush(stdout) ? 1 : 0; }}
''')
c("msg_stdio64k", main=f'''#define _GNU_SOURCE
#include <stdio.h>
int main(void) {{ setvbuf(stdout, 0, _IOFBF, 65536); for (long i = 0; i < {N}; i++) if (fwrite_unlocked("{MSG}", 1, 40, stdout) != 40) return 1; return fflush(stdout) ? 1 : 0; }}
''')
c("msg_tuned", main=f'''#include <string.h>
#include <unistd.h>
static char buf[65536]; static size_t used;
static int flush(void) {{ char *p = buf; while (used) {{ ssize_t w = write(1, p, used); if (w <= 0) return 1; p += w; used -= w; }} return 0; }}
static inline int put(const char *m, size_t n) {{ if (n > sizeof buf - used && flush()) return 1; memcpy(buf + used, m, n); used += n; return 0; }}
int main(void) {{ for (long i = 0; i < {N}; i++) if (put("{MSG}", 40)) return 1; return flush(); }}
''')

random.seed(1); SIZE = 65536; ROUNDS = 20000
TEXT = "".join(random.choice("abcdefghijklmnopqrstuvwxyz ") for _ in range(SIZE))
def state(name, coal_step, c_step, tuned_step, rounds):
    head = f'#include <stdint.h>\n#include <stddef.h>\n#include <stdio.h>\nstruct S {{ uint32_t h; uint64_t round; }};\n'
    body = f'void take(struct S *s, const uint8_t *t, size_t n) {{ for (size_t i = 0; i < n; i++) {c_step} s->round++; if (s->round == {rounds}) printf("%u\\n", s->h); }}\n'
    main = f'static const uint8_t text[] = "{TEXT}";\nint main(void) {{ struct S s = {{7, 0}}; for (int i = 0; i < {rounds}; i++) take(&s, text, {SIZE}); }}\n'
    c(f"{name}_c1", main=head + body.replace("void take", "static void take") + main)
    c(f"{name}_c2", main=head + "void take(struct S *s, const uint8_t *t, size_t n);\n" + main, part=head + body)
    tuned = f'static void take(struct S *restrict s, const uint8_t *restrict t, size_t n) {{ uint32_t h = s->h; for (size_t i = 0; i < n; i++) {tuned_step} s->h = h; s->round++; if (s->round == {rounds}) printf("%u\\n", h); }}\n'
    c(f"{name}_tuned", main=head + tuned + main)
    want = subprocess.run([str(work / f"{name}_c1")], capture_output=True, text=True).stdout.strip()
    coal(f"{name}_coal", f'''#Out(file) <- text {{ text -> file }}
#State(out) {{
    +h:u32 = 7
    +round:u64 = 0
    <- text {{
        *b : text {{ {coal_step} }}
        round + 1 -> round
        ? round == {rounds} {{ ? h == {want} {{ "{want}\\n" -> out }} ! {{ "wrong\\n" -> out }} }}
    }}
}}
#Main(linux) {{
    +out = Out(linux @ 1)
    +state = State(out)
    *i : {rounds} {{ "{TEXT}" -> state }}
}}
''')
state("hash", "h * 31 + b -> h", "s->h = s->h * 31 + t[i];", "h = h * 31 + t[i];", 10000)
state("sum", "h + b -> h", "s->h += t[i];", "h += t[i];", 200000)

JOBS = [
    ("2 million small messages to /dev/null", "/dev/null", [("ours, `->`", "msg_now"), ("ours, `~>`, 4 KB queue", "msg_soon4k"), ("ours, `~>`, 64 KB queue", "msg_soon64k"), ("C, write() each", "msg_write"), ("C, stdio (normal)", "msg_stdio"), ("C, stdio, 64 KB, no locks", "msg_stdio64k"), ("C, tuned 64 KB buffer", "msg_tuned")]),
    ("2 million small messages to a file in RAM", "/dev/shm/coal_bench", [("ours, `->`", "msg_now"), ("ours, `~>`, 4 KB queue", "msg_soon4k"), ("ours, `~>`, 64 KB queue", "msg_soon64k"), ("C, write() each", "msg_write"), ("C, stdio (normal)", "msg_stdio"), ("C, stdio, 64 KB, no locks", "msg_stdio64k"), ("C, tuned 64 KB buffer", "msg_tuned")]),
    ("Hashing 655 MB into a place's memory", None, [("ours", "hash_coal"), ("C, one file", "hash_c1"), ("C, two files", "hash_c2"), ("C, tuned", "hash_tuned")]),
    ("Summing 13 GB into a place's memory", None, [("ours", "sum_coal"), ("C, one file", "sum_c1"), ("C, two files", "sum_c2"), ("C, tuned", "sum_tuned")]),
]
core = max(os.sched_getaffinity(0))
def once(exe, out):
    path = out or str(work / "out.txt")
    with open(path, "wb") as f:
        t = time.perf_counter_ns(); subprocess.run([str(work / exe)], stdout=f, check=True); t = time.perf_counter_ns() - t
    h = "" if path == "/dev/null" else hashlib.sha256(open(path, "rb").read()).hexdigest()
    return t / 1e6, h
os.sched_setaffinity(0, {core})
cpu = next(l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
ver = subprocess.run(["clang", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
md = [f"# Benchmarks against C\n\n{cpu}, {ver}, `-O3 -march=native`, {runs} runs each, interleaved, one core. Milliseconds, lower is better.\n"]
for title, out, exes in JOBS:
    times = {e: [] for _, e in exes}; sums = set()
    for _ in range(runs):
        for _, e in exes:
            t, h = once(e, out); times[e].append(t); sums.add(h)
    if len(sums) != 1: sys.exit(f"{title}: the programs disagree on the result")
    md.append(f"\n## {title}\n\n| Version | Median | Fastest | Slowest |\n|---|---|---|---|")
    for label, e in exes:
        v = times[e]; md.append(f"| {label} | {statistics.median(v):.1f} | {min(v):.1f} | {max(v):.1f} |")
if os.path.exists("/dev/shm/coal_bench"): os.remove("/dev/shm/coal_bench")
md.append("\nAll versions of a job produced identical output (checked by SHA-256, except for /dev/null).\n")
(here / "RESULTS.md").write_text("\n".join(md)); print("\n".join(md))
