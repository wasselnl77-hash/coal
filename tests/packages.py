"""Fetches packages from git repositories in a temporary folder: python3 tests/packages.py COAL"""
import os, re, subprocess, sys, tempfile

coal = os.path.abspath(sys.argv[1])
t = tempfile.mkdtemp()
env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org", "GIT_CONFIG_GLOBAL": "/dev/null"}


def sh(folder, *argv):
    r = subprocess.run(argv, cwd=f"{t}/{folder}", env=env, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def put(path, text):
    os.makedirs(os.path.dirname(f"{t}/{path}"), exist_ok=True)
    open(f"{t}/{path}", "w").write(text)


def save(folder, tag=None):
    if not os.path.exists(f"{t}/{folder}/.git"): sh(folder, "git", "init", "-q")
    sh(folder, "git", "add", "."); assert sh(folder, "git", "commit", "-qm", "x")[0] == 0
    if tag: sh(folder, "git", "tag", tag)


def must(got, code, *words):
    if got[0] != code or any(w not in got[1] for w in words):
        print("FAIL packages:", got, "expected", code, words); sys.exit(1)


put("helper/helper.coal", "plus <- x:u64 = x + 1\n"); save("helper")
put("fast-maps/.gitignore", "packages\n")
must(sh("fast-maps", coal, "get", f"{t}/helper"), 0, "got helper", "<- helper { plus }")
put("fast-maps/fast_maps.coal", "<- helper { plus }\n<- parts/deep { deep }\ntwice <- x:u64 = ((x -> plus) -> plus) * (1 -> deep)\n")
put("fast-maps/parts/deep.coal", "deep <- x:u64 = x * 10\n")
put("fast-maps/run.sh", "echo bad\n"); put("fast-maps/README.md", "hi\n"); put("fast-maps/.hidden/x.coal", "")
os.symlink("/etc/passwd", f"{t}/fast-maps/README")
save("fast-maps", "v1.0"); put("fast-maps/parts/deep.coal", "deep <- x:u64 = x * 100\n"); save("fast-maps")
put("app/src/main.coal", '<- fast_maps { twice }\n<- fast_maps/parts/deep { deep }\n<- io { Out }\n#Main(linux) {\n    +out = Out(linux @ 1)\n    "\\(5 -> twice) \\(5 -> deep)\\n" -> out\n}\n')
go = lambda: sh("app", coal, "run", "src/main.coal")
must(go(), 1, "there is no module called fast_maps")
must(sh("app", coal, "get", f"{t}/fast-maps@v1.0"), 0, "got fast_maps", "got helper", "<- fast_maps/parts/deep { deep }")
must(go(), 0, "70 50\n"); must(sh("app/src", coal, "run", "main.coal"), 0, "70 50\n"); must(sh("", coal, "run", "app/src/main.coal"), 0, "70 50\n")
have = sorted(os.path.relpath(os.path.join(a, f), f"{t}/app/packages") for a, _, fs in os.walk(f"{t}/app/packages") for f in fs)
assert [f for f in have if "run.sh" in f or ".git" in f or "hidden" in f] == [], have
assert not any(os.path.islink(f"{t}/app/packages/{f}") for f in have), have
must(sh("app", coal, "get", f"{t}/fast-maps"), 0, "got fast_maps"); must(go(), 0, "700 500\n")
must(sh("app", coal, "get", f"{t}/fast-maps@v1.0"), 0); must(go(), 0, "70 50\n")

# Somebody changes a package here
open(f"{t}/app/packages/fast_maps/parts/deep.coal", "a").write("// x\n")
must(go(), 1, "main.coal:1:1: packages/fast_maps was changed")
must(sh("app", coal, "get"), 0, "got fast_maps"); must(go(), 0, "70 50\n")
subprocess.run(["rm", "-r", f"{t}/app/packages"])
must(go(), 1, "is not here yet"); must(sh("app", coal, "get"), 0, "got fast_maps", "got helper"); must(go(), 0, "70 50\n")

# Or there where it comes from: the tag now means something else, but the lock names the commit
subprocess.run(["rm", "-r", f"{t}/app/packages"]); sh("fast-maps", "git", "tag", "-f", "v1.0")
must(sh("app", coal, "get"), 0); must(go(), 0, "70 50\n")
lock = open(f"{t}/app/coal.lock").read()
wrong = re.sub(r"(?m)^(fast_maps .* )(.)(.{63})$", lambda m: m[1] + ("1" if m[2] == "0" else "0") + m[3], lock); assert wrong != lock
open(f"{t}/app/coal.lock", "w").write(wrong); subprocess.run(["rm", "-r", f"{t}/app/packages/fast_maps"])
must(sh("app", coal, "get"), 1, "is not what coal.lock says"); assert not os.path.exists(f"{t}/app/packages/fast_maps")
open(f"{t}/app/coal.lock", "w").write(lock)

for source in ("../x", "a/b;c", "--upload-pack=x/y", "ext::sh/x", "a/../../b", "thing"): must(sh("app", coal, "get", source), 1, "is not a source")
must(sh("app", coal, "get", f"{t}/helper", "io"), 1, "already is a module of the library")
must(sh("app", coal, "get", f"{t}/helper", "../x"), 1, "cannot be the name")
must(sh("app", coal, "get", f"{t}/helper@nope"), 1, "has no nope")
must(sh("app", coal, "get", f"{t}/helper", "fast_maps"), 1, "already comes from")
must(sh("app", coal, "drop", "nothing"), 1, "no package called nothing")
must(sh("app", coal, "drop", "fast_maps"), 0); assert not os.path.exists(f"{t}/app/packages/fast_maps") and "fast_maps" not in open(f"{t}/app/coal.lock").read()
os.mkdir(f"{t}/none"); must(sh("none", coal, "get"), 1, "there is no coal.lock here")
# What git would fetch from the internet: it is told to look into this folder instead
put("gitconfig", f'[url "{t}/helper"]\n    insteadOf = https://example.org/somebody/coal-helper\n'); env["GIT_CONFIG_GLOBAL"] = f"{t}/gitconfig"; os.mkdir(f"{t}/far")
for source in ("example.org/somebody/coal-helper", "https://example.org/somebody/coal-helper/"): must(sh("far", coal, "get", source), 0, "got helper, commit")
assert "\nhelper example.org/somebody/coal-helper - " in open(f"{t}/far/coal.lock").read()
print("ok   packages")
subprocess.run(["rm", "-rf", t])
