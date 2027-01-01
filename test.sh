#!/bin/bash
# Builds the compiler, runs its tests, boots the examples in QEMU and compares what they print.
cd "$(dirname "$0")" && . toolchain/env.sh || exit 1
bad=0
# What is only run goes here, and not to where the user's own programs are
XDG_CACHE_HOME=$(mktemp -d); export XDG_CACHE_HOME
(cd compiler && blood check && blood test && blood build coal.main -o coal) || exit 1
expect() { # name, expected text, actual text
    if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1"; printf 'expected:\n%s\ngot:\n%s\n' "$2" "$3"; bad=1; fi
}
expect hello "hello from our own language" "$(compiler/coal run examples/hello.coal 2>/dev/null)"
expect numbers $'abc\n5\n42\n126' "$(compiler/coal run examples/numbers.coal 2>/dev/null)"
expect bundle "1 2 a message bigger than the queue 3 now xxxxxx" "$(compiler/coal run examples/bundle.coal 2>/dev/null)"
expect "bundled kernel" $'soon\nnow' "$(compiler/coal run examples/soon.coal 2>/dev/null)"
out=$(compiler/coal run examples/words.coal 2>/tmp/coal-words.$$); code=$?
expect words $'toh snrub laoc\nyes\nthree' "$out"
{ [ $code = 1 ] && grep -q 'words.coal:26: this reaches past the end' /tmp/coal-words.$$; } && echo "ok   reaching past the end is stopped" || { echo "FAIL past the end"; bad=1; }
rm -f /tmp/coal-words.$$
k=$(mktemp -d); printf '#Kernel(machine) {\n    +a:u8[4] = 0\n    *i : 9 { 1 -> a[i] }\n    !!\n}\n' > "$k/past.coal"
case "$(compiler/coal run "$k/past.coal" 2>/dev/null)" in *"past.coal:3: this reaches past the end"*) echo "ok   a kernel stops there too";; *) echo "FAIL kernel past the end"; bad=1;; esac
printf '#One(memory) { b <- @0 }\n#Kernel(machine) {\n    +one = One(machine @ (machine.size + 0x100000 - 4096))\n    +x = one.b\n    !!\n}\n' > "$k/own.coal"
case "$(compiler/coal run "$k/own.coal" 2>/dev/null)" in *"own.coal:3: this memory belongs to the kernel"*) echo "ok   a kernel cannot get at its own memory by calculating";; *) echo "FAIL own memory"; bad=1;; esac
rm -r "$k"
expect "big places start empty" "000000 1400000" "$(compiler/coal run tests/empty.coal 2>/dev/null)"
python3 compiler/blobs.py --check || bad=1
# Everything twice: with Clang, and with the machine code Coal makes itself
for COAL_OWN in 0 1; do
    export COAL_OWN; with=$([ $COAL_OWN = 1 ] && echo "Coal's own machine code" || echo Clang)
    for f in tests/language tests/records tests/rows tests/moves lib/settings lib/keymap lib/num lib/text lib/data lib/io lib/hash lib/seal lib/aes lib/mod lib/cert lib/web lib/os lib/run lib/wait lib/serve lib/float lib/json lib/math lib/time lib/many lib/pack lib/picture lib/sound tests/crew programs/calc examples/small-os/shell; do
        if out=$(compiler/coal test $f.coal 2>&1); then echo "ok   $f: $(echo "$out" | grep -c '^ok') tests with $with"; else echo "FAIL $f with $with"; echo "$out" | grep -v '^ok'; bad=1; fi
    done
    expect "values with $with" "$(cat tests/values.txt)" "$(compiler/coal run tests/values.coal 2>/dev/null)"
    compiler/coal build examples/small-os/main.coal 2>/dev/null && python3 examples/small-os/test.py || bad=1
    compiler/coal image examples/small-os/main.coal 2>/dev/null && out=$(python3 examples/small-os/test.py "$PWD/examples/small-os/main.img") && echo "ok   the same from a bare disk" || { echo "FAIL disk image"; echo "$out"; bad=1; }
    w=$(mktemp -d); compiler/coal build examples/window.coal -o "$w/window" 2>/dev/null && timeout 300 python3 tests/window.py "$w/window" || { echo "FAIL a window"; bad=1; }
    compiler/coal build examples/desktop/panel.coal -o "$w/panel" 2>/dev/null && compiler/coal build tests/beside.coal -o "$w/beside" 2>/dev/null && timeout 300 python3 tests/panel.py "$w/panel" "$w/window" "$w/beside" || { echo "FAIL panels"; bad=1; }
    compiler/coal build examples/desktop/picture.coal -o "$w/picture" 2>/dev/null && timeout 300 python3 tests/view.py "$w/picture" || { echo "FAIL a picture in a window"; bad=1; }
    compiler/coal build examples/sound.coal -o "$w/sound" 2>/dev/null && timeout 60 python3 tests/sound.py "$w/sound" || { echo "FAIL sound"; bad=1; }
    python3 tests/picture.py compiler/coal $RANDOM && echo "ok   pictures with $with" || { echo "FAIL pictures"; bad=1; }
    python3 tests/pack.py compiler/coal && echo "ok   packing with $with" || { echo "FAIL packing"; bad=1; }
    timeout 300 python3 tests/drivers.py compiler/coal || { echo "FAIL drivers"; bad=1; }
    timeout 500 python3 tests/kernels.py compiler/coal || { echo "FAIL kernels"; bad=1; }
    compiler/coal build examples/server.coal -o "$w/server" 2>/dev/null && timeout 60 python3 tests/server.py "$w/server" || { echo "FAIL server"; bad=1; }; rm -r "$w"
    python3 tests/sharp.py compiler/coal 2>/dev/null && echo "ok   letters in other sizes with $with" || bad=1
    python3 tests/certs.py compiler/coal && echo "ok   certificates and signatures with $with" || bad=1
    python3 tests/https.py compiler/coal && echo "ok   https with $with" || bad=1
done
unset COAL_OWN
python3 tests/twins.py 60 $RANDOM && echo "ok   both ways of making machine code agree" || bad=1
python3 os/test.py || bad=1
python3 tests/mac.py compiler/coal || { echo "FAIL programs for a Mac"; bad=1; }
python3 tests/packages.py compiler/coal || { echo "FAIL packages"; bad=1; }
python3 tests/extras.py compiler/coal || { echo "FAIL extras"; bad=1; }
python3 tests/docs.py && echo "ok   documentation" || bad=1
python3 tests/calculations.py 200 $RANDOM && echo "ok   random calculations" || bad=1
python3 tests/floats.py 20000 $RANDOM && echo "ok   showing and reading decimal numbers" || bad=1
python3 tests/functions.py 2000 $RANDOM && echo "ok   functions of the math module" || bad=1
python3 tests/documents.py 800 $RANDOM && echo "ok   JSON" || bad=1
python3 tests/keyboard.py compiler/coal && echo "ok   keyboard layouts" || bad=1
w=$(mktemp -d)
mkdir -p "$w/app/parts" "$w/shared"; echo 'q = 10' > "$w/shared/s.coal"; printf '<- bar { x }\n<- ../../shared/s { q }\nz <- n:u64 = (n -> x) * q\n' > "$w/app/parts/foo.coal"; echo 'x <- n:u64 = n + 1' > "$w/app/parts/bar.coal"; echo 'trim = 5' > "$w/app/text.coal"
printf '<- io { Out }\n<- parts/foo { z }\n<- parts/bar { x }\n<- text { trim }\n<- settings { Settings }\n#Main(linux) {\n    +out = Out(linux @ 1)\n    "\\(1 -> z) \\(1 -> x) \\(trim)\\n" -> out\n}\n' > "$w/app/main.coal"
expect "files in folders" "20 2 5" "$(cd "$w" && "$OLDPWD/compiler/coal" run app/main.coal)"; rm -r "$w"
python3 tests/fuzz.py 400 $RANDOM && echo "ok   damaged programs" || bad=1
t=$(mktemp -d); for p in calc json stats look cal; do compiler/coal build programs/$p.coal -o "$t/$p" 2>/dev/null || bad=1; done
expect "tools" $'0.3\n"b"\ncount  4\nlib/run.coal\nFebruary 2024' "$("$t/calc" 0.1+0.2; echo '{"a":["x","b"]}' | "$t/json" - 'a[1]'; printf '1\n2.5\nx\n3\n4\n' | "$t/stats" | head -1; "$t/look" -l 'Looks for the program' lib; "$t/cal" 2 2024 | head -1)"
rm -r "$t"; t=$(mktemp -d); trap 'rm -r "$t" "$XDG_CACHE_HOME"' EXIT
mkdir "$t/locked"; cp examples/shout.coal lib/mod.coal "$t/locked"; chmod 555 "$t/locked"
{ [ "$(echo hi | compiler/coal run "$t/locked/shout.coal")" = HI ] && compiler/coal test "$t/locked/mod.coal" > /dev/null; } && echo "ok   running in a folder nobody may write to" || { echo "FAIL locked folder"; bad=1; }; chmod 755 "$t/locked"
sed 's/\$stack:128/$stack:4/' examples/hello.coal > "$t/tight.coal"
case "$(compiler/coal build "$t/tight.coal" 2>&1)" in *"limit is 4"*) echo "ok   stack limit refused";; *) echo "FAIL stack limit"; bad=1;; esac
[ -e "$t/tight.elf" ] && { echo "FAIL a refused kernel was written"; bad=1; }
compiler/coal build examples/bundle.coal -o "$t/m" 2>/dev/null
compiler/coal ir examples/bundle.coal > "$t/m.ll" && clang -O3 -march=native -Wno-override-module -c "$t/m.ll" -o "$t/raw.o" &&
    llvm-objcopy --redefine-sym memcpy=coal_memcpy --redefine-sym memmove=coal_memmove --redefine-sym memset=coal_memset --redefine-sym main=coal_main --redefine-sym _start=coal_start "$t/raw.o" "$t/m.o" &&
    clang -O1 compiler/memcpy_test.c "$t/m.o" -o "$t/mtest" && "$t/mtest" && echo "ok   memory copy" || { echo "FAIL memory copy"; bad=1; }
[ -z "$(llvm-readelf -d "$t/m" | grep NEEDED)" ] && ! llvm-readelf -l "$t/m" | grep -q INTERP && echo "ok   no C library inside" || { echo "FAIL C library"; bad=1; }
compiler/coal build examples/bundle.coal -o "$t/bundle" 2>/dev/null; "$t/bundle" > /dev/full; [ $? = 1 ] && echo "ok   full disk is noticed" || { echo "FAIL full disk"; bad=1; }
head -c 300000 /dev/urandom > "$t/a"; compiler/coal build examples/copy.coal -o "$t/copy" 2>/dev/null; "$t/copy" "$t/a" "$t/b" && cmp "$t/a" "$t/b" && echo "ok   copying a file" || { echo "FAIL copy"; bad=1; }
expect "reading what is typed" $'HALLO\nDU' "$(printf 'hallo\ndu\n' | compiler/coal run examples/shout.coal)"
(cd "$t" && coal new one 2>/dev/null && [ "$(coal run one/main.coal)" = $'hello from one\ntwice 21 is 42' ] && coal new two kernel 2>/dev/null && coal build two/main.coal 2>/dev/null && coal new four window 2>/dev/null && coal build four/main.coal 2>/dev/null) && echo "ok   new projects" || { echo "FAIL new projects"; bad=1; }
out=$(yes 0 | head -3 | cat - <(seq 1 100) | compiler/coal run examples/guess.coal 2>/dev/null) && case "$out" in *"Correct!"*) echo "ok   guessing game";; *) false;; esac || { echo "FAIL guessing game"; bad=1; }
./install.sh --prefix "$t/prefix" > /dev/null && (cd "$t" && env -i PATH=/usr/bin:/bin prefix/bin/coal new three 2>/dev/null && [ "$(env -i PATH=/usr/bin:/bin prefix/bin/coal run three/main.coal)" = $'hello from three\ntwice 21 is 42' ]) &&
    ./install.sh --prefix "$t/prefix" --remove > /dev/null && [ ! -e "$t/prefix/share/coal" ] && echo "ok   installing and removing" || { echo "FAIL installer"; bad=1; }
for f in lib/*.coal os/*.coal programs/*.coal examples/*.coal examples/small-os/*.coal examples/desktop/*.coal tests/*.coal; do cp "$f" "$t/fmt.coal"; coal fmt "$t/fmt.coal" 2>/dev/null; cmp -s "$f" "$t/fmt.coal" || { echo "FAIL $f is not tidy"; bad=1; }; done
exit $bad
