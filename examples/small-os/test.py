#!/usr/bin/env python3
"""Boots os/main.elf in QEMU, presses keys, and compares what is on the screen."""
import os, pathlib, re, socket, subprocess, sys, tempfile, time
here = pathlib.Path(__file__).resolve().parent
KEYS = {"+": "bracket_right", "*": "shift-bracket_right", "/": "shift-7", "-": "slash", " ": "spc", "\n": "ret", "\b": "backspace", ",": "comma", ".": "dot"}

class Machine:
    def __init__(self, disk=None):
        self.dir = tempfile.TemporaryDirectory(); d = self.dir.name
        self.q = subprocess.Popen(["qemu-system-x86_64", *(["-drive", f"format=raw,file={disk}"] if disk else ["-kernel", str(here/"main.elf")]), "-m", "16", "-display", "none", "-machine", "accel=kvm:tcg",
            "-serial", f"file:{d}/serial", "-monitor", f"unix:{d}/mon,server,nowait", "-no-reboot", "-rtc", "base=2026-12-29T21:07:00,clock=vm"],
            stderr=subprocess.DEVNULL)
        for _ in range(100):
            try: self.s = socket.socket(socket.AF_UNIX); self.s.connect(f"{d}/mon"); break
            except OSError: time.sleep(0.05)
        self.s.settimeout(5); self.prompt()
    def prompt(self):
        b = b""
        while not b.endswith(b"(qemu) "): b += self.s.recv(4096)
        return b.decode(errors="replace")
    def tell(self, cmd): self.s.sendall(cmd.encode()+b"\n"); return self.prompt()
    def cells(self):
        f = f"{self.dir.name}/vga"; self.tell(f"pmemsave 0xb8000 4000 \"{f}\""); return open(f, "rb").read()
    def screen(self):
        c = self.cells()[::2]; return [c[i:i+80].decode("cp437").rstrip() for i in range(0, 2000, 80)]
    def key(self, k): self.tell(f"sendkey {k} 20"); time.sleep(0.05)
    def type(self, text):
        for ch in text: self.key(KEYS.get(ch, f"shift-{ch.lower()}" if ch.isupper() else ch))
    def wait(self, what, seconds=5):
        end = time.time()+seconds
        while time.time() < end:
            if any(what in l for l in self.screen()): return True
            time.sleep(0.05)
        return False
    def shell(self): return [l[:56].rstrip() for l in self.screen()[1:]]
    def busy(self, seconds):
        """How much of one processor core the machine uses."""
        def used(): f = open(f"/proc/{self.q.pid}/stat").read().rsplit(")", 1)[1].split(); return (int(f[11])+int(f[12]))/os.sysconf("SC_CLK_TCK")
        a = used(); time.sleep(seconds); return (used()-a)/seconds
    def picture(self, path): self.tell(f"screendump \"{path}\""); time.sleep(0.2)
    def serial(self): return open(f"{self.dir.name}/serial").read()
    def close(self): self.q.kill(); self.q.wait(); self.dir.cleanup()

if __name__ == "__main__":
    disk = next((a for a in sys.argv[1:] if a.endswith(".img")), None); pictures = "--pictures" in sys.argv
    bad = 0
    def check(name, ok, m):
        global bad; print(("ok   " if ok else "FAIL ")+name)
        if not ok: bad = 1; print("\n".join("     |"+l for l in m.screen() if l)); print("serial:", m.serial())
    m = Machine(disk)
    check("os boots", m.wait("type help") and m.wait(">"), m)
    idle = m.busy(2); check(f"the processor sleeps when nothing happens ({idle*100:.0f} % busy)", idle < 0.25, m)
    check("the bar shows the time", re.search(r"21:0[78]:\d\d$", m.screen()[0]), m)
    m.type("help\n"); check("help", m.wait("say something back") and m.wait("F1 switches"), m)
    m.type("clear\n"); check("clear", [l for l in m.shell() if l] == [">"], m)
    m.type("echo Coal lebt\n"); check("echo", "Coal lebt" in m.shell(), m)
    m.type("echo abx\b\bzy\n"); check("german keys and backspace", "ayz" in m.shell(), m)
    m.key("f1"); m.type("echo zy\n"); check("english keys", "zy" in m.shell(), m); m.key("f1")
    m.type("calc 2+3*4\n"); check("calc", "14" in m.shell(), m)
    m.key("up"); m.type("-99\n"); check("arrow up brings the last line back", "-85" in m.shell(), m)
    m.type("calc 1/0\n"); check("dividing by zero is only a message", "nothing can be divided by 0" in m.shell(), m)
    m.type("note milk\nnote bread\nnotes\n"); check("notes", "  milk" in m.shell() and "  bread" in m.shell(), m)
    m.type("mem\n"); check("mem", any(re.search(r"uses \d+ KB", l) for l in m.shell()), m)
    m.type("pci\n"); check("pci", any(re.fullmatch(r"\d+ devices", l) for l in m.shell()) and "  graphics" in m.shell(), m)
    m.type("quatsch\n"); check("unknown command", "I don't know that, try help" in m.shell(), m)
    m.type("echo "+"x"*60+"\n"); check("a long line is cut at 50", "x"*45 in m.shell(), m)
    for n in ("ball", "primes", "rain", "count"): m.type(f"run {n}\n")
    right = lambda: (lambda c: [c[(r*80+57)*2:(r*80+80)*2] for r in range(25)])(m.cells())
    a = right(); time.sleep(1.5); b = right(); boxes = [a[1+6*k:7+6*k] != b[1+6*k:7+6*k] for k in range(4)]
    check("four programs run at the same time", all(boxes), m)
    m.type("echo still here\n"); check("typing works meanwhile", "still here" in m.shell(), m)
    if pictures: m.picture(str(here/"os.ppm"))
    m.type("run ball\n"); check("a fifth one does not fit", any("all four boxes" in l for l in m.shell()), m)
    m.type("stop primes\nstop primes\n"); time.sleep(0.1)
    check("stopping one", "it does not run" in m.shell() and not any(l[57:].strip() for l in m.screen()[7:13]), m)
    for i in range(20): m.type(f"echo reihe{i}\n")
    s = m.shell(); check("the shell moves up", "reihe19" in s and "reihe0" not in s and s[-1] == ">", m)
    m.type("snake\n"); time.sleep(0.5)
    def look():
        c = m.cells(); a = c[1::2]
        return {i for i, x in enumerate(a) if x == 0x0A}, [i for i, x in enumerate(a) if x == 0x0C], int("0"+re.sub(r"\D", "", c[::2][39:43].decode("cp437")))
    body, food, score = look()
    check("snake starts with food", 2 <= len(body) <= 6 and len(food) == 1, m)
    # A small bot steers to the food: head is whatever turned green since the last look.
    head, way, end, best, longest = max(body), "d", time.time()+40, 0, 0
    back = {"w": "s", "s": "w", "a": "d", "d": "a"}; move = {"w": -80, "s": 80, "a": -1, "d": 1}
    while time.time() < end and best < 3:
        new, food, score = look()
        if not new: break
        fresh = new - body; body = new; longest = max(longest, len(body)); best = max(best, score)
        if not fresh or not food: time.sleep(0.01); continue
        head = min(fresh, key=lambda f: abs(f-head-move[way]))
        dx, dy = food[0] % 80 - head % 80, food[0]//80 - head//80
        want = ([("d" if dx > 0 else "a")] if dx else []) + ([("s" if dy > 0 else "w")] if dy else []) + ["w", "s", "a", "d"]
        cells = m.cells()
        for w in want:
            if w != back[way] and cells[(head+move[w])*2] in (32, 4):
                if w != way: m.tell(f"sendkey {w} 20"); way = w
                break
    check(f"a bot eats 3 times (score {best}, length {longest})", best >= 3 and longest >= 8, m)
    if pictures: m.picture(str(here/"snake.ppm"))
    check("snake ends at the wall", m.wait("game over", 20), m)
    m.type("echo back\n"); check("the shell is back after snake", "back" in m.shell(), m)
    check("nothing went wrong inside", m.serial() == "", m)
    m.type("off\n")
    try: m.q.wait(5); print("ok   off")
    except subprocess.TimeoutExpired: check("off", False, m)
    m.close(); sys.exit(bad)
