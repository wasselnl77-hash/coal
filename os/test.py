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
