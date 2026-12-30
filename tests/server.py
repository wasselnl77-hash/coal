"""Asks examples/server.coal many things at once: python3 tests/server.py PROGRAM"""
import signal, socket, subprocess, sys, threading, time
p = subprocess.Popen([sys.argv[1], "0"], stdout=subprocess.PIPE, text=True)
port = int(p.stdout.readline().strip().rsplit(":", 1)[1])
cpu = lambda: sum(map(int, open(f"/proc/{p.pid}/stat").read().rsplit(")", 1)[1].split()[11:13]))
con = lambda: socket.create_connection(("127.0.0.1", port), 5)
idle = [con() for _ in range(10)]
time.sleep(.2)
ok = [0]
def many(n):
    for _ in range(n):
        s = con(); s.sendall(b"GET /a HTTP/1.1\r\nHost: x\r\n"); s.sendall(b"\r\n"); t = b""
        while b := s.recv(4096): t += b
        assert t.startswith(b"HTTP/1.1 200 OK\r\n") and b"You asked for /a. Visit number" in t, t
        ok[0] += 1; s.close()
t0 = time.time(); ts = [threading.Thread(target=many, args=(1000,)) for _ in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]; took = time.time() - t0
# full house: 6 more, then one that has to wait
more = [con() for _ in range(6)]; time.sleep(.2); late = con(); late.sendall(b"GET /late X\r\n\r\n"); late.settimeout(.3)
try: late.recv(10); print("FAIL server: there is no room, and somebody got in")
except TimeoutError: pass
else: sys.exit(1)
c = cpu(); time.sleep(1); busy = cpu() - c
idle.pop().close(); late.settimeout(3); assert b"/late" in late.recv(4096)
big = idle.pop(); big.sendall(b"x" * 5000); big.settimeout(3)
try: assert big.recv(10) == b""
except ConnectionResetError: pass
rss = [l for l in open(f"/proc/{p.pid}/status") if "VmRSS" in l][0].split()[1]
p.send_signal(signal.SIGINT); assert p.wait(3) == 0
left = p.stdout.read().strip()
assert ok[0] == 8000 and left == "8001 visits", (ok, left)
assert busy < 5, "it is busy although nothing happens"
print(f"ok   a server: 8000 answers to 8 at once, {ok[0] / took:.0f} in a second, {rss} KB")
