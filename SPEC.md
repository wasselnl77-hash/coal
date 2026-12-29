# Coal

Status: draft 4, 2026-12-29. The compiler in `compiler/` (written in Blood 0.0.26) builds part of this,
see "What the compiler can do".
Files end in `.coal`, the command is `coal`. Points marked **(new)** were filled in while writing this and are not agreed yet.

## The idea

1. You don't call functions. You **send** things to **places**.
2. A place must be **created** before anything can be sent to it.
3. You can only send to places you created or were handed.
4. One symbol, one meaning. Rare things are words.
5. The base is tiny. Everything else is imported.

## The aim

A language for operating systems where you can see, before it boots, what every part can touch and how
much memory it can use. And it has to be **faster than C**, proven by benchmarks:

- Same job, same machine, same LLVM version, C built with `clang -O3 -march=native` and ours with equal rights.
- Two C versions each: the normal one and a hand-tuned one. Both results are published, also when we lose.
- Many runs, median and spread, with the source code next to the numbers.

Where the speed should come from: places never share memory, so the optimizer may assume more than in
C; `~>` bundles kernel crossings; the whole program is compiled at once.

| Step | Goal | Status |
|---|---|---|
| 1 | Hello kernel boots in QEMU and prints | done |
| 2 | Broken promises (`$stack`, `$heap`, "create it first") don't compile | `$stack` and "create it first" done, `$heap` needs a heap first |
| 3 | `~>` clearly beats `->`, first benchmarks against C | done, see below and `bench/RESULTS.md` |
| 4 | Mini OS: keyboard, screen, shell, several programs in 4 MB of RAM | keyboard, screen, shell and Snake run in 40 KB (`os/`), several programs at once are open |
| 5 | Boots on real hardware from a USB stick | open |

First results (2026-12-29, median of 15 runs):

- `~>` against `->`: about 25 times faster into a file in RAM, about 150 times into /dev/null.
- Against normal C (stdio): 1.3 to 1.7 times faster into a file, more into /dev/null.
- Against hand-tuned C: a tie everywhere. Plain computing is also a tie with normal C in one file, and
  5 % faster at best when C is split over two files.

- Race (`bench/race/`), both started together: 50 million hellos 2.7 times faster than `printf`, 20 of 20
  rounds won. One single hello: 1950 of 2000 rounds won, about a third less time, also ahead of static C.

So "faster than C" holds for starting up and for bundled output against normal C, not yet against tuned C or for computing.

## Symbols

| Symbol | Meaning |
|---|---|
| `#Name(needs) { }` | blueprint, and the places it must be handed |
| `+x = ...` | create |
| `-x` | end early (otherwise it ends with its block) |
| `->` | send now, wait until done |
| `~>` | send soon, may be bundled |
| `<~ x` | wait until everything sent to `x` has arrived |
| `<-` | comes in (messages, readable registers, imports) |
| `=>` | hand a place over for good |
| `*b : list { }` | for each `b` in `list` |
| `* { }` | forever |
| `x[i]`, `x[a..b]` | one item, a piece |
| `? x { }` | if |
| `?? x` | wait until |
| `!` | otherwise: the `?` was false, or the send failed. `! ? x { }` asks the next question |
| `=` | is defined as |
| `:` | belongs to (a name to its type, list or value) |
| `@` | address |
| `$` | cost limit, proven before the program runs |
| `!!` | halt |

Math and comparison: `+ - * / %  == != < > <= >=  & | ^ << >>`. Logic is words: `and`, `or`, `not`.

Comments start with `//`. **(new)**

A statement ends with its line. `+`, `-` and `*` only mean create, end and loop at the start of a
line; anywhere else they are math. The longest symbol wins, so "less than minus five" is written
`x < -5`, because `x <-5` reads as "comes in". **(new)**

## Places

```
#Serial(port) {
    data   -> @0
    status <- @5
}

#Screen(serial) <- text  $stack:128 $heap:0 {
    *b : text {
        ?? serial.status & 0x20
        b -> serial.data
    }
}
```

`-> @0` is a register you can only write, `<- @5` one you can only read. Registers are one byte
unless they say otherwise: `data:u32 -> @0`. **(new)**

A lowercase name that matches a blueprint or type needs no `:`, so `(serial)` means
`(serial:Serial)`. **(new)**

## Memory inside a place (new)

Changing something is also sending. There is no separate assignment:

```
#Counter {
    +count:u32 = 0
    <- n:u32 { count + n -> count }
}
```

What stands outside `<-` runs once, at creation. The `<-` block runs for every message.
`#Screen(serial) <- text { }` is the short form for a place with just one such block.
What a place remembers is private to it. Only registers can be used from outside.

## Several of one kind (new)

```
+line:u8[70] = 0
key -> line[used]
? line[0..5] == "echo " { line[5..used] -> print }
```

- An array has a fixed size and starts filled with one value. `u8` arrays can be used as text.
- `x[a..b]` starts at `a` and stops before `b`. `text.length` counts bytes.
- Registers can lie in a row: `show:u16[2000] -> @0`. The same memory can have a second name to read.
- Reaching past the end doesn't compile where the compiler can see it. Everywhere else the program stops and
  says file and line: a Linux program ends with status 1, a kernel writes to the serial port and halts.
- `'a'` is the number of that character. Known escapes: `\n \t \b \f \0 \" \' \\`.

## Answers (new)

A place names what goes out. Sending to that name is the answer:

```
#Doubler <- n:u32 -> result:u32 {
    n * 2 -> result
}
```

```
+x = 21 -> doubler
```

Every path has to answer, and whoever asks has to use the answer. `true -> alive` can come first as the
normal case, the last answer counts.

## Calculations

Own no memory, touch no hardware, need no creating:

```
double <- x:u32 = x * 2
```

```
+y = 21 -> double
```

Results that don't fit wrap around like unsigned numbers in C: 255 + 1 in a u8 is 0. Numbers written in
the code are checked: `+x:u8 = 256` doesn't compile.

## Otherwise

```
? hot { 1 -> fan } ! { 0 -> fan }
file -> disk ! { "disk full" -> screen }
```

A place fails with the word `fail`. A failure nobody catches goes back to whoever sent the message.
`#Kernel` has nobody above it, so there it must be caught. **(new)**

## Bundling

```
*p : inbox { p ~> network }
<~ network ! { "network down" -> screen }
```

- Things sent to the same place arrive in the order they were sent.
- A place's queue has a fixed size. When it is full, it is sent off.
- Leaving a block without `<~` is a compile error, on every path: branches, loops, `!!` and `-x` too.
- The caller decides: `~>` to a place makes everything that place sends go soon as well. Whoever writes
  the place only writes `->`. **(new)**
- `->` after `~>` to the same file sends off what is waiting first, so the order always holds.
- `$queue:65536` sets the queue in bytes, 4096 without it. A message bigger than the queue goes straight
  through. **(new)**
- Hardware registers get everything right away, so on bare metal `~>` changes nothing yet.

## Imports

```
<- dev { Serial, Screen }
<- chess @ "github.com/someone/chess"
```

- Imports bring blueprints and calculations, never access.
- Imports cannot add symbols.
- What is not used adds zero bytes.
- `<- dev { ... }` looks for `dev.coal` next to the file first, then in `lib/`. **(new)**
- Two files can use the same names without getting in each other's way. **(new)**

Planned modules: `cpu`, `mem`, `dev`, `text` first, then `data`, `task`, `fs`, `net`, `test`, `linux`, `c`.

## Start

`#Kernel(machine)` for bare metal, `#Main(linux)` for a Linux program.

```
#Kernel(machine) {
    +serial = Serial(machine @ 0x3F8)
    +screen = Screen(serial)
    "hello from our own language" -> screen
    !!
}
```

A Linux program gets its files from `linux`, by number: 0 in, 1 out, 2 errors. **(new)**

```
#Out(file) <- text { text -> file }

#Main(linux) {
    +out = Out(linux @ 1)
    *i : 3 { "hi " ~> out }
    <~ out
}
```

Linux programs contain no C library: they bring their own start, memory copy and file writing. The
smallest one is 1.5 KB.

`*i : 3` counts 0, 1, 2. **(new)**

`Program[500]` is a group with room for 500. Creating one more fails, it never takes more memory.

## Limits of version 1 (new)

- No recursion. Otherwise `$stack` could not be proven.
- A place handles one message at a time, also with several CPU cores.
- `~>` copies the message into the queue.

## What the compiler can do

Everything above except: `=>`, imports from the internet, `fail` and catching it, places inside places and
groups like `Program[500]`. Those are refused with "not built yet". Also missing: negative numbers, dividing by a
variable, answers that are text.

`machine.size` is the memory a whole kernel occupies, stack and page tables included.

- `$stack` counts everything the place calls, with return addresses, measured on the finished machine
  code. Without a limit of its own, a place still counts toward the kernel's 16384 bytes.
- A write that fails (disk full) ends the program with status 1, until `!` can catch it.
- `$heap` is read but always true for now, because nothing can use a heap yet.
- A number without a type is a u64. Smaller ones grow by themselves, bigger ones are cut with `-> u8`.

## Open


- Can `=>` build a circle (A sends to B, B sends to A)? That would deadlock, so it must be refused.
- Waiting keeps a CPU core busy, because nothing can sleep without interrupts.
- What an interrupt may do while the place it sends to is busy.
- Name and file extension.
