"""A pretend sound server: checks what examples/sound.coal says to it, and that every sample arrives."""
import math, os, random, socket, struct, subprocess, sys, tempfile, threading, wave

tool = sys.argv[1]
t = tempfile.mkdtemp()
os.mkdir(f"{t}/pulse")
listener = socket.socket(socket.AF_UNIX)
listener.bind(f"{t}/pulse/native")
listener.listen()
heard = {}


def full(c, n):
    b = b""
    while len(b) < n:
        p = c.recv(n - len(b))
        if not p:
            raise EOFError
        b += p
    return b


def num(n):
    return b"L" + struct.pack(">I", n)


def frame(body, channel=0xFFFFFFFF):
    return struct.pack(">IIIII", len(body), channel, 0, 0, 0) + body


def serve(c, mic):
    got, credit, spec = b"", 0, None
    rnd = random.Random(1)
    try:
        while True:
            size, channel, _, _, flags = struct.unpack(">IIIII", full(c, 20))
            body = full(c, size)
            if channel != 0xFFFFFFFF:
                assert channel == 7 and size <= credit and size % 2 == 0, (channel, size, credit)
                credit -= size
                got += body
                if credit < 3000:
                    more = rnd.randrange(1, 4000) * 2
                    credit += more
                    c.sendall(frame(num(61) + num(0xFFFFFFFF) + num(7) + num(more)))
                continue
            what, tag = struct.unpack(">xIxI", body[:10])
            rest = body[10:]
            ok = num(2) + num(tag)
            if what == 8:
                assert rest[:5] == num(13) and rest[5:10] == b"x" + struct.pack(">I", 256) and len(rest) == 266
                c.sendall(frame(ok + num(35)))
            elif what == 9:
                assert rest == b"Ptapplication.name\0" + num(5) + b"x" + struct.pack(">I", 5) + b"Coal\0N", rest
                c.sendall(frame(ok + num(1)))
            elif what in (3, 5):
                fmt, ch, rate = struct.unpack(">xBBI", rest[:7])
                assert fmt == 3 and rest[7:9] == b"m" + bytes([ch]) and len(rest[9:9 + ch]) == ch
                spec = (ch, rate)
                if what == 3:
                    credit = 5000
                    # Something nobody asked for comes in between
                    c.sendall(frame(num(86) + num(0xFFFFFFFF) + num(7)) + frame(ok + num(7) + num(3) + num(credit) + num(1) * 4))
                else:
                    c.sendall(frame(ok + num(7) + num(3) + num(1) * 2))
                    at = 0
                    while at < len(mic):
                        n = rnd.randrange(1, 9000)
                        c.sendall(frame(mic[at:at + n], 7))
                        at += n
            elif what == 12:
                assert rest == num(7)
                heard["sound"] = (spec, got)
                c.sendall(frame(ok))
            else:
                raise AssertionError(what)
    except (EOFError, OSError):
        pass
    except AssertionError as e:
        heard["wrong"] = repr(e)
        c.close()


def run(*args, mic=b""):
    heard.clear()
    threading.Thread(target=lambda: serve(listener.accept()[0], mic), daemon=True).start()
    r = subprocess.run([tool, *args], env={"XDG_RUNTIME_DIR": t, "HOME": t}, capture_output=True, timeout=30)
    assert "wrong" not in heard, heard
    return r


r = run("beep")
assert r.returncode == 0, r.stderr
(spec, got) = heard["sound"]
s = struct.unpack(f"<{len(got) // 2}h", got)
assert spec == (1, 48000) and len(s) == 48000 * 600 // 1000 and max(s) == 9000 or max(s) == 8999, (spec, len(s), max(s))
ups = sum(1 for a, b in zip(s[:7200], s[1:7200]) if a < 0 <= b)
assert abs(ups - 66) <= 1, ups

data = random.randbytes(300_000)
with wave.open(f"{t}/a.wav", "wb") as w:
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(44100)
    w.writeframes(data)
r = run("play", f"{t}/a.wav")
assert r.returncode == 0 and heard["sound"] == ((2, 44100), data), (r, heard.get("sound", [0])[0])

r = run("record", f"{t}/b.wav", mic=data * 2)
assert r.returncode == 0, r.stderr
with wave.open(f"{t}/b.wav") as w:
    assert w.getparams()[:3] == (1, 2, 48000)
    back = w.readframes(10**9)
    assert len(back) >= 480000 and (data * 2).startswith(back), len(back)
os.remove(f"{t}/pulse/native")
r = subprocess.run([tool, "beep"], env={"XDG_RUNTIME_DIR": t}, capture_output=True, timeout=30)
assert r.returncode == 1 and b"there is no sound server here" in r.stderr, r
print("ok   playing and recording")
subprocess.run(["rm", "-r", t])
