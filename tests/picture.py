"""Reads PNG files of every kind with Coal and compares them with what ImageMagick sees. Then damages them."""
import random, subprocess, sys, tempfile, os

coal = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
seed = int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(10**6)
rnd = random.Random(seed)
t = tempfile.mkdtemp()
tool = f"{t}/picture"
subprocess.run([coal, "build", f"{here}/picture.coal", "-o", tool], check=True, stderr=subprocess.DEVNULL)


def run(cmd, data=b""):
    return subprocess.run(cmd, input=data, capture_output=True, timeout=30)


def seen(png):
    r = run(["convert", "png:-", "-depth", "8", "-colorspace", "sRGB", "rgba:-"], png)
    assert r.returncode == 0, r.stderr
    return r.stdout


KINDS = ["png24", "png32", "png8", "png48", "png64", "png00"]
made = []
for k in range(60):
    w, h = rnd.randrange(1, 70), rnd.randrange(1, 50)
    kind = rnd.choice(KINDS)
    extra = rnd.choice([[], ["-interlace", "PNG"]])
    look = rnd.choice([[], ["-colorspace", "Gray"], ["-monochrome"], ["-colors", "4"], ["-colors", "13"], ["-colorspace", "Gray", "-depth", "2"],
                       ["-colorspace", "Gray", "-depth", "4"], ["-colorspace", "Gray", "-depth", "16"]])
    alpha = rnd.choice([[], ["-alpha", "set", "-channel", "A", "-evaluate", "multiply", "0.6", "+channel"], ["-transparent", "red"]])
    r = run(["convert", "-size", f"{w}x{h}", "-seed", str(rnd.randrange(9999)), rnd.choice(["plasma:", "plasma:red-blue", "gradient:red-yellow", "xc:red"]),
             *look, *alpha, *extra, "-quality", str(rnd.randrange(0, 100)), f"{kind}:-"])
    if r.returncode != 0:
        continue
    made.append(r.stdout)
kinds = set()
for png in made:
    kinds.add((png[24], png[25], png[28]))
    want = seen(png)
    for data in (png, run([tool, "again"], png).stdout):
        got = run([tool], data)
        head, _, rows = got.stdout.partition(b"\n")
        w, h = map(int, head.split())
        assert len(rows) == w * h * 4 == len(want), (got.stderr, head, len(want))
        for i in range(0, len(rows), 4):
            a, b = rows[i:i + 4], want[i:i + 4]
            # Colors of dots that are not there mean nothing, and 16 bits are cut off, not rounded.
            if a[3] == 0 and b[3] == 0:
                continue
            if max(abs(x - y) for x, y in zip(a, b)) > 1:
                open("/tmp/coal-bad.png", "wb").write(png)
                sys.exit(f"FAIL picture (seed {seed}): kind {png[24:29]}, byte {i}: {list(a)}, but {list(b)} is right")
for n in range(400):
    b = bytearray(rnd.choice(made))
    for _ in range(rnd.randrange(1, 4)):
        b[rnd.randrange(len(b))] = rnd.randrange(256)
    r = run([tool], bytes(b[:rnd.randrange(len(b))] if rnd.random() < .3 else b))
    if r.returncode not in (0, 1) or b"past the end" in r.stderr or b"divides" in r.stderr:
        sys.exit(f"FAIL damaged picture (seed {seed}): {r.returncode} {r.stderr}")
assert len(kinds) >= 8, kinds
print(f"ok   {len(made)} pictures of {len(kinds)} kinds")
subprocess.run(["rm", "-r", t])
