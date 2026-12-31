"""Starts examples/drivers.coal with disks Coal did not make: python3 tests/drivers.py COAL"""
import hashlib, os, struct, subprocess, sys, tempfile, zlib

coal = os.path.abspath(sys.argv[1])
here = os.path.dirname(os.path.abspath(__file__))
t = tempfile.mkdtemp()


def build(name, source, *more):
    subprocess.run([coal, *more, source, "-o", f"{t}/{name}"], check=True, stderr=subprocess.DEVNULL)


def files(text):
    os.makedirs(f"{t}/files/music", exist_ok=True)
    open(f"{t}/files/hello.txt", "w").write(text)
    open(f"{t}/files/a rather long name.txt", "w").write("x" * 5000)
    subprocess.run([coal, "image", f"{here}/../examples/drivers.coal", "--with", f"{t}/files", "-o", f"{t}/made.img"], check=True, stderr=subprocess.DEVNULL)
    part = bytearray(open(f"{t}/made.img", "rb").read()[2048 * 512:])
    for k in (0, 6): part[k * 512 + 3:k * 512 + 11] = b"MSWIN4.1"  # Somebody else made it
    return bytes(part)


def old_table(part, at):
    mbr = bytearray(512)
    # The first line is empty, the second is a Linux part further back, the third is ours
    mbr[446 + 16:446 + 32] = struct.pack("<BBBBBBBBII", 0, 0, 0, 0, 0x83, 0, 0, 0, 64, 100)
    mbr[446 + 32:446 + 48] = struct.pack("<BBBBBBBBII", 0, 0, 0, 0, 0x0C, 0, 0, 0, at, len(part) // 512)
    mbr[510:] = b"\x55\xAA"
    return bytes(mbr) + bytes((at - 1) * 512) + part


def gpt(part, at):
    total = at + len(part) // 512 + 34
    mbr = bytearray(512)
    mbr[446:462] = struct.pack("<BBBBBBBBII", 0, 0, 2, 0, 0xEE, 255, 255, 255, 1, total - 1)
    mbr[510:] = b"\x55\xAA"
    line = lambda a, b: b"K" * 16 + os.urandom(16) + struct.pack("<QQQ", a, b, 0) + bytes(72)
    lines = (line(40, 100) + line(at, at + len(part) // 512 - 1)).ljust(128 * 128, b"\0")
    head = struct.pack("<8sIIIIQQQQ16sQIII", b"EFI PART", 0x10000, 92, 0, 0, 1, total - 1, 34, total - 34, os.urandom(16), 2, 128, 128, zlib.crc32(lines))
    return bytes(mbr) + head.ljust(512, b"\0") + lines + bytes((at - 34) * 512) + part + bytes(34 * 512)


def boot(kernel, disks, wait=9, net=True):
    a = ["timeout", str(wait), "qemu-system-x86_64", "-machine", "q35,accel=kvm:tcg", "-m", "64", "-display", "none", "-serial", "stdio", "-monitor", "none", "-no-reboot", "-kernel", f"{t}/{kernel}", "-device", "qemu-xhci,id=x"]
    for i, (kind, path) in enumerate(disks):
        a += ["-drive", f"id=d{i},if=none,format=raw,file={path}", "-device", {"sata": f"ide-hd,drive=d{i},bus=ide.{i}", "nvme": f"nvme,drive=d{i},serial=x{i}", "usb": f"usb-storage,bus=x.0,drive=d{i}"}[kind]]
    a += ["-nic", "user,model=e1000"] if net else ["-net", "none"]
    p = subprocess.Popen(a, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out = b""
    while b"that is all" not in out:
        c = os.read(p.stdout.fileno(), 65536)
        if not c: break
        out += c
    p.terminate(); p.wait()
    return out.decode("latin-1").replace("\r", "")


def must(ok, what, out=""):
    if not ok:
        print("FAIL drivers:", what); print(out); sys.exit(1)


def save(name, data):
    open(f"{t}/{name}", "wb").write(data)
    return f"{t}/{name}"


build("tour", f"{here}/../examples/drivers.coal", "build")
build("write", f"{here}/trusted.coal", "build")
a, b, c, d = save("a", old_table(files("on SATA\n"), 5000)), save("b", gpt(files("on NVMe\n"), 6144)), save("c", files("on a stick\n")), save("d", os.urandom(4 << 20))
before = [hashlib.sha256(open(p, "rb").read()).digest() for p in (a, b, c, d)]
out = boot("tour", [("sata", a), ("sata", d), ("nvme", b), ("usb", c)])
for kind, text in (("SATA", "on SATA"), ("NVMe", "on NVMe"), ("USB", "on a stick")):
    must(f"{kind}, " in out and f"\n{text}\n" in out, text, out)
must(out.count("    hello.txt ") == 3 and out.count("    music/ 0\n") == 3 and out.count("    a rather long name.txt 5000\n") == 3, "the folders", out)
must("SATA, 4 MB\n    nothing we can read\n" in out and "our address is 10.0.2.15\n" in out, "a disk full of noise and the network", out)
must(before == [hashlib.sha256(open(p, "rb").read()).digest() for p in (a, b, c, d)], "nothing was changed")
print("ok   disks somebody else made, and the network")

# Changing one: refused first, then trusted, and then another machine reads it
for kind, path in (("sata", a), ("nvme", b), ("usb", c)):
    out = boot("write", [(kind, path)], net=False)
    must("refused: this disk can only be read, until it is trusted: -> disk.trust\nwritten\n" in out, f"writing on {kind}", out)
    out = boot("tour", [(kind, path)], net=False)
    must("    new.txt 3000\n" in out and "\nchanged by us\n" in out, f"reading what was written on {kind}", out)
print("ok   writing only on a disk that is trusted")
subprocess.run(["rm", "-r", t])
