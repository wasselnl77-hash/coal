"""coal watch, coal bench, coal doc and coal test with a folder: python3 tests/extras.py COAL"""
import os, signal, subprocess, sys, tempfile, time

coal = os.path.abspath(sys.argv[1])
t = tempfile.mkdtemp()


def put(name, text):
    os.makedirs(os.path.dirname(f"{t}/{name}"), exist_ok=True)
    open(f"{t}/{name}", "w").write(text)


def must(ok, what, more=""):
    if not ok: print("FAIL extras:", what, more); sys.exit(1)


def run(*argv):
    r = subprocess.run([coal, *argv], cwd=t, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


put("part.coal", 'word:text = "one"\n')
put("main.coal", '<- io { Out }\n<- part { word }\n#Main(linux) {\n    +out = Out(linux @ 1)\n    "\\(word) \\(linux.args[0])\\n" -> out\n    ? word == "stay" { ?? linux.clock.ms == 0 }\n}\n')
log = open(f"{t}/log", "w+")
p = subprocess.Popen([coal, "watch", "main.coal", "x"], cwd=t, stdout=log, stderr=subprocess.DEVNULL, start_new_session=True)


def until(text, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        if open(f"{t}/log").read() == text: return
        time.sleep(0.05)
    os.killpg(p.pid, signal.SIGKILL)
    must(False, "watch", (open(f"{t}/log").read(), text))


until("one x\n"); time.sleep(0.5); put("part.coal", 'word:text = "stay"\n'); until("one x\nstay x\n")
# This one never ends by itself, so it has to be ended, and a mistake in between changes nothing
put("part.coal", 'word:text = \n'); time.sleep(1.2); must(p.poll() is None, "it stopped at a mistake")
left = subprocess.run(["pgrep", "-g", str(p.pid), "-f", "coal/main-"], capture_output=True, text=True).stdout.split()
must(left == [], "the old program still runs", left)
put("part.coal", 'word:text = "three"\n'); until("one x\nstay x\nthree x\n")
os.killpg(p.pid, signal.SIGINT); must(p.wait(3) != 0, "Ctrl-C ends it")

code, out, err = run("bench", "main.coal", "x"); must(code == 0 and "fastest" in out and "usually" in out and "three" not in out, "bench", (code, out, err))
put("bad.coal", "#Main(linux) { !! 3 }\n"); code, out, err = run("bench", "bad.coal"); must(code == 1 and "ended with a mistake" in err, "bench of something broken", err)

put("all/a.coal", 'test "a" { must 1 == 1 }\n'); put("all/deep/b.coal", '// b\ntest "b" { must 2 == 2 }\n'); put("all/packages/c/c.coal", 'test "c" { must 1 == 2 }\n'); put("all/none.coal", "x = 1\n")
code, out, err = run("test", "all"); must(code == 0 and "all 2 files are fine" in err, "a folder", (out, err))
put("all/deep/b.coal", 'test "b" { must 2 == 1 }\n'); code, out, err = run("test", "all"); must(code == 1 and "1 of 2 files failed: all/deep/b.coal" in err, "a folder with a failure", (out, err))
code, out, err = run("test", "all/packages"); must(code == 0 or "FAIL" in out, "asking for the packages")

code, out, err = run("doc"); must(code == 0 and "\npicture   Pictures" in out and max(map(len, out.split("\n"))) < 170, "the list of modules", out)
code, out, err = run("doc", "many"); must(code == 0 and "#Many[" in out and "\n    // " in out, "one module", out)
code, out, err = run("doc", "nothing"); must(code == 1 and "no module called nothing" in err, "no module", err)
print("ok   watch, bench, doc and testing a folder")
subprocess.run(["rm", "-r", t])
