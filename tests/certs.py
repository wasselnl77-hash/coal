#!/usr/bin/env python3
"""Lets OpenSSL make keys, certificates and signatures, good and bad ones, and checks what lib/cert.coal says: python3 tests/certs.py COAL"""
import base64, os, pathlib, random, subprocess, sys, tempfile, time
coal = str(pathlib.Path(sys.argv[1]).resolve())
CHECK = '''<- cert { Trust }
<- io { Out, Whole }
<- num { number }
#Main(linux) {
    +out = Out(linux @ 1)
    +list = Whole[100000](linux @ linux.args[0])
    +t = Trust(linux)
    (list.all, linux.args[1], linux.args[2] -> number, true) -> t.check ! why {
        why -> out
        !! 1
    }
    "good" -> out
}
'''
SIGN = '''<- cert { Signatures }
<- io { Out, Whole }
<- num { number }
#Main(linux) {
    +out = Out(linux @ 1)
    +key = Whole[10000](linux @ linux.args[0])
    +message = Whole[100000](linux @ linux.args[1])
    +sign = Whole[10000](linux @ linux.args[2])
    +s = Signatures()
    "\\((key.all, linux.args[3] -> number, message.all, sign.all) -> s.real ! false)" -> out
}
'''
bad = count = 0
def say(name, got, want):
    global bad, count
    count += 1
    if got != want: bad += 1; print(f"FAIL {name}: {got!r} instead of {want!r}")
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    def ssl(*a, **k): return subprocess.run(["openssl", *map(str, a)], check=True, capture_output=True, cwd=d, **k).stdout
    for n, t in (("check", CHECK), ("sign", SIGN)):
        (d/f"{n}.coal").write_text(t); subprocess.run([coal, "build", d/f"{n}.coal", "-o", d/n], check=True, stderr=subprocess.DEVNULL)
    KEYS = {"rsa2048": ("RSA", "rsa_keygen_bits:2048"), "rsa3072": ("RSA", "rsa_keygen_bits:3072"), "rsa4096": ("RSA", "rsa_keygen_bits:4096"),
            "rsa2056": ("RSA", "rsa_keygen_bits:2056"), "p256": ("EC", "ec_paramgen_curve:P-256"), "p384": ("EC", "ec_paramgen_curve:P-384")}
    for n, (kind, opt) in KEYS.items():
        ssl("genpkey", "-algorithm", kind, "-pkeyopt", opt, "-out", n+".key"); ssl("pkey", "-in", n+".key", "-pubout", "-outform", "DER", "-out", n+".pub")
    # Signatures alone
    for n in KEYS:
        for h, code in (("sha256", 4), ("sha384", 5), ("sha512", 6)):
            for pss in ((False, True) if n[0] == "r" else (False,)):
                for size in (0, 55, 56, 1000):
                    (d/"m").write_bytes(os.urandom(size))
                    more = ["-sigopt", "rsa_padding_mode:pss", "-sigopt", "rsa_pss_saltlen:digest"] if pss else []
                    ssl("dgst", "-"+h, "-sign", n+".key", *more, "-out", "s", "m"); how = 0x800 + code if pss else code << 8 | (1 if n[0] == "r" else 3)
                    ask = lambda: subprocess.run([d/"sign", n+".pub", "m", "s", str(how)], capture_output=True, text=True, cwd=d).stdout
                    say(f"{n} {h} {'pss' if pss else ''} {size}", ask(), "true")
                    if size != 55: continue
                    good, text = (d/"s").read_bytes(), (d/"m").read_bytes()
                    for where in (4, len(good)//2, len(good)-1):
                        b = bytearray(good); b[where] ^= 1 << random.randrange(8); (d/"s").write_bytes(b); say(f"{n} {h} changed signature", ask(), "false")
                    (d/"s").write_bytes(good[:-1]); say(f"{n} {h} short signature", ask(), "false")
                    (d/"s").write_bytes(good); b = bytearray(text); b[7] ^= 1; (d/"m").write_bytes(b); say(f"{n} {h} changed text", ask(), "false")
    # Chains: a root in the list, one in the middle, and a server
    now = int(time.time()) + 600
    def cert(name, key, by=None, bykey=None, ca=False, names="DNS:example.com,DNS:*.example.org,IP:10.1.2.3", h="sha256", days=30, extra="", serial=None):
        ssl("req", "-new", "-key", key+".key", "-subj", f"/O=Coal test/CN={name}", "-out", "r")
        (d/"x").write_text(("basicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign\n" if ca else f"basicConstraints=CA:FALSE\nsubjectAltName={names}\nextendedKeyUsage=serverAuth\n") + extra)
        sign = ["-CA", by+".pem", "-CAkey", bykey+".key"] if by else ["-signkey", key+".key"]
        ssl("x509", "-req", "-in", "r", *sign, "-set_serial", str(serial or random.getrandbits(60)), "-days", days, "-"+h, "-extfile", "x", "-out", name+".pem")
        return ssl("x509", "-in", name+".pem", "-outform", "DER")
    pack = lambda *certs: b"".join(len(c).to_bytes(3, "big") + c + b"\0\0" for c in certs)
    def judge(what, want, certs, host="example.com", when=now, trust="root", env=None):
        (d/"list").write_bytes(pack(*certs))
        r = subprocess.run([d/"check", "list", host, str(when)], capture_output=True, text=True, cwd=d, env=dict(os.environ, SSL_CERT_FILE=str(d/(trust+".pem")))); say(what, r.stdout, want)
    nobody = "nobody this system trusts has signed the certificate of the server"; run_out = "the certificate of the server has run out"
    for root in KEYS:
        for mid in ("p256", "p384", "rsa2048"):
            h = random.choice(["sha256", "sha384", "sha512"])
            cert("root", root, ca=True, h=h, days=90); m = cert("middle", mid, "root", root, ca=True, h=h, days=60); s = cert("server", "p256", "middle", mid)
            judge(f"{root} {mid} {h}", "good", [s, m]); judge("the root sent along, too", "good", [s, m, ssl("x509", "-in", "root.pem", "-outform", "DER")])
    judge("other name", "this certificate belongs to somebody else, not to example.net", [s, m], "example.net")
    judge("name with a star", "good", [s, m], "www.example.org"); judge("two in front", "this certificate belongs to somebody else, not to a.b.example.org", [s, m], "a.b.example.org")
    judge("number", "good", [s, m], "10.1.2.3"); judge("other number", "this certificate belongs to somebody else, not to 10.1.2.4", [s, m], "10.1.2.4")
    judge("later", run_out, [s, m], when=now + 31*86400); judge("before", "the certificate of the server is not valid yet, or the clock here is wrong", [s, m], when=now - 86400*2)
    judge("nobody in the middle", nobody, [s]); judge("only the one in the middle is too old", nobody, [cert("late", "p256", "middle", mid, days=300), m], when=now + 70*86400)
    cert("stranger", "rsa2048", ca=True); judge("strange root", nobody, [s, m], trust="stranger")
    cert("root2", "rsa3072", ca=True); (d/"both.pem").write_text((d/"root2.pem").read_text() + "\nsome words\n" + (d/"root.pem").read_text()); judge("second in the list", "good", [s, m], trust="both")
    fake = cert("server2", "p384", "middle", mid); b = bytearray(s); i = b.index(b"example.com"); b[i:i+11] = b"exbmple.com"; judge("changed name inside", nobody, [bytes(b), m], "exbmple.com")
    # A server that plays being a signer
    plain = cert("plain", "p384", "middle", mid); evil = cert("evil", "p256", "plain", "p384", names="DNS:bank.com"); judge("signed by a server", nobody, [evil, plain, m], "bank.com")
    judge("not for servers", "this certificate is not for servers", [cert("mail", "p256", "middle", mid, extra="").replace(b"\x2b\x06\x01\x05\x05\x07\x03\x01", b"\x2b\x06\x01\x05\x05\x07\x03\x04"), m])
    judge("a rule nobody knows", "this certificate is not for servers", [cert("odd", "p256", "middle", mid, extra="1.2.3.4=critical,ASN1:UTF8String:x\n"), m])
    judge("right at the root", "good", [cert("direct", "p256", "root", root)])
    # Random damage must never be good and never crash
    for k in range(1500):
        b = bytearray(pack(s, m)); top = len(s) - 80
        for _ in range(rnd := random.choice((1, 1, 2, 5))): b[random.randrange(3, top)] = random.randrange(256)
        if bytes(b) == pack(s, m): continue
        (d/"list").write_bytes(b if k % 5 else b[:random.randrange(len(b))]); r = subprocess.run([d/"check", "list", "example.com", str(now)], capture_output=True, text=True, cwd=d, env=dict(os.environ, SSL_CERT_FILE=str(d/"root.pem")))
        if r.returncode != 1 or r.stdout in ("", "good"): say("damage", (r.returncode, r.stdout, r.stderr), "a reason"); (pathlib.Path(tempfile.gettempdir())/"coal-damage").write_bytes((d/"list").read_bytes())
        else: count += 1
print(f"{count} signatures and certificates judged, {bad} wrong"); sys.exit(bad > 0)
