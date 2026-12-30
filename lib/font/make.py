#!/usr/bin/env python3
"""Turns Adwaita Sans into the letters of lib/letters.coal, and into the outlines of lib/shapes.coal for screens
where everything is drawn bigger. Needs the font and FreeType, no Python packages:
python3 lib/font/make.py [AdwaitaSans-Regular.ttf]"""
import ctypes as c, ctypes.util, pathlib, sys

FONT = sys.argv[1] if len(sys.argv) > 1 else "/usr/share/fonts/adwaita-sans-fonts/AdwaitaSans-Regular.ttf"
SIZES = ((13, 440), (16, 440), (26, 640))  # small, normal, big: dots per em, weight
CHARS = sorted(set(list(range(32, 127)) + list(range(0xA0, 0x180)) + [0x1E9E] + [ord(x) for x in "–—‘’‚“”„•…€→←↑↓✓™"]))
LEVELS = 44  # steps between nothing and full, written as '0' to '['

class Bitmap(c.Structure):
    _fields_ = [("rows", c.c_uint), ("width", c.c_uint), ("pitch", c.c_int), ("buffer", c.POINTER(c.c_ubyte)),
                ("num_grays", c.c_ushort), ("pixel_mode", c.c_ubyte), ("palette_mode", c.c_ubyte), ("palette", c.c_void_p)]
class Generic(c.Structure): _fields_ = [("data", c.c_void_p), ("finalizer", c.c_void_p)]
class Vector(c.Structure): _fields_ = [("x", c.c_long), ("y", c.c_long)]
class Box(c.Structure): _fields_ = [("x0", c.c_long), ("y0", c.c_long), ("x1", c.c_long), ("y1", c.c_long)]
class Metrics(c.Structure):
    _fields_ = [(n, c.c_long) for n in ("width", "height", "bx", "by", "advance", "vbx", "vby", "vadvance")]
class Slot(c.Structure):
    _fields_ = [("library", c.c_void_p), ("face", c.c_void_p), ("next", c.c_void_p), ("index", c.c_uint), ("generic", Generic), ("metrics", Metrics),
                ("linear_x", c.c_long), ("linear_y", c.c_long), ("advance", Vector), ("format", c.c_int), ("bitmap", Bitmap), ("left", c.c_int), ("top", c.c_int)]
class Face(c.Structure):
    _fields_ = [("num_faces", c.c_long), ("face_index", c.c_long), ("face_flags", c.c_long), ("style_flags", c.c_long), ("num_glyphs", c.c_long),
                ("family", c.c_char_p), ("style", c.c_char_p), ("num_fixed", c.c_int), ("sizes", c.c_void_p), ("num_charmaps", c.c_int), ("charmaps", c.c_void_p),
                ("generic", Generic), ("bbox", Box), ("units", c.c_ushort), ("ascender", c.c_short), ("descender", c.c_short), ("height", c.c_short),
                ("max_w", c.c_short), ("max_h", c.c_short), ("ul_pos", c.c_short), ("ul_thick", c.c_short), ("glyph", c.POINTER(Slot))]

ft = c.CDLL(ctypes.util.find_library("freetype"))
ft.FT_Load_Char.argtypes = [c.c_void_p, c.c_ulong, c.c_int32]
ft.FT_Get_Char_Index.argtypes = [c.c_void_p, c.c_ulong]
ft.FT_Set_Var_Design_Coordinates.argtypes = [c.c_void_p, c.c_uint, c.POINTER(c.c_long)]
ft.FT_Set_Pixel_Sizes.argtypes = [c.c_void_p, c.c_uint, c.c_uint]
lib, face = c.c_void_p(), c.POINTER(Face)()
assert ft.FT_Init_FreeType(c.byref(lib)) == 0
assert ft.FT_New_Face(lib, FONT.encode(), 0, c.byref(face)) == 0, "no font at " + FONT
chars = [x for x in CHARS if ft.FT_Get_Char_Index(face, x)]
print("missing:", "".join(chr(x) for x in CHARS if x not in chars) or "nothing", file=sys.stderr)

glyphs, dots, heights = [], "", []
for size, weight in SIZES:
    # The axes of this font: how big the letters are going to be seen, and how thick they are
    assert ft.FT_Set_Var_Design_Coordinates(face, 2, (c.c_long * 2)(max(14, min(32, size)) << 16, weight << 16)) == 0
    assert ft.FT_Set_Pixel_Sizes(face, 0, size) == 0
    up = round(face.contents.ascender * size / face.contents.units)
    heights.append((up, up - round(face.contents.descender * size / face.contents.units)))
    for x in chars:
        assert ft.FT_Load_Char(face, x, 4 | (1 << 16)) == 0  # FT_LOAD_RENDER, light hinting
        s = face.contents.glyph.contents
        b = s.bitmap
        here = [b.buffer[r * b.pitch + k] for r in range(b.rows) for k in range(b.width)]
        glyphs.append((len(dots), b.width, b.rows, s.left, up - s.top, round(s.linear_x / 1024)))
        dots += "".join(chr(48 + round(v * (LEVELS - 1) / 255)) for v in here)

out = ["// Made by lib/font/make.py from Adwaita Sans, which is under the SIL Open Font License 1.1, see lib/font/LICENSE.txt.",
       f"// {len(chars)} letters in three sizes. small, normal and big say which one.", "small = 0", "normal = 1", "big = 2",
       f"per_size = {len(chars)}", "// Where its dots start, how wide and high it is, where it lies in the line, and how far the next one is, in 64ths",
       "Letter = (start:u32, wide:u8, high:u8, left:i8, top:i8, step:u16)", "// How far below the top the letters stand, and how high a line is",
       "Height = (base:u8, line:u8)", "heights:Height = [" + ", ".join(str(h) for h in heights) + "]", "", "codes:u32 = ["]
for i in range(0, len(chars), 20): out.append("    " + ", ".join(map(str, chars[i:i + 20])) + ("," if i + 20 < len(chars) else ""))
out += ["]", "", "letters:Letter = ["]
for i in range(0, len(glyphs), 6): out.append("    " + ", ".join(str(g) for g in glyphs[i:i + 6]) + ("," if i + 6 < len(glyphs) else ""))
out += ["]", "", f'// From 0 for nothing to [ for everything, {LEVELS - 1} steps', f'dots = "{dots}"']
(pathlib.Path(__file__).parent.parent / "letters.coal").write_text("\n".join(out) + "\n")
print(len(glyphs), "letters,", len(dots), "dots, heights", heights, file=sys.stderr)

# The outlines, in 1024ths of the size. Letters share their parts: an accent is there once, and moved to where it belongs.
class Outline(c.Structure):
    _fields_ = [("n_contours", c.c_short), ("n_points", c.c_short), ("points", c.POINTER(Vector)), ("tags", c.POINTER(c.c_ubyte)), ("contours", c.POINTER(c.c_short)), ("flags", c.c_int)]
def two(v):  # a number up to 8280 as two letters that need no \\ in a text
    assert 0 <= v < 91 * 91
    return "".join(chr(d + 35 + (d + 35 >= 92)) for d in divmod(v, 91))
strokes, known, parts, shapes = "", {}, [], []
for size, weight in (SIZES[1], SIZES[2]):
    assert ft.FT_Set_Var_Design_Coordinates(face, 2, (c.c_long * 2)(max(14, min(32, size)) << 16, weight << 16)) == 0
    for x in chars:
        assert ft.FT_Load_Char(face, x, 1) == 0  # FT_LOAD_NO_SCALE
        o = Outline.from_address(c.addressof(face.contents.glyph.contents) + Slot.top.offset + 4)
        shapes.append((len(parts), o.n_contours)); first = 0
        r = lambda v: round(v * 1024 / face.contents.units)
        for k in range(o.n_contours):
            here = [(r(o.points[i].x), r(o.points[i].y), o.tags[i] & 1) for i in range(first, o.contours[k] + 1)]; first = o.contours[k] + 1
            at = next(i for i, q in enumerate(here) if q[2]); here = here[at:] + here[:at]  # begins with a point that is on the line
            x0, y0, _ = here[0]; t = two(len(here)); px, py = x0, y0
            for qx, qy, on in here[1:]: t += two((qx - px + 2048) * 2 + on) + two(qy - py + 2048); px, py = qx, qy
            if t not in known: known[t] = len(strokes); strokes += t
            parts.append((known[t], x0, y0))
def rows(name, items, per):
    return [f"{name} = ["] + ["    " + ", ".join(map(str, items[i:i + per])) + ("," if i + per < len(items) else "") for i in range(0, len(items), per)] + ["]", ""]
out = ["// Made by lib/font/make.py from Adwaita Sans, which is under the SIL Open Font License 1.1, see lib/font/LICENSE.txt.",
       "// The outlines of the letters in letters.coal: first all of them as they are in small and normal, then in big.",
       "// Which parts a letter has, and how many", "Shape = (first:u16, parts:u8)", "// Where a part begins in `strokes`, and where its first point is, in 1024ths of the size",
       "Part = (start:u32, x:i16, y:i16)", ""] + rows("shapes:Shape", shapes, 12) + rows("parts:Part", parts, 8) + [
       "// How many points, then for each one behind the first: twice the way to the right and 1 when the line goes through it,", "// and the way up. All of them are two letters, and 2048 is nothing.", f'strokes = "{strokes}"']
(pathlib.Path(__file__).parent.parent / "shapes.coal").write_text("\n".join(out) + "\n")
print(len(parts), "parts,", len(strokes), "bytes of strokes", file=sys.stderr)
