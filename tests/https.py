#!/usr/bin/env python3
"""Talks with OpenSSL's server in every way lib/tls.coal knows, and with servers that lie: python3 tests/https.py COAL"""
import hashlib, os, pathlib, random, socket, ssl, subprocess, sys, tempfile, threading, time
coal = str(pathlib.Path(sys.argv[1]).resolve()); times = int(sys.argv[2]) if len(sys.argv) > 2 else 25
TALK = '''<- tls { Tls }
<- os { Socket, ip_number }
<- io { Out }
<- num { number }
// Says how many bytes there are, sends them, and gives back everything that comes
#Main(linux) {
    +out = Out(linux @ 1)
    +socket = Socket(linux)
    +tls = Tls(linux, socket)
    +long = linux.args[1] -> number
    (1, "127.0.0.1" -> ip_number, linux.args[0] -> number) -> socket.open
    linux.args[2] -> tls.start ! why {
        why -> out
        !! 3
    }
    +letters:u8[5000] = 0
    *i : 5000 { i * 7 & 255 -> u8 -> letters[i] }
    "\\(long:08)" -> tls.write
    +left = long
    * left > 0 {
        +n = left < 5000 ? left ! 5000
        letters[0..n] -> tls.write
        left - n -> left
    }
    * {
        +t = tls.read ! why {
            why -> out
            !! 4
        }
        ? t == "" { leave }
        t -> out
        ? t[0] == '?' { "heard \\(t)" -> tls.write }
    }
    -> tls.finish
}
'''
bad = count = 0
def say(name, got, want):
    global bad, count
    count += 1
    if got != want: bad += 1; print(f"FAIL {name}: {str(got)[:200]!r} instead of {str(want)[:200]!r}")
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    def openssl(*a): subprocess.run(["openssl", *map(str, a)], check=True, capture_output=True, cwd=d)
    (d/"talk.coal").write_text(TALK); subprocess.run([coal, "build", d/"talk.coal", "-o", d/"talk"], check=True, stderr=subprocess.DEVNULL)
    openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "ca.key", "-out", "ca.pem", "-subj", "/CN=Root", "-days", "9", "-addext", "keyUsage=critical,keyCertSign")
    (d/"x").write_text("subjectAltName=DNS:localhost\nextendedKeyUsage=serverAuth\n")
    kinds = {"p256": ("EC", "ec_paramgen_curve:P-256"), "p384": ("EC", "ec_paramgen_curve:P-384"), "rsa": ("RSA", "rsa_keygen_bits:3072")}
    for n, (k, o) in kinds.items():
        openssl("genpkey", "-algorithm", k, "-pkeyopt", o, "-out", n+".key"); openssl("req", "-new", "-key", n+".key", "-subj", "/CN=x", "-out", "r")
        openssl("x509", "-req", "-in", "r", "-CA", "ca.pem", "-CAkey", "ca.key", "-days", "8", "-extfile", "x", "-out", n+".pem")
        (d/(n+".pem")).write_text((d/(n+".pem")).read_text() + (d/"ca.pem").read_text())
    env = dict(os.environ, SSL_CERT_FILE=str(d/"ca.pem"))
    def once(handler):
        """A server for one visitor, in the background"""
        s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(1); box = []
        def run():
            c, _ = s.accept(); c.settimeout(20)
            try: box.append(handler(c))
            except Exception as e: box.append(e)
            finally: c.close(); s.close()
        t = threading.Thread(target=run); t.start(); return s.getsockname()[1], t, box
    def talk(port, size=0, name="localhost"): return subprocess.run([d/"talk", str(port), str(size), name], capture_output=True, env=env, timeout=60)
    def context(cert, group):
        x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); x.load_cert_chain(d/(cert+".pem"), d/(cert+".key")); x.minimum_version = ssl.TLSVersion.TLSv1_3; x.set_ecdh_curve(group); return x
    def everything(c, n):
        b = b""
        while len(b) < n:
            p = c.recv(65536)
            if not p: break
            b += p
        return b
    for k in range(times):
        cert, group = random.choice(list(kinds)), random.choice(["X25519", "prime256v1"]); x = context(cert, group)
        up, down = random.choice([0, 1, 999, 1000, 1001, 40000]), os.urandom(random.choice([0, 1, 15, 16, 17, 63, 64, 65, 16383, 16384, 16385, 200000]))
        def serve(c):
            t = x.wrap_socket(c, server_side=True); n = int(everything(t, 8)); b = everything(t, n); t.sendall(down); t.unwrap(); return b
        port, th, box = once(serve); r = talk(port, up); th.join()
        want = (bytes(i % 5000 * 7 & 255 for i in range(up)))
        say(f"{cert} {group} {up} {len(down)} back", (r.returncode, r.stdout), (0, down)); say("what arrived", box[0], want)
    # Each cipher and curve with openssl's own server, which can be told
    for suite in ("TLS_AES_128_GCM_SHA256", "TLS_CHACHA20_POLY1305_SHA256"):
        for group in ("X25519", "P-256"):
            for more in ([], ["-verify", "1"]):
                s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
                p = subprocess.Popen(["openssl", "s_server", "-accept", str(port), "-cert", "p256.pem", "-key", "p256.key", "-tls1_3", "-ciphersuites", suite, "-groups", group, "-naccept", "1", *more], cwd=d, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                time.sleep(0.3); q = subprocess.Popen([d/"talk", str(port), "30", "localhost"], stdout=subprocess.PIPE, env=env)
                # K asks for new keys on both sides, k only for the server's, in the middle of it
                for line in (b"?one\n", b"K\n", b"?two\n", b"k\n", b"?three\n", b"K\n", b"?four\n", b"Q\n"): time.sleep(0.15); p.stdin.write(line); p.stdin.flush()
                got = q.communicate(timeout=30)[0]; said = p.communicate(timeout=30)[0]
                # OpenSSL's server hangs up without a goodbye, and that has to be noticed
                say(f"{suite} {group} {more}", got, b"?one\n?two\n?three\n?four\nthe connection was cut off")
                say("what it heard", [n for n in (b"one", b"two", b"three", b"four") if b"heard ?" + n not in said], [])
    # Servers that are not what they say
    x = context("p256", "X25519"); plain = lambda c: (x.wrap_socket(c, server_side=True), 0)[1]
    port, th, _ = once(plain); r = talk(port, 0, "example.com"); th.join(); say("other name", r.stdout, b"this certificate belongs to somebody else, not to example.com")
    old = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); old.load_cert_chain(d/"p256.pem", d/"p256.key"); old.maximum_version = ssl.TLSVersion.TLSv1_2
    port, th, _ = once(lambda c: old.wrap_socket(c, server_side=True)); r = talk(port); th.join(); say("old encryption", (r.returncode, r.stdout != b""), (3, True))
    port, th, _ = once(lambda c: (c.recv(5000), c.sendall(b"HTTP/1.1 400 Bad Request\r\n\r\n"))); r = talk(port); th.join(); say("no TLS at all", r.stdout, b"this server does not speak TLS")
    # Somebody in between who changes one byte, cuts it off, or sends chance
    for k in range(times * 4):
        def between(c):
            a, b = ssl.MemoryBIO(), ssl.MemoryBIO(); t = x.wrap_bio(a, b, server_side=True); a.write(c.recv(5000))
            try: t.do_handshake()
            except ssl.SSLWantReadError: pass
            f = bytearray(b.read()); how = k % 4
            if how == 0: f[random.randrange(len(f))] ^= 1 << random.randrange(8)
            elif how == 1: f = f[:random.randrange(len(f))]
            elif how == 2: f = f[:random.randrange(len(f))] + os.urandom(random.randrange(1, 300))
            else:
                # Everything right until there is content, and then one wrong bit
                c.sendall(f); a.write(c.recv(5000)); t.do_handshake(); t.write(b"x" * 100); f = bytearray(b.read()); f[-random.randrange(1, 117)] ^= 4
            c.sendall(f); c.shutdown(socket.SHUT_WR)
            try:
                while c.recv(5000): pass
            except OSError: pass
            return how
        port, th, box = once(between); r = talk(port); th.join()
        # The unused bytes of the hello and the version in a header are allowed to be anything
        if r.returncode not in (3, 4) or not r.stdout or b"x" * 5 in r.stdout: say(f"changed on the way ({box})", (r.returncode, r.stdout, r.stderr), "a reason")
        else: count += 1
print(f"{count} conversations, {bad} wrong"); sys.exit(bad > 0)
