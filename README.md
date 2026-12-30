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

- No recursion, no heap, fixed sizes: the memory a program needs is known before it runs.
- `$stack:128` is a promise, checked on the finished machine code.
- Failures have to be noticed. A kernel that ignores one doesn't compile.
- Values go right into text: `"\(name) is \(age)\n" -> out`.
- Linux programs contain no C library. Hello is a file of 3 KB and uses 16 KB of memory.

## Try it

It needs Clang 19 with its LLVM tools, and QEMU for kernels.

```
. toolchain/env.sh
os/build.sh --open                 # the operating system, in a window
coal run examples/numbers.coal
coal new mine
```

`./install.sh` installs `coal` for you (with Clang in a distrobox, write its name into `toolchain/box`), `--editor` adds support for VSCodium and VS Code, `--remove` takes it away again.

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

Milliseconds, median of 15 runs on a Ryzen 5 7520U, everything built for that processor. The code is in `bench/`.

| | Coal | normal C | tuned C | Blood |
|---|---|---|---|---|
| 2 million messages to a file in RAM | 43.3 | 75.2 | 44.4 | 44.9 |
| 2 million messages to /dev/null | 2.6 | 29.6 | 3.1 | 4.8 |
| hashing 655 MB | 470.4 | 472.5 | 472.6 | 472.5 |
| summing 13 GB | 395.9 | 397.5 | 397.4 | 396.6 |

Output is faster than C's `stdio`. Against C that was tuned by hand, and for plain calculating, it is a tie.
The Blood column was measured in a separate run.

## Working on it

`./test.sh` builds the compiler and checks everything. The toolchain is not in git: it needs Blood 0.0.26 in
`toolchain/v0.0.26` and Clang 19.
