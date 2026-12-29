#!/bin/bash
# Builds the compiler, runs its tests, boots the examples in QEMU and compares what they print.
cd "$(dirname "$0")" && . toolchain/env.sh || exit 1
bad=0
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
rm -r "$k"
compiler/coal build os/main.coal && python3 os/test.py || bad=1
t=$(mktemp -d); trap 'rm -r "$t"' EXIT
sed 's/\$stack:128/$stack:4/' examples/hello.coal > "$t/tight.coal"
case "$(compiler/coal build "$t/tight.coal" 2>&1)" in *"limit is 4"*) echo "ok   stack limit refused";; *) echo "FAIL stack limit"; bad=1;; esac
[ -e "$t/tight.elf" ] && { echo "FAIL a refused kernel was written"; bad=1; }
compiler/coal build examples/bundle.coal -o "$t/m" 2>/dev/null
llvm-objcopy --redefine-sym memcpy=coal_memcpy --redefine-sym main=coal_main --redefine-sym _start=coal_start "$t/m.parts/main.o" "$t/m.o" &&
    clang -O1 compiler/memcpy_test.c "$t/m.o" -o "$t/mtest" && "$t/mtest" && echo "ok   memory copy" || { echo "FAIL memory copy"; bad=1; }
[ -z "$(llvm-readelf -d "$t/m" | grep NEEDED)" ] && ! llvm-readelf -l "$t/m" | grep -q INTERP && echo "ok   no C library inside" || { echo "FAIL C library"; bad=1; }
compiler/coal build examples/bundle.coal -o "$t/bundle" 2>/dev/null; "$t/bundle" > /dev/full; [ $? = 1 ] && echo "ok   full disk is noticed" || { echo "FAIL full disk"; bad=1; }
exit $bad
