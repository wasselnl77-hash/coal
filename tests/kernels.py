"""What a kernel can do: memory that grows, decimal numbers and several cores. python3 tests/kernels.py COAL"""
import os, shutil, subprocess, sys, tempfile

coal = os.path.abspath(sys.argv[1])
here = os.path.dirname(os.path.abspath(__file__))
t = tempfile.mkdtemp()


def build(what, source, out):
    r = subprocess.run([coal, what, source, "-o", f"{t}/{out}"], capture_output=True, text=True)
    if r.returncode: fail(f"{source} does not build", r.stderr)


def fail(what, out=""):
    print("FAIL kernels:", what); print(out); sys.exit(1)


def boot(*args, until=("that is all", "stopped", ".coal:")):
    a = ["timeout", "60", "qemu-system-x86_64", "-m", "256", "-display", "none", "-serial", "stdio", "-monitor", "none", "-no-reboot", "-net", "none", *args]
    p = subprocess.Popen(a, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    out = b""
    while not any(u.encode() in out for u in until):
        c = os.read(p.stdout.fileno(), 65536)
        if not c: break
        out += c
    # Everything is told letter by letter
    while not out.endswith(b"\n"):
        c = os.read(p.stdout.fileno(), 65536)
        if not c: break
        out += c
    p.terminate(); p.wait()
    return out.decode("latin-1").replace("\r", "")


grown = """333328333350000 100000
81 0 0
3 there is not that much memory
200000
5000 4999
bad 0
hello 7 -0.5 true false
3.1416 0.500000 1.4142135623730951 7.485470860550343 -7 2147483647
that is all
"""
build("build", f"{here}/grown.coal", "grown.elf")
got = boot("-machine", "q35,accel=kvm:tcg", "-kernel", f"{t}/grown.elf")
if got != grown: fail("growing memory and decimal numbers", got)


def cores(n, *args):
    got = boot("-smp", str(n), *args)
    want = [f"cores {n}", "one core 17990 three 17990"] + (["failed told bad by 1"] if n == 4 else []) + ["3053 200033", "wrong 0", "that is all"]
    if [l for l in got.splitlines() if l and "\x1b" not in l][-len(want):] != want: fail(f"{n} cores with {' '.join(args)}", got)


build("build", f"{here}/cores.coal", "cores.elf")
build("image", f"{here}/cores.coal", "cores.img")
for n in 1, 2, 4:
    cores(n, "-machine", "q35,accel=kvm:tcg", "-kernel", f"{t}/cores.elf")
cores(4, "-machine", "q35,accel=tcg", "-kernel", f"{t}/cores.elf")
cores(4, "-machine", "pc,accel=kvm:tcg", "-drive", f"format=raw,file={t}/cores.img")
# A kernel that wants a screen also starts with UEFI, where the list of cores is somewhere else
source = open(f"{here}/cores.coal").read().replace("<- dev { Serial }\n", "<- dev { Serial }\n<- ram { Info }\n").replace("#Kernel(machine) $heap:8000000 {\n", "#Kernel(machine) $heap:8000000 {\n    +info = Info(machine @ machine.info)\n    ? info.width == 0 { !! }\n")
open(f"{t}/wide.coal", "w").write(source)
build("image", f"{t}/wide.coal", "wide.img")
if os.path.exists("/usr/share/OVMF/OVMF_CODE_4M.fd"):
    shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.fd", f"{t}/vars.fd")
    cores(4, "-machine", "q35,accel=kvm:tcg", "-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd", "-drive", f"if=pflash,format=raw,file={t}/vars.fd", "-drive", f"format=raw,file={t}/wide.img")

# When one core stops, all do, and only the first one says why
open(f"{t}/bad.coal", "w").write("""<- dev { Serial }
#Bad(who:u64) $core {
    +list:u64[3] = 0
    <- n:u64 { *i : 1000000000 { ? i == 50000000 * (who + 1) { n -> list[n] } } }
}
#Kernel(machine) $heap:1000000 {
    +out = Serial(machine @ 0x3F8)
    +a = Bad(0)
    +b = Bad(1)
    9 ~> a ! { }
    8 ~> b ! { }
    * machine.clock.ms < 20000 { }
    "that is all\\n" -> out
    <~ a ! { }
    <~ b ! { }
}
""")
build("build", f"{t}/bad.coal", "bad.elf")
got = boot("-machine", "q35,accel=kvm:tcg", "-smp", "4", "-kernel", f"{t}/bad.elf")
if not got.endswith("bad.coal:4: this reaches past the end\n") or got.count("past the end") != 1: fail("stopping all cores", got)


def refused(text, why):
    open(f"{t}/no.coal", "w").write(text)
    r = subprocess.run([coal, "check", f"{t}/no.coal"], capture_output=True, text=True)
    if why not in r.stderr + r.stdout: fail(f"this should be refused: {why}", r.stderr + r.stdout)


refused("#Kernel(machine) { +a:u8[..]\n !! }", "#Kernel(machine) $heap:1000000 { }")
refused("#W $core { <- n:u64 { } }\n#Kernel(machine) { +w = W()\n !! }", "#Kernel(machine) $heap:1000000 { }")
refused("#W(machine) $core { <- n:u64 { +x = machine.enter } }\n#Kernel(machine) $heap:900000 { +w = W(machine)\n 1 ~> w ! { }\n <~ w ! { }\n !! }", "only the kernel's own core")
refused("#W { +a:u8[..]\n <- $heap:5 { } }\n#Kernel(machine) $heap:900000 { }", "only $heap:0")
print("ok   a kernel with growing memory, decimal numbers and up to 4 cores")
