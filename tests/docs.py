#!/usr/bin/env python3
"""Runs every ```coal block in the documentation and compares it with the ```text block behind it."""
import pathlib, re, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
bad = count = 0
for doc in ("README.md", "SPEC.md", "docs/GUIDE.md"):
    text = (root/doc).read_text()
    for m in re.finditer(r"^```coal\n(.*?)^```\n(?:```text\n(.*?)^```$)?", text, re.S | re.M):
        code, want = m[1], m[2]; count += 1
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d)/"doc.coal"; f.write_text(code)
            verb = "run" if want is not None else "check" if "#Main" in code or "#Kernel" in code else "test"
            r = subprocess.run([root/"compiler/coal", verb, f] + (["1"] if verb == "run" and "#Kernel" in code else []), capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if r.returncode or (want is not None and r.stdout != want):
                bad += 1; print(f"FAIL {doc}:{text[:m.start()].count(chr(10))+1}: code {r.returncode}\n{r.stdout}{r.stderr}")
print(f"{count} examples in the documentation, {bad} wrong"); sys.exit(bad != 0)
