#!/usr/bin/env python3
"""Boots os/main.elf in QEMU, presses keys, and compares what is on the screen."""
import os, pathlib, re, socket, subprocess, sys, tempfile, time
here = pathlib.Path(__file__).resolve().parent
KEYS = {" ": "spc", "\n": "ret", "\b": "backspace", ",": "comma", ".": "dot"}

class Machine:
    def __init__(self):
        self.dir = tempfile.TemporaryDirectory(); d = self.dir.name
        self.q = subprocess.Popen(["qemu-system-x86_64", "-kernel", str(here/"main.elf"), "-m", "16", "-display", "none", "-machine", "accel=kvm:tcg",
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
    def picture(self, path): self.tell(f"screendump \"{path}\""); time.sleep(0.2)
    def serial(self): return open(f"{self.dir.name}/serial").read()
    def close(self): self.q.kill(); self.q.wait(); self.dir.cleanup()

if __name__ == "__main__":
    bad = 0
    def check(name, ok, m):
        global bad; print(("ok   " if ok else "FAIL ")+name)
        if not ok: bad = 1; print("\n".join("     |"+l for l in m.screen() if l)); print("serial:", m.serial())
    m = Machine()
    check("os boots", m.wait("type help") and m.wait(">"), m)
    m.type("help\n"); check("os help", m.wait("this list") and m.wait("F1 switches"), m)
    m.type("echo Coal lebt\n"); check("os echo", "Coal lebt" in m.screen(), m)
    m.type("echo abx\b\bzy\n"); check("os german keys and backspace", "ayz" in m.screen(), m)
    m.key("f1"); m.type("echo zy\n"); check("os english keys", "zy" in m.screen(), m); m.key("f1")
    m.type("time\n"); check("os time", any(re.fullmatch(r"21:0[78]", l) for l in m.screen()), m)
    m.type("mem\n"); check("os mem", any(re.search(r"uses \d+ KB", l) for l in m.screen()), m)
    if "--pictures" in sys.argv: m.type("snakes\n"); m.picture(str(here/"shell.ppm"))
    m.type("quatsch\n"); check("os unknown command", "I don't know quatsch, try help" in m.screen(), m)
    m.type("echo "+"x"*90+"\n"); time.sleep(0.1); check("os long line is cut at 70", any(l == "x"*65 for l in m.screen()), m)
    for i in range(20): m.type(f"echo reihe{i}\n")
    s = m.screen(); check("os scrolls", "reihe19" in s and "reihe0" not in s and s[-1] == ">", m)
    m.type("clear\n"); check("os clear", [l for l in m.screen() if l] == [">"], m)
    m.type("snake\n"); time.sleep(0.5)
    def look():
        c = m.cells(); a = c[1::2]
        return {i for i, x in enumerate(a) if x == 0x0A}, [i for i, x in enumerate(a) if x == 0x0C], int("0"+re.sub(r"\D", "", c[::2][39:43].decode("cp437")))
    body, food, score = look()
    check("snake starts with food", 2 <= len(body) <= 6 and len(food) == 1, m)
    m.picture(str(here/"snake.ppm")) if "--pictures" in sys.argv else None
    # A small bot steers to the food: head is whatever turned green since the last look.
    head, way, end, best, longest = max(body), "d", time.time()+40, 0, 0
    back = {"w": "s", "s": "w", "a": "d", "d": "a"}; move = {"w": -80, "s": 80, "a": -1, "d": 1}
    while time.time() < end and best < 3:
        new, food, score = look()
        if not new: break
        fresh = new - body; body = new; longest = max(longest, len(body))
        if score > best: best = score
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
    m.picture(str(here/"snake2.ppm")) if "--pictures" in sys.argv else None
    check("snake ends at the wall", m.wait("game over", 20), m)
    m.type("echo back\n"); check("shell is back after snake", "back" in m.screen(), m)
    check("no index went wrong", m.serial() == "", m)
    m.type("off\n"); 
    try: m.q.wait(5); print("ok   os off")
    except subprocess.TimeoutExpired: check("os off", False, m)
    m.close(); sys.exit(bad)
