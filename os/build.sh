#!/usr/bin/env bash
# Builds the Coal OS with its programs: os/build.sh [OUTPUT]   or, to try it in a window: os/build.sh --open
# The image starts from a USB stick or a disk, with BIOS and with UEFI (Secure Boot has to be off).
set -euo pipefail
open=no
[ "${1:-}" = --open ] && { open=yes; shift; }
here="$(cd "$(dirname "$0")/.." && pwd)"
# Clang and QEMU may live in a distrobox: its name stands in toolchain/box, then everything happens in there.
if [ -s "$here/toolchain/box" ] && [ ! -e /run/.containerenv ]; then
    [ $open = no ] || set -- --open "$@"
    exec distrobox enter "$(cat "$here/toolchain/box")" -- "$here/os/build.sh" "$@"
fi
out="$(realpath -m "${1:-$here/coal-os.img}")"
. "$here/toolchain/env.sh"
work="$(mktemp -d)"
trap 'rm -rf "${work:?}"' EXIT
cp -r "$here/os/disk" "$work/disk"
mkdir -p "$work/disk/programs"
for source in "$here"/programs/*.coal; do
    coal build "$source" --any -o "$work/disk/programs/$(basename "$source" .coal)" > /dev/null
done
coal image "$here/os/main.coal" --with "$work/disk" -o "$out"
[ $open = no ] || qemu-system-x86_64 -drive "format=raw,file=$out" -m 32 -rtc base=localtime -nic user,model=e1000 -machine accel=kvm:tcg -name "Coal OS" -no-reboot
