"""Compares the letters lib/sharp.coal draws with the ones of FreeType: python3 tests/sharp.py COAL [FONT]"""
import ctypes as c, pathlib, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent
coal = pathlib.Path(sys.argv[1]).resolve()
paths = sys.argv[2:] + [p + "/usr/share/fonts/adwaita-sans-fonts/AdwaitaSans-Regular.ttf" for p in ("", "/run/host")]
font = next((p for p in paths if pathlib.Path(p).exists()), None)
if not font: print("skip the letters, there is no Adwaita Sans here to compare with"); sys.exit(0)
code = (root / "lib/font/make.py").read_text().split("glyphs, dots, heights")[0]
sys.argv = ["", font]; exec(code)
bad = seen = 0; worst = 0; total = 0; dots = 0
for size, px, weight, base in ((0, 13, 440, 13), (1, 16, 440, 16), (2, 26, 640, 25)):
    for scale in (120, 180, 240, 330, 360):
        if px * scale % 120: continue
        t = subprocess.run([coal, "run", root / "tests/sharp.coal", str(size), str(scale)], capture_output=True, text=True)
        assert t.returncode == 0, t.stderr
        ft.FT_Set_Var_Design_Coordinates(face, 2, (c.c_long * 2)((26 if size == 2 else 16) << 16, weight << 16)); ft.FT_Set_Pixel_Sizes(face, 0, px * scale // 120)
        up = (base * scale + 60) // 120
        for l in t.stdout.splitlines():
            code_is, w, h, left, top, *v = map(int, l.split()); assert len(v) == w * h
            assert ft.FT_Load_Char(face, code_is, 4 | 2) == 0  # rendered, without hinting
            s = face.contents.glyph.contents; b = s.bitmap; seen += 1
            mine = {(left + i % w, top + i // w): x for i, x in enumerate(v) if x}
            theirs = {(s.left + k, up - s.top + r): b.buffer[r * b.pitch + k] for r in range(b.rows) for k in range(b.width)}
            off = [abs(mine.get(q, 0) - theirs.get(q, 0)) for q in set(mine) | set(theirs)]
            total += sum(off); dots += len(off)
            # A letter whose parts lie over each other may differ a little where they meet
            if off and (max(off) > 90 or sum(off) / len(off) > 12): bad += 1; print("FAIL", chr(code_is), size, scale, max(off), sum(off) / len(off)) if bad < 10 else None
            worst = max([worst] + off)
print(f"{seen} letters compared with FreeType, {bad} wrong, {total / dots:.2f} of 255 apart on average, {worst} at most"); sys.exit(bad != 0)
