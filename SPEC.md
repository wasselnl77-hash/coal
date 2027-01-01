# Coal 0.7.1

What the language is, exactly. To learn it, read `docs/GUIDE.md`. Files end in `.coal`, the command is `coal`.

## The idea

1. You don't call functions. You **send** things to **places**.
2. A place must be **created** before anything can be sent to it.
3. You can only send to places you created or were handed.
4. One symbol, one meaning. Rare things are words.
5. The base is tiny. Everything else is imported.

So the lines that create places show, before anything runs, what every part of a program can touch.

## Symbols

| Symbol | Meaning |
|---|---|
| `#Name(needs) { }` | blueprint, and what a place needs to be created |
| `+x = ...` | create |
| `-x` | end a place early, otherwise it ends with its block |
| `->` | send now, wait until done |
| `~>` | send soon, may be bundled |
| `<~ x` | wait until everything sent to `x` has arrived |
| `<-` | comes in: messages, readable registers, imports |
| `=>` | hand a place over for good |
| `*x : list { }` | for each |
| `* x { }`, `* { }` | while, forever |
| `x[i]`, `x[a..b]`, `x[a..]` | one item, a piece, a piece to the end |
| `x.w` | a part of a record, or a door that answers |
| `? x { }` | if |
| `?? x` | wait until |
| `!` | otherwise: the `?` was false, or the sending failed |
| `=` | is defined as |
| `:` | belongs to: a name to its type or list |
| `@` | address |
| `$` | limit, proven before the program runs |
| `!!`, `!! 3` | halt; a Linux program can give a status |

Words: `and or not true false`, `done` leaves a door, `leave` and `next` are for loops, `fail`, `must`, `test`.

Calculating, strongest first: `* / %`, `+ -`, `<< >>`, `&`, `^`, `|`, comparing, `not`, `and`, `or`, choosing
`x ? a ! b`, sending.

`x ? a -> f ! b` is fine, but in `x ? a -> f ! b -> g` nobody can see what goes to `g`, so that wants brackets.

A statement ends with its line. `+`, `-` and `*` only mean create, end and loop at the start of a line. `-x` alone on
its line ends `x`, `-x -> y` sends a number. The longest symbol wins, so "less than minus five" is `x < -5`.
Comments start with `//`.

## Values

- Whole numbers: `u8 u16 u32 u64` from 0 up, `i8 i16 i32 i64` also below zero. Without a type it is a `u64`, or an
  `i64` when it starts below zero. Written as `1_000`, `0xFF`, `0b101` or `'a'`.
- `f64` is a decimal number like C's `double`, written `1.5`, `2e10` or `1.5e-3`. It has `+ - * /`, comparing, `x.root` and
  `x.bits`, and `y.unbits` makes one from a `u64`. Dividing by zero gives infinity.
- Whole and decimal numbers don't mix: `n -> f64` and `x -> i64` turn one into the other. The way back cuts off what is
  behind the point and stops at the smallest and biggest number.
- They wrap around like in C, on both kinds: 255 + 1 in a `u8` is 0. Numbers written in the code are checked, so
  `+x:u8 = 256` doesn't compile.
- Smaller numbers grow by themselves where nothing can get lost. Everything else is said: `x -> u8`, `x -> i32`.
  An `i32` and a `u32` don't mix without that.
- Shifting goes by the number modulo the width: `x << 65` is `x << 1` for a `u64`. `>>` keeps the sign of an `i` number.
- Dividing by zero stops the program with file and line, or doesn't compile when it is visible.
- `bool`, and `text`: a view of bytes that lie somewhere else. `text.length` counts bytes. `==` compares what is in it.
- `note[40]` is text that is kept: a copy with room for 40 bytes. Reading it gives a `text` that looks at it, and sending
  text to it copies. Too much doesn't compile where it is known, and stops the program everywhere else. What comes in
  through a door or is answered travels as `text`.
- In a text, `\n` is a new line, and there are `\t \r \b \f \0 \" \\` and `\x1B` for any byte up to `\x7F`.
- `"x = \(x)\n"` has a value inside, any number, `bool` or text. Files and doors with `text..` get it in pieces, one after
  the other, however long it is. Everywhere else it is built first, and texts in it can have 1024 bytes together. `\(x:8)` is 8 wide, `\(x:-8)` starts at the left, `\(x:08)` fills with zeros,
  `\(x:hex)`, `\(x:letter)`, `\(x:.2)` has two digits behind the point, `\(x:8.2)` and `\(x:hex, 8)` do both. The width can be
  calculated and counts letters, not bytes. A decimal number is shown as the shortest text that means exactly it.
- `+t = text` stays what it is, `+t:text = text` can get another one. What it looks at has to live as long as it does.
- `text.address` is where it lies, as a number, for `linux.call`.
- A text is never allowed to outlive its bytes. A calculation can't answer a piece of its own memory, and a place can
  only remember text that is written in the program, or copy it into a note.
- `<` and the others compare texts byte by byte, like in a phone book.
- Arrays have a fixed size: `+a:u8[70] = 0`, `+b:u16[] = [1, 2, 3]`, `+c:note[20][5] = ""`. `text -> a[5..]` copies.
- Reaching past the end never happens: it doesn't compile, or the program stops with file and line.

At the top of a file, `limit = 100`, `name = "coal"` and `primes:u8 = [2, 3, 5]` are fixed values.

## Records

`Size = (w:u64, h:u64)` is one value with named parts: numbers, `bool`, `text`, notes up to 1024 bytes, other records
and arrays of all these with up to 1024 items. It has at least two parts, and never itself.

`Entry = (id:u32, name:u8[12], sizes:u64[4], tags:note[8][2])` has three arrays. `[1, 2, 3, 4]` fills one, 0 empties it, and a text
that is written in the code fills one of `u8` and leaves zeros behind it.

- `(3, 4)` becomes one where a record is wanted: `+s:Size = (3, 4)`, `(3, 4) -> Size`, `(3, 4) -> area`, an answer, a list.
- `s.w` reads a part, `5 -> s.w` changes one of a variable, `5 -> list[2].size.w` of an item in an array.
- `e.sizes[i]`, `e.sizes.length`, `*s : e.sizes { }` and `e.name[0..4]` as text work like with other arrays, and so do
  `5 -> e.sizes[i]`, `5 -> list[2].sizes[i]` and `text -> e.name[0..]`. Reaching past the end is noticed the same way.
- It is a value: creating, sending and answering copy it. With `text` in it, the rules for text count for all of it.
- `==` compares all parts, `<` the first one, and the next one when those are the same.
- `+s:Size = 0` is empty: every part is 0, false or without letters.
- In memory it looks like a C struct with the same parts. `text` is an address and a length, `note[n]` a length of 8
  bytes and then its bytes, rounded up to 8. An array is its items one after the other.
- Records are moved around whole, so big ones cost time. What is big belongs in a place.

## Blueprints

```
#Line[size](out) $queue:4096 {        size, needs and limits are all optional
    +bytes:u8[size] = 0               remembered, private, set once at creation
    <- text { }                       the main door: "x" -> line
    byte <- c:u8 { }                  a door with a name: 'x' -> line.byte
    clear <- { }                      takes nothing: -> line.clear
    count -> n:u64 { }                only answers: line.count
    at <- i:u64 -> c:u8 { }           takes and answers: 3 -> line.at
    status:u32 <- @4                  a register to read
    data -> @0                        a register to write
}
#Short(out) <- text { }               a place with only a main door
```

- Several values come in together: `<- (a:u8, b:u8)`, sent as `(1, 2) -> x`.
- Sending to the name behind `->` is the answer. Every path has to answer, the last answer counts.
- While a place is created it can already use its doors, `-> clear`, with what it has so far.
- Inside a place its doors are used by name alone. No door may lead back to itself: there is no recursion.
- A lowercase name that matches a blueprint or a type needs no `:`, so `(serial)` means `(serial:Serial)`.
- Needs can be places, numbers, `bool`, fixed text, and what comes from the machine: `port`, `memory`, `file`, `clock`,
  `random`, `linux`.
- `Line[80]()` creates one with a size. `line:Line[80]` is its type.
- `#List[size, Thing]` takes a number and a type: small letters are numbers, capital ones types that can be kept. Types left
  out are `u64`. `+x:Thing = 0` is the empty value of whatever it is. Every combination is compiled on its own, and only
  the doors that are used.
- `Ui(window)` needs no brackets when `#Ui[wide, high](window:Window[wide, high])` finds all of them in what it is handed.
- `<- text..` says that a text with values inside may come in pieces.
- With a door `at`, `x[i]` means `i -> x.at`, whatever `i` is. With `set`, `v -> x[i]` means `(i, v) -> x.set`. With `count` and
  `at`, `*v : x { }` walks through it.
- A place can hold other places. They are created with it and end with it.

**Groups.** `+crew:Worker[500]` has room for 500 and never takes more. `Worker(x) -> crew` answers its number and fails
when the group is full. `crew[i]`, `crew.count`, `crew.room`, `*w : crew { }`, `-w`, `-crew[i]`.

**Handing over.** `Screen(=> serial)` gives `serial` away: the name is gone afterwards. Without `=>`, a place is only
lent, and it can't end while someone still uses it.

## Calculations

`max <- (a:u64, b:u64) = a > b ? a ! b`, or with a block like a door. They own nothing, touch no hardware and need no
creating.

## Failing

`fail "why"` stops the door. Of a reason with values in it, 256 bytes are kept. The failure goes to whoever sent the message, and further up until someone catches it:

- `x -> y ! { }`, or with the reason `x -> y ! why { }`
- `x -> f ! 0` takes another value instead
- `+n = x -> f ! { }` creates `n`, so its block has to leave with `done`, `leave`, `next`, `fail` or `!!`

At the top of a Linux program an uncaught failure prints file, line and reason and ends it with status 1. In a kernel
it doesn't compile.

## Sending soon

- What is sent to the same place arrives in the order it was sent. `->` after `~>` sends off what is waiting first.
- The message is copied, so its memory can be reused right away.
- `$queue:65536` sets the size of the queue, 4096 bytes without it. When it is full, it is sent off.
- Leaving a block without `<~` doesn't compile, on any path. Waiting for the place that writes the file is enough.
- A `~>` that went wrong is reported at `<~`.
- Whoever sends decides: `~>` to a place makes what that place writes to files go soon as well.
- Hardware registers always get everything right away.

## Limits

`$stack:128` behind a door is a promise about everything it uses, measured on the finished machine code. If it can't be
kept, there is no program. A kernel's own stack is made as big as was proven to be needed.
`$heap:0` promises that nothing in here can grow, and is checked as well. Without arrays that grow there is no heap at all.

## Arrays that grow

`+items:Thing[..]` starts empty. `n -> items.length` makes it longer or shorter; what is new is empty. Everything else works as
with other arrays, and reaching past the end is noticed the same way.

- It never moves, so what points into it stays right while it grows. Making it shorter gives the memory back.
- Longer fails with `there is not that much memory` when there is none, so this can be caught.
- It ends with its block or its place.
- A kernel says how much of its memory may grow: `#Kernel(machine) $heap:1000000 { }`. That many bytes are cut off the end of
  the biggest free piece of memory before `machine.info` shows it to anybody, but never more than three quarters of that piece.
  Every growing array there takes a page of 4096 bytes at least, and one more for its table.

## Places with a core of their own

`#Worker(x) $core { }` runs beside everything else, on a thread of its own. Nothing else about it changes:

- `x ~> worker` copies the message into its queue (64 KB, or `$queue:n`) and goes on at once. It works through them in order.
- `<~ worker` waits until it is done, and reports its first failure. Leaving without it doesn't compile.
- `x -> worker` and asking it something first wait until it is done.
- Two of them can never touch the same thing. What a worker needs is copied (numbers, fixed text) or handed over for good with
  `=>`, together with everything behind it. Anything that would be shared doesn't compile.
- A record with `text` in it can't be sent, because the text would still belong to the sender. A `note` can.
- `+crew:Worker[8]` is a group as always, `*w : crew { x ~> w }`, `<~ crew`. `linux.cores` says how many cores there are.
- In a kernel, `machine.cores` says how many cores the computer has, and one of them is the kernel's own. Every worker gets
  a whole one, which sleeps when there is nothing to do. It needs `$heap`: about 100 KB each with the usual queue.
- When no core or memory is free there, `x ~> worker` does the work itself before it goes on. So the same kernel runs on one core,
  but then failures arrive right there and not at `<~`.
- When one core of a kernel stops with a message, all of them stop. `machine.enter` stays with the kernel's own core.
- Not for Mac programs.

## Imports

`<- dev { Serial, Vga }` looks for `dev.coal` next to the file, then in the library. `<- parts/bar { X }` and `<- ../bar { X }` start
at the folder of the file. A file never finds itself. Imports bring blueprints, records, calculations and fixed values, never access, and what is not used adds nothing. Two files can use the same names.

**Packages.** `coal get github.com/somebody/thing` puts the `.coal` files of a git repository into `packages/thing`, and
`coal get github.com/somebody/thing@v1.2 other_name` takes a version and another name. Then `<- thing { X }` means `thing.coal` in there,
and `<- thing/part { X }` any other file. What a package needs itself comes along.

`coal.lock` keeps source, commit and a SHA-256 sum. It belongs into your git, `packages` doesn't have to: `coal get` alone brings
back exactly what the lock says. A package that was changed, here or where it comes from, is refused. Nothing in a package is
run while it is fetched. The compiler never goes to the internet by itself.

## A Linux program

`#Main(linux)`. It contains no C library.

| | |
|---|---|
| `linux @ 0`, `@ 1`, `@ 2` | input, output, errors |
| `linux @ "path"` | a file. It is opened to read, to write (starting empty) or for both, depending on what the blueprint does with it |
| `text -> file` | writes all of it, or fails |
| `+n = file -> bytes` | reads into an array, answers how much. 0 is the end |
| `linux.args[i]`, `linux.count` | what was written behind the program's name |
| `linux.env["HOME"]` | a variable of the environment, fails when it is missing |
| `linux.env[i]`, `linux.env_count` | all of them, like `HOME=/home/ada` |
| `linux.clock.ms`, `linux.clock.unix` | time that only goes forward, and seconds since 1970 |
| `linux.random.next` | a random `u64` |

## A program for a Mac

`coal build FILE --mac` makes a program for Macs with an Intel processor out of a `#Main(linux)`, as long as nothing in it asks
Linux itself: files, arguments, the environment, time, random numbers and growing arrays work, windows and the network don't.

`#Main(mach)` is only for Macs. It has the same things under the name `mach`, and also

| | |
|---|---|
| `(28, 0) -> mach.trap` | asks Mach, the kernel inside: a number and up to six values |
| `(20, 0) -> mach.call` | asks the Unix around it. Below zero it is a mistake |

`lib/mach.coal` has `Mailbox`, a port that messages are sent to, and `Task`. Apple does not promise that these numbers stay the same.

## A kernel

`#Kernel(machine)`, or with memory that grows `#Kernel(machine) $heap:1000000`. It starts in 64-bit mode on one core, with the first GB of memory reachable at its own addresses.

| | |
|---|---|
| `machine @ 0x3F8` | handed over as a `port` or as `memory`, whatever the blueprint asks for |
| `machine.clock.ms` | milliseconds since the start |
| `machine.random.next` | not for secrets |
| `machine.cores` | how many cores there are |
| `machine.size` | all memory the kernel occupies, stack and page tables included |

| `machine.info` | address of what was found out before the start: screen, memory, processor speed, ACPI. A kernel that uses it starts in graphics mode, from a disk, with BIOS or UEFI |
| `machine.guest` | address of the registers of the program that runs under this kernel |
| `machine.enter` | runs that program until it asks for something, makes a mistake or a tick passes; answers which: 256, the number of the fault, or 32 |

- `machine` can be handed to places, as a need called `machine`. They can then create hardware places themselves.
- `machine @ (x + 8)`: an address may be calculated, in brackets. It is checked when it is used: memory of the kernel itself
  is refused, everything else is made reachable.
- A row of `u8` registers in memory is also text: `page.bytes[0..8]`, and `text -> fill[0..8]` in the place itself.
- `?? x` looks for a tenth of a millisecond, then the processor sleeps until the next interrupt.
- Interrupts never run your code, they only wake it. So nothing can happen in the middle of something else.
- The ports of the timer and the interrupt chip belong to the kernel's own clock and are refused.
- When the program stops itself, or the processor reports a fault, it says so on the serial port and on the screen, and halts.

## Asking Linux

`(39, 0) -> linux.call` sends a number and up to six values to Linux and answers what it says, as `i64`: below zero it is a
mistake. Texts, arrays and records in variables go as their address, and `x.address` is that address as a number. Nothing checks what Linux then does with it, so keep these in small places of
their own, like `lib/os.coal` does.

Things bigger than 16 KB never lie on the stack, they have a fixed place in the program and take no memory until they are used.
All of them together can be 1 GB. A program that could need more than 7 MB of stack doesn't compile.

## Tests

`test "name" { }` can stand in every file. `must x` ends the test when `x` is false. Tests can use `linux`.

## What is not there

- x86-64 only, and no protection between places except the one the compiler checks. Mac programs have one core.
- No recursion, and no arrays that grow in records.
- Programs for a Mac were never started on one. They run on `tests/mac.c`, which loads them and answers like Apple's kernel does, as
  far as its source says. Macs with Apple's own processors would have to translate them, and nobody has tried.
- `picture` reads PNG and nothing else. `sound` needs PulseAudio or PipeWire, and its files are WAV with 16 bits.
- Windows need a Wayland desktop, and the font has Latin letters only. The clipboard only takes text. Bars and what floats
  need `wlr-layer-shell`, which GNOME does not have. A window is drawn at most three times as big, and twice when it can
  have more than a million dots; the desktop does the rest, and that is less sharp.
- `serve` speaks IPv4 without encryption.
- `web` speaks HTTP/1.1 over IPv4. Its https knows TLS 1.3 and 1.2 and nothing older, RSA keys up to 4096 bits, and doesn't
  ask whether a certificate was called back. No expert has checked it.
- Without Clang, long calculations take longer, see the README. Both ways follow the same rules, and random programs are
  compared to make sure.
- The drivers in the library know NVMe, SATA, IDE, USB sticks, keyboards and mice, Intel's old network cards and FAT32. No Wi-Fi, no
  graphics cards.
- UEFI only starts disk images of kernels that use `machine.info`, and only with Secure Boot switched off.
- With Clang, Linux programs are built for the processor they are built on, and may not start on an older one. `--any` avoids that.
- Kernels were only ever started in QEMU, and so were their other cores. Nobody has started one on a real computer yet.
