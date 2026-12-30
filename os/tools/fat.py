#!/usr/bin/env python3
"""Reads a Coal disk image the way another computer would, and complains about anything that is not right.
fat.py IMAGE lists all files, fat.py IMAGE /path prints one."""
import struct, sys
class Fat:
    def __init__(s, path):
        s.d = open(path, "rb").read(); p = s.d
        assert p[510:512] == b"\x55\xaa" and p[450] == 0xEF; s.start = struct.unpack("<I", p[454:458])[0]*512
        b = p[s.start:s.start+512]; assert b[510:] == b"\x55\xaa"
        s.per, res, s.fats = b[13], struct.unpack("<H", b[14:16])[0], b[16]; total, size = struct.unpack("<II", b[32:40]); s.root = struct.unpack("<I", b[44:48])[0]
        s.table = [struct.unpack(f"<{size*128}I", p[s.start+(res+k*size)*512:s.start+(res+(k+1)*size)*512]) for k in range(s.fats)]
        s.data = s.start+(res+s.fats*size)*512; s.count = (total-res-s.fats*size)//s.per+2; s.problems = []; s.used = {}
        if s.table[0] != s.table[1]: s.problems.append("the two tables differ")
        assert s.count > 65525+2, "too small for FAT32"
    def chain(s, c, who):
        out = []
        while c < 0x0FFFFFF8:
            if not 2 <= c < s.count or c in s.used: s.problems.append(f"{who}: cluster {c} is used by {s.used.get(c)}"); break
            s.used[c] = who; out.append(c); c = s.table[0][c] & 0x0FFFFFFF
        return out
    def bytes(s, chain): z = s.per*512; return b"".join(s.d[s.data+(c-2)*z:s.data+(c-1)*z] for c in chain)
    def walk(s, c=None, path=""):
        raw = s.bytes(s.chain(c or s.root, path or "/")); long = {}; out = {}
        for i in range(0, len(raw), 32):
            e = raw[i:i+32]
            if e[0] == 0: break
            if e[0] == 0xE5: long = {}; continue
            if e[11] == 15: long[e[0] & 31] = (e[1:11]+e[14:26]+e[28:32], e[13]); continue
            if e[11] & 8: continue
            total = 0
            for b in e[:11]: total = ((total & 1) << 7 | total >> 1)+b & 255
            name = (e[:8].decode("cp437").rstrip()+"."+e[8:11].decode("cp437").rstrip()).rstrip(".")
            if long:
                if any(x[1] != total for x in long.values()) or sorted(long) != list(range(1, len(long)+1)): s.problems.append(f"{path}/{name}: the long name does not belong here")
                name = b"".join(long[k][0] for k in sorted(long)).decode("utf-16le").split("\0")[0]
            long = {}
            if e[0] == ord("."): continue
            first = struct.unpack("<H", e[26:28])[0] | struct.unpack("<H", e[20:22])[0] << 16; size = struct.unpack("<I", e[28:])[0]; p = path+"/"+name
            if p in out: s.problems.append(f"{p} is there twice")
            if e[11] & 16: out[p+"/"] = None; out.update(s.walk(first, p))
            else:
                ch = s.chain(first, p) if first else []
                if len(ch) != (size+s.per*512-1)//(s.per*512): s.problems.append(f"{p}: {size} bytes but {len(ch)} clusters")
                out[p] = s.bytes(ch)[:size]
        return out
    def check(s):
        files = s.walk(); lost = [c for c in range(2, s.count) if s.table[0][c] & 0x0FFFFFFF and c not in s.used]
        if lost: s.problems.append(f"{len(lost)} clusters belong to nobody")
        return files
if __name__ == "__main__":
    f = Fat(sys.argv[1]); files = f.check()
    if len(sys.argv) > 2: sys.stdout.buffer.write(files[sys.argv[2]])
    else:
        for n, b in files.items(): print(n, "" if b is None else len(b))
        print("problems:", f.problems or "none")
    sys.exit(bool(f.problems))
