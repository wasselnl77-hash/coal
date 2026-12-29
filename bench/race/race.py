"""Starts both programs together on two physical cores, swaps the cores each round, counts wins."""
import os, statistics, time, filecmp
def cores():
    seen = {}
    for c in sorted(os.sched_getaffinity(0)):
        seen.setdefault(open(f"/sys/devices/system/cpu/cpu{c}/topology/core_id").read(), c)
    return list(seen.values())[-2:]
A, B = cores()
def start(exe, core, out, gate):
    pid = os.fork()
    if pid == 0:
        os.sched_setaffinity(0, {core}); fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC); os.dup2(fd, 1)
        while time.perf_counter_ns() < gate: pass
        os.execv(exe, [exe])
    return pid
def race(name, rounds, c="c"):
    t = {"coal": [], "c": []}; wins = {"coal": 0, "c": 0}
    for r in range(rounds):
        gate = time.perf_counter_ns() + 5_000_000
        order = [("coal", A), ("c", B)] if r % 2 else [("c", A), ("coal", B)]
        pids = {start(f"./{name}_{c if w == 'c' else w}", core, f"/dev/shm/race_{w}", gate): w for w, core in order}
        for i in range(2):
            pid, status = os.wait(); now = time.perf_counter_ns()
            assert status == 0, "a program failed"
            t[pids[pid]].append((now - gate) / 1e6)
            if i == 0: wins[pids[pid]] += 1
    assert filecmp.cmp("/dev/shm/race_coal", "/dev/shm/race_c", shallow=False), "different output"
    print(f"{name} against {c}: ours {wins['coal']} wins, median {statistics.median(t['coal']):.2f} ms | C {wins['c']} wins, median {statistics.median(t['c']):.2f} ms")
race("many", 20); race("many", 20, "cstatic"); race("once", 2000); race("once", 2000, "cstatic")
for w in ("coal", "c"): os.remove(f"/dev/shm/race_{w}")
