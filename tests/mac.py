"""Builds programs for a Mac and runs them on tests/mac.c, which behaves like its kernel: python3 tests/mac.py COAL"""
import os, struct, subprocess, sys, tempfile

coal = os.path.abspath(sys.argv[1])
here = os.path.dirname(os.path.abspath(__file__))
t = tempfile.mkdtemp()
subprocess.run(["clang", "-O1", "-w", f"{here}/mac.c", "-o", f"{t}/mac"], check=True)


def go(source, *argv, feed=b"", flag="--mac", **env):
    b = subprocess.run([coal, "build", f"{here}/../{source}", *([flag] if flag else []), "-o", f"{t}/p"], capture_output=True, text=True)
    if b.returncode: return b.returncode, b"", b.stderr.encode()
    r = subprocess.run([f"{t}/mac", f"{t}/p", *argv], input=feed, capture_output=True, timeout=60, env={**os.environ, **env})
    return r.returncode, r.stdout, r.stderr


def must(got, code, out, err=b""):
    if got[0] != code or got[1] != out or err not in got[2]:
        print("FAIL Mac:", got, "expected", (code, out, err)); sys.exit(1)


must(go("examples/mac.coal", flag=None), 0, b"This is task 515 with thread 775 on host 1035\n100: message 0\n101: message 1\n102: message 2\nand nothing more\nslept well: true\n")
must(go("tests/mac_all.coal", "x", "y z", feed=b"a\nb", COAL="yes"), 7, b"200000 199999\n" * 3 + b"2 y z yes\ntrue true\n<a>\n<b>\n")
must(go("tests/values.coal"), 0, open(f"{here}/values.txt", "rb").read())
must(go("programs/calc.coal", "0.1+0.2"), 0, b"0.3\n")
data = os.urandom(300_000)
open(f"{t}/a", "wb").write(data)
must(go("examples/copy.coal", f"{t}/a", f"{t}/b"), 0, b""); assert open(f"{t}/b", "rb").read() == data
must(go("examples/copy.coal", f"{t}/nothing", f"{t}/b"), 1, b"", b"there is no such file")
must(go("examples/window.coal"), 1, b"", b"this asks Linux itself, and a Mac has another kernel")
# LLVM reads the file as well and finds nothing wrong
for objdump in ("llvm-objdump", "/usr/lib/llvm-19/bin/llvm-objdump"):
    try: r = subprocess.run([objdump, "--macho", "--private-headers", "-d", f"{t}/p"], capture_output=True, text=True)
    except FileNotFoundError: continue
    assert r.returncode == 0 and "LC_UNIXTHREAD" in r.stdout and "malformed" not in r.stderr, r.stderr
    break
print("ok   programs for a Mac, on something that behaves like its kernel")
subprocess.run(["rm", "-r", t])
