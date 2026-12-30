#!/usr/bin/env python3
"""Drives the OS in QEMU through real key presses and mouse movements and looks at its screen.
Arguments: IMAGE [uefi|bios] [--pictures FOLDER]"""
import os, pathlib, re, shutil, socket, subprocess, sys, tempfile, time
KEYS = {" ": "spc", "\n": "ret", "\t": "tab", "\b": "backspace", ".": "dot", ",": "comma", "-": "slash", "/": "shift-7", ">": "shift-less", "<": "less", "+": "bracket_right", "*": "shift-bracket_right",
        "=": "shift-0", "\"": "shift-2", ":": "shift-dot", "_": "shift-slash", "!": "shift-1", "?": "shift-minus", "(": "shift-8", ")": "shift-9", "'": "shift-backslash", "#": "backslash", "y": "z", "z": "y", ";": "shift-comma"}
class Machine:
    def __init__(s, image, how="bios", mem=64, disk="ide", net=True, extra=(), usb_keys=False):
        s.d = tempfile.mkdtemp(); s.image = s.d+"/disk.img"; shutil.copy(image, s.image)
        a = ["qemu-system-x86_64", "-machine", "q35,accel=kvm:tcg" if disk != "ide" else "pc,accel=kvm:tcg", "-m", str(mem), "-display", "none", "-no-reboot", "-rtc", "base=2026-12-30T21:07:00"]
        if how == "uefi":
            shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.fd", s.d+"/vars.fd")
            a += ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd", "-drive", f"if=pflash,format=raw,file={s.d}/vars.fd"]
        if disk == "usb": a += ["-device", "qemu-xhci,id=x"]
        if usb_keys: a += ["-device", "usb-kbd,bus=x.0", "-device", "usb-mouse,bus=x.0"]
        a += ["-drive", f"id=c,if=none,format=raw,file={s.image}", "-device", {"usb": "usb-storage,bus=x.0,drive=c,id=stick", "ide": "ide-hd,drive=c", "sata": "ide-hd,drive=c", "nvme": "nvme,drive=c,serial=x"}[disk]]
        a += ["-nic", "user,model=e1000"] if net is True else ["-nic", net] if net else ["-net", "none"]
        a += ["-serial", f"unix:{s.d}/ser,server,nowait", "-monitor", f"unix:{s.d}/mon,server,nowait", *extra]
        s.q = subprocess.Popen(a, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        def connect(n):
            for _ in range(100):
                try: c = socket.socket(socket.AF_UNIX); c.connect(f"{s.d}/{n}"); c.settimeout(3); return c
                except OSError: time.sleep(0.05)
            raise SystemExit(s.q.stderr.read().decode())
        s.ser, s.mon = connect("ser"), connect("mon"); s.noise = b""
        while not s.noise.endswith(b"(qemu) "): s.noise += s.mon.recv(4096)
        s.noise = b""
    def tell(s, cmd):
        s.mon.sendall(cmd.encode()+b"\n"); out = b""
        while not out.endswith(b"(qemu) "): out += s.mon.recv(65536)
        return out.decode()
    def key(s, k, n=1):
        for _ in range(n): s.tell("sendkey "+k+" 15"); time.sleep(0.03)
    def type(s, text):
        for c in text: s.key(KEYS.get(c) or ("shift-"+{"y": "z", "z": "y"}.get(c.lower(), c.lower()) if c.isupper() else c))
    def screen(s):
        time.sleep(0.12); s.ser.sendall(b"\x05"); out = b""
        try:
            while not out.endswith(b"\x04"): out += s.ser.recv(65536)
        except TimeoutError: s.noise += out; return []
        return out[:-1].decode("latin-1").split("\n")
    def wait(s, text, seconds=10):
        end = time.time()+seconds
        while time.time() < end:
            if s.has(text): return True
        return False
    def has(s, text): return any(re.search(text, l) for l in s.screen())
    def mouse(s, dx, dy, down=None):
        while dx or dy:
            x, y = max(-100, min(100, dx)), max(-100, min(100, dy)); s.tell(f"mouse_move {x} {y}"); dx -= x; dy -= y; time.sleep(0.02)
        if down is not None: s.tell(f"mouse_button {int(down)}"); time.sleep(0.05)
    def busy(s, seconds):
        def used(): f = open(f"/proc/{s.q.pid}/stat").read().rsplit(")", 1)[1].split(); return (int(f[11])+int(f[12]))/os.sysconf("SC_CLK_TCK")
        a = used(); time.sleep(seconds); return (used()-a)/seconds
    def picture(s, path): s.tell(f'screendump "{s.d}/p.ppm"'); time.sleep(0.3); subprocess.run(["convert", s.d+"/p.ppm", path])
    def close(s):
        if s.q.poll() is None: s.q.kill()
        s.q.wait(); shutil.rmtree(s.d)
    def used(s):
        for l in s.screen():
            r = re.search(r"(\d+) KB", l)
            if r: return int(r[1])
    def run(s, line, want, seconds=8): s.type(line+"\n"); return s.wait(want, seconds)

BAD = {  # programs that misbehave, in C without a library
    "poke": "void _start(void) { *(volatile long *)0x100000 = 1; for (;;); }",
    "peek": "void _start(void) { volatile long x = *(volatile long *)0x140000; for (;;); }",
    "cli": "void _start(void) { __asm__(\"cli\"); for (;;); }",
    "zero": "void _start(void) { volatile int a = 0; a = 1 / a; for (;;); }",
    "spin": "void _start(void) { for (;;); }",
    "deep": "long f(long n) { volatile char b[5000]; b[0] = n; return f(n + 1) + b[0]; } void _start(void) { f(0); }",
    # every system call there could be, with useless addresses
    "junk": "long v[6] = {0, -1, 0x100000, 0x7fffffffffffffff, 0x0000800000000000, 3}; void _start(void) { for (long n = 0; n < 420; n++) for (long a = 0; a < 6; a++) { long r;"
            " if (n == 60 || n == 231 || n == 35 || n == 230 || n == 34 || n == 7 || n == 0 || n == 23 || n == 270 || n == 271 || n == 202) continue; register long x asm(\"r10\") = v[(a+3)%6]; __asm__ volatile(\"syscall\" : \"=a\"(r) : \"a\"(n), \"D\"(v[a]), \"S\"(v[(a+1)%6]), \"d\"(v[(a+2)%6]), \"r\"(x) : \"rcx\", \"r11\", \"memory\"); }"
            " __asm__ volatile(\"syscall\" : : \"a\"(1), \"D\"(1), \"S\"(\"survived\\n\"), \"d\"(9) : \"rcx\", \"r11\", \"memory\"); __asm__ volatile(\"syscall\" : : \"a\"(231), \"D\"(0)); }",
}

def main():
    here = pathlib.Path(__file__).resolve().parent; bad = 0; work = pathlib.Path(tempfile.mkdtemp()); image = str(work/"os.img")
    def check(name, ok, m=None):
        nonlocal bad
        print("ok  " if ok else "FAIL", "OS:", name)
        if not ok:
            bad += 1
            if m: print("\n".join(l for l in m.screen() if l.strip(" #")))
    subprocess.run([str(here/"build.sh"), str(work/"plain.img")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # The same once more with the bad programs on it
    files = work/"files"; shutil.copytree(here/"disk", files); (files/"programs").mkdir(exist_ok=True)
    for p in (here.parent/"programs").glob("*.coal"): subprocess.run(["coal", "build", str(p), "--any", "-o", str(files/"programs"/p.stem)], check=True, stderr=subprocess.DEVNULL)
    for name, text in BAD.items():
        (work/"bad.c").write_text(text); subprocess.run(["clang", "-O0", "-w", "-static", "-nostdlib", "-fno-stack-protector", "-fuse-ld=lld", "-o", str(files/"programs"/name), str(work/"bad.c")], check=True)
    subprocess.run(["coal", "image", str(here/"main.coal"), "--with", str(files), "-o", image], check=True, stderr=subprocess.DEVNULL)
    www = work/"www"; www.mkdir(); (www/"big").write_bytes(os.urandom(700000))
    (www/"index.html").write_text('<html><body><h1>First page</h1><a href="two.html">on</a></body></html>'); (www/"two.html").write_text("<p>Second page</p>")
    web = subprocess.Popen([sys.executable, "-u", "-m", "http.server", "0", "--bind", "127.0.0.1", "-d", str(www)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    url = f"http://10.0.2.2:{re.search(r'port (\d+)', web.stdout.readline())[1]}/"
    try:
        for how, disk, net, keys in (("bios", "ide", "user,model=e1000", False), ("bios", "sata", "user,model=e1000e", False), ("uefi", "nvme", "user,model=e1000e", False), ("uefi", "usb", "user,model=e1000e", True), ("bios", "usb", "user,model=e1000", True)):
            name = f"{how.upper()}, {disk.upper()}{', USB keyboard' if keys else ''}"
            m = Machine(image, how, 4 if how == "bios" and disk == "ide" else 128, disk, net, usb_keys=keys)
            try:
                if not m.wait("type help", 40): check(f"{name}: starts", False, m); continue
                time.sleep(1.5); start = m.used()
                ok = m.run("echo Hallo > one", r"/ > +#") and m.run("cp one two", r"/ > +#") and m.run("mkdir new", r"/ > +#") and m.run("mv two new/three", r"/ > +#") and m.run("cat new/three", "^.*#Hallo *#")
                ok = m.run("rm one", r"/ > +#") and m.run("cat one", "no such file|does not exist|not there") and ok
                m.type("clear\n"); check(f"{name}: starts, files", ok, m)
                ok = m.run(f"get {url}big big", "700000 bytes", 60); m.type("sync\n"); time.sleep(0.5); check(f"{name}: network", ok, m)
                m.type(f"clear\nbrowse {url}\n"); ok = m.wait("First page"); m.type("1\n"); ok = m.wait("Second page") and ok; m.type("q"); check(f"{name}: browser", ok, m)
                ok = m.run("clear\ncal 2 2024", "February 2024") and m.run("clear\nlook -l Hallo new", "new/three") and m.run("clear\ncalc sqrt(2)", "1.4142135623731")
                check(f"{name}: calendar, search, decimal numbers", ok, m); m.type("clear\n"); time.sleep(0.3)
                m.type("edit note\n"); time.sleep(0.8); m.type("first\nsecond"); m.key("ctrl-s"); ok = m.wait("saved"); m.key("ctrl-q"); time.sleep(0.3)
                ok = m.run("cat note", "#second") and ok; check(f"{name}: editor", ok, m)
                time.sleep(2.5); check(f"{name}: idle, {m.busy(1)*100:.0f}% of a core", m.busy(1) < 0.1, m); m.type("clear\n"); time.sleep(0.3)
                if disk == "ide":
                    for p, want in (("poke", "."), ("peek", "."), ("cli", "."), ("zero", "."), ("deep", "."), ("junk", "survived")):
                        m.type("clear\n"); time.sleep(0.2); m.type(p+"\n"); time.sleep(1.5 if p != "deep" else 3); ok = m.run("calc 6*7", "#42 ", 5)
                        if want != ".": ok = ok and m.has(want)
                        check(f"a program that does harm: {p}", ok, m)
                    m.type("clear\nspin\n"); time.sleep(0.5); m.key("alt-ret"); time.sleep(0.4); ok = m.run("calc 5*5", "#25 "); m.key("alt-q"); time.sleep(0.3); m.key("ctrl-c"); time.sleep(0.4)
                    check("a program that never stops leaves room for others", ok and m.run("calc 9*9", "#81 "), m)
                    for _ in range(10): m.key("alt-ret")
                    time.sleep(0.4)
                    for _ in range(8): m.key("alt-q")
                    time.sleep(0.4); ok = not m.has("shell"); m.key("alt-ret"); time.sleep(0.4)
                    time.sleep(0.5); check(f"nothing is lost, {start} KB before, {m.used()} KB after", ok and m.used() <= start+8, m)
                m.type("off\n")
                try: m.q.wait(8); check(f"{name}: switches off", True)
                except subprocess.TimeoutExpired: check(f"{name}: switches off", False, m); continue
                fat = lambda *a: subprocess.run([sys.executable, str(here/"tools"/"fat.py"), m.image, *a], capture_output=True).stdout
                check(f"{name}: the disk is in order", b"problems: none" in fat() and fat("/big") == (www/"big").read_bytes() and fat("/note") == b"first\nsecond" and fat("/new/three") == b"Hallo\n")
            finally: m.close()
        m = Machine(image, "bios", 2, "ide"); ok = m.wait("type help", 20); time.sleep(2); u = m.used(); m.type("edit welcome.txt\n"); ok = ok and m.wait("Welcome to"); m.key("alt-ret"); time.sleep(0.4); m.type("files\n"); ok = ok and m.wait("programs/"); check(f"2 MB of memory are enough, {u} KB in use, {m.used()} KB with editor and files", ok, m); m.close()
    finally: web.kill(); shutil.rmtree(work)
    return bad != 0

if __name__ == "__main__": sys.exit(main())
