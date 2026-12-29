<p align="center"><img src="logo/coal-logo-black.svg" alt="Coal" width="320"></p>

A small language for operating systems. You don't call functions, you send things to places, and a place has to
be created before anything can be sent to it. So you can see what every part can touch.

```
<- dev { Vga, Cursor, Screen }

#Kernel(machine) {
    +vga = Vga(machine @ 0xB8000)
    +cursor = Cursor(machine @ 0x3D4)
    +screen = Screen(vga, cursor)
    *b : "\fhello\n" { b -> screen }
    !!
}
```

- `SPEC.md`: the language, its aim and what is still open
- `os/`: a tiny OS with a shell and Snake, `coal open os/main.coal`
- `lib/`: drivers and text output, written in Coal
- `compiler/`: the compiler, written in [Blood](https://github.com/anomalyco/blood) 0.0.26
- `bench/`: honest benchmarks against C

`. toolchain/env.sh` puts `coal` on the PATH, `./test.sh` checks everything. The toolchain itself is not in git: it
needs Blood 0.0.26 in `toolchain/v0.0.26` and Clang 19.
