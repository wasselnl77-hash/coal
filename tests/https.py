#!/usr/bin/env python3
"""Talks with OpenSSL's server in every way lib/tls.coal knows, and with servers that lie: python3 tests/https.py COAL"""
import http.server, os, pathlib, random, socket, ssl, subprocess, sys, tempfile, threading, time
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
        // Only openssl's own server asks, and it gets 30 letters. Chance can start with a ? too.
        ? long == 30 and t[0] == '?' { "heard \\(t)" -> tls.write }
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
    (d/"x").write_text("subjectAltName=DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\n")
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
    OLD = {"rsa": ["ECDHE-RSA-AES128-GCM-SHA256", "ECDHE-RSA-CHACHA20-POLY1305"], "ec": ["ECDHE-ECDSA-AES128-GCM-SHA256", "ECDHE-ECDSA-CHACHA20-POLY1305"]}
    def context(cert, group, older=False):
        if older:
            x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); x.load_cert_chain(d/(cert+".pem"), d/(cert+".key")); x.maximum_version = ssl.TLSVersion.TLSv1_2
            x.set_ciphers(random.choice(OLD["rsa" if cert == "rsa" else "ec"])); x.set_ecdh_curve(group); return x
        x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); x.load_cert_chain(d/(cert+".pem"), d/(cert+".key")); x.minimum_version = ssl.TLSVersion.TLSv1_3; x.set_ecdh_curve(group); return x
    def everything(c, n):
        b = b""
        while len(b) < n:
            p = c.recv(65536)
            if not p: break
            b += p
        return b
    for k in range(times):
        cert, group = random.choice(list(kinds)), random.choice(["X25519", "prime256v1", "secp384r1"]); older = k % 2 == 1; x = context(cert, group, older)
        up, down = random.choice([0, 1, 999, 1000, 1001, 40000]), os.urandom(random.choice([0, 1, 15, 16, 17, 63, 64, 65, 16383, 16384, 16385, 200000]))
        def serve(c):
            t = x.wrap_socket(c, server_side=True); n = int(everything(t, 8)); b = everything(t, n); t.sendall(down); t.unwrap(); return b
        port, th, box = once(serve); r = talk(port, up); th.join()
        want = (bytes(i % 5000 * 7 & 255 for i in range(up)))
        say(f"{cert} {group} {older} {up} {len(down)} back", (r.returncode, r.stdout), (0, down)); say("what arrived", box[0], want)
    # Each cipher and curve with openssl's own server, which can be told
    for suite in ("TLS_AES_128_GCM_SHA256", "TLS_CHACHA20_POLY1305_SHA256"):
        for group in ("X25519", "P-256", "P-384"):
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
    for suite in OLD["ec"]:
        for group in ("X25519", "P-256", "P-384"):
            for more in ([], ["-verify", "1"], ["-legacy_renegotiation"]):
                s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
                p = subprocess.Popen(["openssl", "s_server", "-accept", str(port), "-cert", "p256.pem", "-key", "p256.key", "-tls1_2", "-cipher", suite, "-groups", group, "-naccept", "1", *more], cwd=d, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                time.sleep(0.3); q = subprocess.Popen([d/"talk", str(port), "30", "localhost"], stdout=subprocess.PIPE, env=env); time.sleep(0.3); p.stdin.write(b"?one\n"); p.stdin.flush(); time.sleep(0.2); p.stdin.write(b"Q\n"); p.stdin.flush()
                got = q.communicate(timeout=30)[0]; said = p.communicate(timeout=30)[0]; say(f"1.2 {suite} {group} {more}", (got[:5], b"heard ?one" in said), (b"?one\n", True))
    # Servers that are not what they say
    x = context("p256", "X25519"); plain = lambda c: (x.wrap_socket(c, server_side=True), 0)[1]
    port, th, _ = once(plain); r = talk(port, 0, "example.com"); th.join(); say("other name", r.stdout, b"this certificate belongs to somebody else, not to example.com")
    port, th, _ = once(lambda c: (context("p256", "X25519", True).wrap_socket(c, server_side=True), 0)[1]); r = talk(port, 0, "example.com"); th.join(); say("other name in 1.2", r.stdout, b"this certificate belongs to somebody else, not to example.com")
    old = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); old.load_cert_chain(d/"p256.pem", d/"p256.key"); old.maximum_version = ssl.TLSVersion.TLSv1_2; old.set_ciphers("AES128-SHA256:ECDHE-ECDSA-AES128-SHA256")
    port, th, _ = once(lambda c: old.wrap_socket(c, server_side=True)); r = talk(port); th.join(); say("old encryption", (r.returncode, r.stdout != b""), (3, True))
    port, th, _ = once(lambda c: (c.recv(5000), c.sendall(b"HTTP/1.1 400 Bad Request\r\n\r\n"))); r = talk(port); th.join(); say("no TLS at all", r.stdout, b"this server does not speak TLS")
    # Somebody in between who changes a byte, cuts it off or sends chance, in either direction and at any time. Either it is
    # noticed, or it was a byte without a meaning and everything arrives as it was.
    noticed = 0
    def meddle(x, change):
        """The server behind, and between them a thread for each direction"""
        secret = os.urandom(3000)
        def serve(c):
            t = x.wrap_socket(c, server_side=True); everything(t, 1008); t.sendall(secret); t.unwrap(); return True
        inner, th1, _ = once(serve)
        def between(c):
            o = socket.create_connection(("127.0.0.1", inner)); o.settimeout(1); c.settimeout(1)
            def pump(a, b, side):
                at = 0
                try:
                    while (p := a.recv(65536)): b.sendall(change(side, at, p)); at += len(p)
                    b.shutdown(socket.SHUT_WR)
                except (OSError, EOFError):
                    for z in (a, b):
                        try: z.shutdown(socket.SHUT_RDWR)
                        except OSError: pass
            t = threading.Thread(target=pump, args=(c, o, 0)); t.start(); pump(o, c, 1); t.join(); o.close()
        port, th2, _ = once(between); r = talk(port, 1000); th2.join(); th1.join(); return r, secret
    for older in (False, True):
        r, secret = meddle(context("p256", "X25519", older), lambda side, at, p: p); say("nobody meddles", (r.returncode, r.stdout), (0, secret))
    for k in range(times * 10):
        older = k % 2 == 1; x = context(random.choice(list(kinds)), random.choice(["X25519", "prime256v1", "secp384r1"]), older); side, where, how = random.choice((0, 1, 1)), random.randrange(random.choice((200, 1500, 5500))), random.randrange(4)
        def change(s, at, p):
            if s != side or not at <= where < at + len(p): return p
            b = bytearray(p); w = where - at
            if how == 0: raise EOFError
            if how == 1: b[w:w] = os.urandom(random.randrange(1, 50))
            else: b[w] ^= 1 << random.randrange(8)
            return bytes(b)
        r, secret = meddle(x, change); count += 1
        if r.returncode == 0 and r.stdout == secret: continue
        noticed += 1
        # What came before the change may be there already, and then the reason
        n = next((n for n in range(min(len(r.stdout), 3000), -1, -1) if r.stdout[:n] == secret[:n]), 0)
        if r.returncode not in (3, 4) or len(r.stdout) == n or b"\n" in r.stdout[n:]: say(f"meddling {older} {side} {where} {how}", (r.returncode, r.stdout[n:], r.stderr), "a reason")
    # Somebody who tells the server that we know nothing newer than 1.2
    weaker = lambda side, at, p: p.replace(b"\0\x2b\0\5\4\3\4\3\3", b"\0\x2b\0\5\4\3\3\3\3") if side == 0 else p
    x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); x.load_cert_chain(d/"p256.pem", d/"p256.key"); r, _ = meddle(x, weaker); say("made weaker", r.stdout, b"somebody on the way wants weaker encryption")
    if noticed < times: say("how often meddling was noticed", noticed, "more")
    # The program `get`: pieces, sizes, moved pages, and never from https back to http
    subprocess.run([coal, "build", pathlib.Path(__file__).resolve().parent.parent/"programs/get.coal", "-o", d/"get"], check=True, stderr=subprocess.DEVNULL); page = bytes(random.choice(b"abc \n") for _ in range(100000)); ports = {}
    class Pages(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def do_GET(self):
            def head(code, **k):
                self.send_response(code)
                for n, v in k.items(): self.send_header(n.replace("_", "-"), v)
                self.end_headers()
            if self.path == "/size": head(200, Content_Length=len(page)); self.wfile.write(page)
            elif self.path == "/pieces":
                head(200, Transfer_Encoding="chunked"); at = 0
                while at < len(page): n = random.randrange(1, 9000); p = page[at:at+n]; self.wfile.write(b"%x\r\n" % len(p) + p + b"\r\n"); at += n
                self.wfile.write(b"0\r\n\r\n")
            elif self.path == "/end": head(200, Connection="close"); self.wfile.write(page); self.close_connection = True
            elif self.path == "/short": head(200, Content_Length=len(page) + 5, Connection="close"); self.wfile.write(page); self.close_connection = True
            elif self.path == "/up": head(301, Location=f"https://127.0.0.1:{ports['s']}/near", Content_Length=0)
            elif self.path == "/near": head(302, Location="size", Content_Length=0)
            elif self.path == "/down": head(302, Location=f"http://127.0.0.1:{ports['p']}/size", Content_Length=0)
            elif self.path == "/round": head(302, Location="/round", Content_Length=0)
            else: head(404, Content_Length=0)
    for name in "ps":
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pages); s.daemon_threads = True; s.handle_error = lambda *a: None; ports[name] = s.server_port
        if name == "s": s.socket = context("p256", "X25519").wrap_socket(s.socket, server_side=True)
        threading.Thread(target=s.serve_forever, daemon=True).start()
    def get(name, path): r = subprocess.run([d/"get", f"{dict(p='http', s='https')[name]}://127.0.0.1:{ports[name]}{path}"], capture_output=True, env=env, timeout=60); return r.returncode, r.stdout, r.stderr
    for name in "ps":
        for path in ("/size", "/pieces"): say(f"get {name} {path}", get(name, path), (0, page, b""))
        # Python's server hangs up without a goodbye. Without a length, nobody can say then whether that was all.
        code, out, _ = get(name, "/end"); say("until the end", (code, out == page), (0 if name == "p" else 1, True))
        code, out, _ = get(name, "/short"); say("cut off", (code, out == page), (1, True)); say("not there", get(name, "/no"), (1, b"", b"the server says 404\n")); say("round and round", get(name, "/round"), (1, b"", b"the server says 302\n"))
    say("moved to https", get("p", "/up"), (0, page, b"")); code, out, why = get("s", "/down"); say("back to http", (code, out, why[:40]), (1, b"", b"this leads to a place without encryption:"[:40]))
print(f"{count} conversations, {bad} wrong"); sys.exit(bad > 0)
