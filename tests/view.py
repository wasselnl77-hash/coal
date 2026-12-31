"""Shows a picture with examples/desktop/picture.coal on a pretend desktop: python3 tests/view.py PROGRAM"""
import os, struct, subprocess, sys, tempfile, zlib
from desktop import Desktop

def must(ok, what):
    if not ok: print("FAIL view:", what); sys.exit(1)

def png(w, h, dot):
    part = lambda n, b: struct.pack(">I", len(b)) + n + b + struct.pack(">I", zlib.crc32(n + b))
    rows = b"".join(b"\0" + b"".join(bytes(dot(x, y)) for x in range(w)) for y in range(h))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")

path = tempfile.mktemp(".png")
open(path, "wb").write(png(400, 300, lambda x, y: (255, 0, 0, 255) if x < 200 else (0, 0, 255, 128) if y < 150 else (0, 255, 0, 0)))
d = Desktop([sys.argv[1], path]); d.read(0.7)
must(d.size == (400, 340) and d.title == path, "size and title")
must(d.at(10, 10) == 0xFF0000 and d.at(300, 10) == 0x000080 and d.at(300, 200) == 0, "the colors, half and not there at all")
d.resize(1000, 640); must(d.at(110, 10) == 0xFF0000 and d.at(90, 10) == 0 and d.at(700, 10) == 0x000080, "bigger, in the middle")
if len(sys.argv) > 2: d.png(sys.argv[2])
d.key(1); must(d.program.wait(3) == 0, "Esc ends it")
os.remove(path)
print("ok   a picture in a window")
