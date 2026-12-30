#!/bin/bash
# Installs Coal for this user: ./install.sh [--prefix DIR] [--editor] [--remove]
set -eu
here=$(cd "$(dirname "$0")" && pwd); prefix=$HOME/.local; editor=; remove=
while [ $# -gt 0 ]; do case $1 in
    --prefix) prefix=${2:?--prefix needs a folder}; shift 2;; --editor) editor=1; shift;; --remove) remove=1; shift;;
    *) echo "./install.sh [--prefix DIR] [--editor] [--remove]"; exit 2;; esac; done
to=${prefix:?}/share/coal
# Only a folder this script made is ever emptied.
if [ -e "$to" ] && [ ! -e "$to/.made-by-coal" ]; then echo "$to is there already and not from this installer, so I leave it alone"; exit 1; fi
link=$prefix/bin/coal
ours() { [ -L "$link" ] && [ "$(readlink "$link")" = "$here/bin/coal" ]; }
if [ -n "$remove" ] && [ ! -e "$to" ] && ours; then rm "$link"; echo "the coal command is gone from $prefix"; exit; fi
if [ -z "$remove" ] && [ ! -x "$here/toolchain/bin/clang" ] && [ -s "$here/toolchain/box" ] && ! command -v clang-19 > /dev/null; then
    # No Clang out here, but a distrobox that has it: only the command is needed, everything stays where it is.
    if [ -e "$link" ] && ! ours; then echo "$link is there already and not from this installer, so I leave it alone"; exit 1; fi
    mkdir -p "$prefix/bin"; ln -sfn "$here/bin/coal" "$link"
    echo "coal works in every terminal now, building happens in the distrobox $(cat "$here/toolchain/box")"; exit
fi
if [ -n "$remove" ]; then
    [ -e "$to" ] || { echo "Coal is not installed in $prefix"; exit 1; }
    rm -r "${to:?}"; [ -L "$prefix/bin/coal" ] && rm "$prefix/bin/coal"; echo "Coal is gone from $prefix"; exit
fi
[ -x "$here/compiler/coal" ] || { echo "build the compiler first: ./test.sh"; exit 1; }
mkdir -p "$to/bin" "$to/toolchain/bin" "$to/lib" "$prefix/bin"
touch "$to/.made-by-coal"
install -m 755 "$here/compiler/coal" "$to/bin/coal"
install -m 644 "$here"/lib/*.coal "$to/lib/"
install -D -m 644 "$here/lib/font/LICENSE.txt" "$to/lib/font/LICENSE.txt"
ln -sfn "$to/bin/coal" "$prefix/bin/coal"
for tool in clang ld.lld llvm-readobj; do
    found=
    for place in "$here/toolchain/bin/$tool" "/usr/lib/llvm-19/bin/$tool" "$(command -v $tool-19 || true)" "$(command -v $tool || true)"; do
        [ -n "$place" ] && [ -x "$place" ] && { found=$place; break; }
    done
    if [ -n "$found" ]; then ln -sfn "$found" "$to/toolchain/bin/$tool"
    else missing="${missing:-} $tool"; fi
done
[ -z "${missing:-}" ] || echo "Clang 19 is not here, so Coal makes the machine code itself. That works for everything, only some programs get slower."
command -v qemu-system-x86_64 > /dev/null || echo "missing: qemu-system-x86_64, only needed to run kernels"
if [ -n "$editor" ]; then
    for dir in "$HOME/.vscode-oss" "$HOME/.vscode" "$HOME/.var/app/com.vscodium.codium/data/codium" "$HOME/.var/app/com.visualstudio.code/data/vscode"; do
        [ -d "$dir" ] || continue
        mkdir -p "$dir/extensions/coal.coal-0.2.0" && cp -r "$here/editor/vscode/." "$dir/extensions/coal.coal-0.2.0/" && echo "editor support is in $dir, restart the editor"
    done
fi
echo "Coal is in $to"
case ":$PATH:" in *":$prefix/bin:"*) ;; *) echo "add $prefix/bin to your PATH to call it by name";; esac
