"""Packing and unpacking against Python's gzip, with files of all kinds and damaged ones: python3 tests/pack.py COAL"""
import gzip,random,subprocess,sys,os
import tempfile
here=os.path.dirname(os.path.abspath(__file__)); t=tempfile.mkdtemp(); P=t+"/packer"; r=random.Random(5)
subprocess.run([sys.argv[1],"build",here+"/packer.coal","-o",P],check=True,stderr=subprocess.DEVNULL)
def run(m,d): return subprocess.run([P,m],input=d,capture_output=True)
files=[b"",b"a",b"abc"*3,os.urandom(200000),bytes(1000000),open(here+'/../lib/window.coal','rb').read(),open(sys.argv[1],'rb').read()]
for n in range(60):
    k=r.randrange(1,9); files.append(bytes(r.choice(b"abcdefgh"[:k]) for _ in range(r.randrange(0,90000))))
for d in files:
    z=run("p",d); assert z.returncode==0,z.stderr; assert gzip.decompress(z.stdout)==d
    for lv in (1,6,9):
        u=run("u",gzip.compress(d,lv)); assert u.returncode==0,(u.stderr,len(d)); assert u.stdout==d
bad=0
base=gzip.compress(files[5][:20000])
for n in range(1500):
    b=bytearray(base)
    for _ in range(r.randrange(1,4)): b[r.randrange(len(b))]=r.randrange(256)
    if r.random()<.3: b=b[:r.randrange(len(b))]
    u=run("u",bytes(b))
    assert u.returncode in (0,1) and b"past the end" not in u.stderr,(u.returncode,u.stderr)
os.remove(P); os.rmdir(t)
