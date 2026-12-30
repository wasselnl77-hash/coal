#!/usr/bin/env python3
"""Assembles what runs before a kernel, once, so that nobody needs an assembler later: python3 compiler/blobs.py [--check]
Writes compiler/blobs.blood from the texts in boot.blood. Needs Clang."""
import pathlib, re, struct, subprocess, sys, tempfile
here = pathlib.Path(__file__).resolve().parent
src = (here/"boot.blood").read_text()
def text(name): return re.search(r'pub const %s: str = r#"(.*?)"#' % name, src, re.S)[1]
def wide(t): return ".word " + "".join(f"{b}, " for b in t.encode()) + "13, 10, 0"
def assemble(asm):
    with tempfile.TemporaryDirectory() as d:
        (pathlib.Path(d)/"a.S").write_text(asm)
        subprocess.run([str(here.parent/"toolchain/bin/clang"), "--target=x86_64-unknown-none-elf", "-c", d+"/a.S", "-o", d+"/a.o"], check=True)
        b = (pathlib.Path(d)/"a.o").read_bytes()
    off, num, names = struct.unpack_from("<Q", b, 40)[0], *struct.unpack_from("<HH", b, 60)
    heads = [struct.unpack_from("<IIQQQQIIQQ", b, off + 64*i) for i in range(num)]
    st = heads[names][4]; at = lambda base, n: b[base+n:b.index(0, base+n)].decode()
    title = [at(st, h[0]) for h in heads]
    symtab = next(h for h in heads if h[1] == 2); strs = heads[symtab[6]][4]
    syms = []
    for i in range(symtab[5]//24):
        n, info, _, sec, val, _ = struct.unpack_from("<IBBHQQ", b, symtab[4] + 24*i)
        syms.append((at(strs, n), sec, val, info))
    out = {}
    for i, h in enumerate(heads):
        if h[1] not in (1, 7) or not h[2] & 2 or not h[5]: continue
        links = []
        for r in heads:
            if r[1] != 4 or r[7] != i: continue
            for k in range(r[5]//24):
                where, info, add = struct.unpack_from("<QQq", b, r[4] + 24*k)
                name, sec, val, _ = syms[info >> 32]
                # 1: 64 bits, 2 and 4: the distance, 10 and 11: 32 bits, 12: 16 bits, 14: 8 bits
                size, near = {1: (8, 0), 2: (4, 1), 4: (4, 1), 10: (4, 0), 11: (4, 0), 12: (2, 0), 13: (2, 1), 14: (1, 0), 15: (1, 1)}[info & 0xFFFFFFFF]
                if sec: name, add = title[sec], add + val
                links.append(f"link {where} {size} {near} {name} {add % 2**64}")
        marks = [f"mark {n} {v}" for n, s, v, info in syms if s == i and info >> 4 == 1]
        out[title[i]] = "\n".join(["bytes " + b[h[4]:h[4]+h[5]].hex()] + links + marks) + "\n"
    return out
efi = text("EFI_ASM").replace("NO_MEMORY", wide("Coal: there is not enough memory")).replace("NO_MAP", wide("Coal: the firmware does not let go")).replace("TAKEN", wide("Coal: something else is at 1 MB of memory"))
boot, stage = assemble(text("BOOT_ASM")), text("STAGE_ASM")
parts = {"BOOT_BLOB": boot[".text.boot"], "GATE_BLOB": boot[".gate"], "NOTE_BLOB": boot[".note.pvh"], "DISK_BLOB": assemble(text("DISK_ASM"))[".text"],
         "STAGE_BLOB": assemble(stage.replace(".if GRAPHICS", ".if 0"))[".text"], "DRAW_BLOB": assemble(stage.replace(".if GRAPHICS", ".if 1"))[".text"], "EFI_BLOB": assemble(efi)[".text"]}
new = "/// Made by blobs.py from boot.blood: what runs before a kernel, ready to use. Not to be changed by hand.\nnamespace coal\n"
for name, t in parts.items(): new += f'\npub const {name}: str = r#"{t}"#\n'
old = (here/"blobs.blood").read_text() if (here/"blobs.blood").exists() else ""
if "--check" in sys.argv: sys.exit(old != new and "compiler/blobs.blood is older than boot.blood, run compiler/blobs.py")
(here/"blobs.blood").write_text(new); print({k: len(v) for k, v in parts.items()})
