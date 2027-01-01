<p align="center"><img src="logo/coal-logo-black.svg" alt="Coal" width="320"></p>

A small language for operating systems and fast programs. You don't call functions, you send things to places, and a
place has to be created before anything can be sent to it. So you can see what every part can touch.

```coal
<- dev { Vga, Window }

#Kernel(machine) {
    +vga = Vga(machine @ 0xB8000)
    +window = Window(vga, 0, 0, 80, 25)
    "\fhello, this is the whole operating system\n" -> window.text
    !!
}
```

- No recursion, and fixed sizes wherever you do not ask for a list that grows: the memory a program needs is known before it runs.
- `$stack:128` is a promise, checked on the finished machine code.
- Failures have to be noticed. A kernel that ignores one doesn't compile.
- Kernels have lists that grow, decimal numbers and several cores, without a line of assembly.
- Values go right into text: `"\(name) is \(age)\n" -> out`.
- Records, lists of anything, and text that is either looked at or kept: `Score = (points:u64, name:note[12])`.
- Windows with buttons, menus and text fields, sharp at every scale, bars and panels for a desktop: all drawn by a library
  in Coal.
- One place waits for programs, connections, keys and time at once. A web server for sixteen guests uses 68 KB of memory.
- Several cores: a place with `$core` works beside the others, and what two of them would share doesn't compile.
- Pictures, sound, gzip, and lists that grow. `coal get github.com/somebody/thing` brings code from others, locked to a checksum.
- Drivers for kernels: NVMe, SATA, USB, network cards and FAT32. Disks they don't know can only be read.
- Programs for Macs with an Intel processor, and messages for Mach. Never tried on a real one yet.
- https from the first bit to the last in Coal, without a library from anywhere else.
- Coal makes its machine code itself, in a few hundredths of a second. Clang can do it too, slower and more thorough.
- Linux programs contain no C library. Hello is a file of 3 KB and uses 16 KB of memory.

## Try it

The [newest release](https://github.com/wasselnl77-hash/coal/releases/latest) has the compiler for 64-bit Linux and the
operating system as a disk image. Nothing else is needed for programs, and QEMU for kernels. If Clang 19 with its LLVM
tools is there (`clang-19 lld-19 llvm-19` on Ubuntu 24.04), `coal build` uses it, because its programs are faster.

```
tar xf coal-0.7.1-linux-x86_64.tar.gz && cd coal-0.7.1
./install.sh
coal new mine
coal run mine/main.coal
```

`./install.sh --editor` adds support for VSCodium and VS Code, `--remove` takes everything away again. With Clang in a
distrobox, write its name into `toolchain/box`.

The operating system in a window:

```
gunzip coal-os-0.7.1.img.gz
qemu-system-x86_64 -drive format=raw,file=coal-os-0.7.1.img -m 32 -nic user,model=e1000
```

It was only ever started in QEMU. Try it on a real computer at your own risk, and only from a USB stick.

## What is here

| | |
|---|---|
| `docs/GUIDE.md` | learning Coal, start here |
| `SPEC.md` | the exact rules, and what is missing |
| [`os/`](os/README.md) | an operating system: windows, mouse, files, network, USB, in 588 KB of memory |
| `programs/` | its programs, which also run on Linux: editor, files, browser, downloads, calculator, JSON, statistics, search, calendar, Snake |
| `lib/` | the library, written in Coal |
| `compiler/` | the compiler, written in [Blood](https://github.com/anomalyco/blood) 0.0.26 |
| `bench/` | benchmarks against [C](bench/RESULTS.md) and [Blood](bench/BLOOD.md) |
| `editor/` | editor support |

## How fast

Milliseconds, median of 15 runs on a Ryzen 5 7520U, everything built for that processor, Coal with Clang. The code is in
`bench/`.

| | Coal | normal C | tuned C | Blood |
|---|---|---|---|---|
| 2 million messages to a file in RAM | 43.3 | 75.2 | 44.4 | 44.9 |
| 2 million messages to /dev/null | 2.6 | 29.6 | 3.1 | 4.8 |
| hashing 655 MB | 470.4 | 472.5 | 472.6 | 472.5 |
| summing 13 GB | 395.9 | 397.5 | 397.4 | 396.6 |

Output is faster than C's `stdio`. Against C that was tuned by hand, and for plain calculating, it is a tie.
The Blood column was measured in a separate run.

Without Clang, most programs take 1.1 to 1.6 times as long. Loops over long lists of numbers can take 4 to 9 times as
long, because Clang calculates several of them at once.

## Working on it

`./test.sh` builds the compiler and checks everything. The toolchain is not in git: it needs Blood 0.0.26 in
`toolchain/v0.0.26`, and Clang 19 to compare with.

## License

MIT, see `LICENSE`. The compiler contains parts of Blood's own library, also MIT. `lib/math.coal` follows Sun's fdlibm, its
notice is in that file. `lib/letters.coal` and `lib/shapes.coal` were made from Adwaita Sans, which is under the SIL Open Font License, see
`lib/font/LICENSE.txt`.
