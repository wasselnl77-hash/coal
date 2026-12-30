"""Compares lib/keymap.coal with libxkbcommon, which every desktop uses: python3 tests/keyboard.py COAL"""
import ctypes as c, os, re, subprocess, sys, tempfile

PROGRAM = '''<- keymap { Keymap }
<- io { Whole, Out }
#Main(linux) {
    +out = Out(linux @ 1)
    +f = Whole[200000](linux @ linux.args[0])
    +k = Keymap()
    f.all -> k.read
    *g : 2 { *m : 8 { *key : 1..128 {
        -> k.forget
        "\\((key, (m & 1) + (m & 2) + ((m & 4) << 5) + 16, g) -> k.letter) " ~> out
    } } }
    <~ out
}
'''
try: x = c.CDLL("libxkbcommon.so.0")
except OSError: print("no libxkbcommon here, so the keyboard layouts are not compared"); sys.exit(0)
class Names(c.Structure): _fields_ = [(n, c.c_char_p) for n in ("rules", "model", "layout", "variant", "options")]
for f in (x.xkb_context_new, x.xkb_keymap_new_from_names, x.xkb_state_new): f.restype = c.c_void_p
x.xkb_keymap_new_from_names.argtypes = [c.c_void_p, c.c_void_p, c.c_int]
x.xkb_keymap_get_as_string.argtypes, x.xkb_keymap_get_as_string.restype = [c.c_void_p, c.c_int], c.c_char_p
x.xkb_keysym_from_name.argtypes = [c.c_char_p, c.c_int]; x.xkb_state_new.argtypes = [c.c_void_p]; x.xkb_state_unref.argtypes = [c.c_void_p]
x.xkb_state_update_mask.argtypes = [c.c_void_p] + [c.c_uint] * 6
x.xkb_state_key_get_utf32.argtypes = [c.c_void_p, c.c_uint]
bad = count = 0
with tempfile.TemporaryDirectory() as t:
    open(t + "/k.coal", "w").write(PROGRAM)
    subprocess.run([sys.argv[1], "build", t + "/k.coal", "-o", t + "/k"], check=True, stderr=subprocess.DEVNULL)
    for layout in ("us", "de", "gb", "at", "fr", "es", "pl", "cz", "se", "us,de"):
        k = x.xkb_keymap_new_from_names(x.xkb_context_new(0), c.byref(Names(b"evdev", b"pc105", layout.encode(), b"", b"")), 0)
        told = x.xkb_keymap_get_as_string(k, 1)
        # Newer versions of the library write 0x65 where older ones write e, so both have to work
        numbers = told.index(b"xkb_symbols")
        numbers = told[:numbers] + re.sub(rb"\[[^\]\"]*\]", lambda m: m[0] if m[0].startswith(b"[Group") else re.sub(rb"\w+", lambda n: hex(x.xkb_keysym_from_name(n[0], 0)).encode(), m[0]), told[numbers:])
        open(t + "/map", "wb").write(numbers)
        in_numbers = subprocess.run([t + "/k", t + "/map"], capture_output=True, text=True, check=True).stdout
        open(t + "/map", "wb").write(told)
        in_names = subprocess.run([t + "/k", t + "/map"], capture_output=True, text=True, check=True).stdout
        # Some letters are only known by their number
        if any(a not in ("0", b) and int(b) < 384 for a, b in zip(in_names.split(), in_numbers.split())): bad += 1; print(f"{layout}: names and numbers mean something different:", [(i % 127 + 1, i // 127, a, b) for i, (a, b) in enumerate(zip(in_names.split(), in_numbers.split())) if a not in ("0", b) and int(b) < 384][:9])
        got = iter(map(int, in_names.split()))
        for group in range(2):
            for m in range(8):
                s = x.xkb_state_new(k); held = (m & 1) + (m & 2) + ((m & 4) << 5) + 16
                x.xkb_state_update_mask(s, held, 0, 0, 0, 0, group if "," in layout else 0)
                for key in range(1, 128):
                    want, have = x.xkb_state_key_get_utf32(s, key + 8), next(got)
                    # Latin letters and signs have to be right. Caps lock together with AltGr is a matter of taste.
                    if not (32 <= want < 0x180 or want == 0x20AC) or want == 127 or m & 6 == 6: continue
                    count += 1
                    if have != want: bad += 1; print(f"{layout}: key {key} with {held:#x} writes {chr(have) if have else 'nothing'} instead of {chr(want)}")
                x.xkb_state_unref(s)
print(f"{count} letters on 10 keyboards, {bad} different"); sys.exit(bad > 0)
