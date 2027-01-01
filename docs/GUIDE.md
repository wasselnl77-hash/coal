# Learning Coal

Every program on this page is run by `test.sh`, so what you read here works.

## Start

```
./install.sh           # once
coal new hello
coal run hello/main.coal
```

| Command | What it does |
|---|---|
| `coal run FILE` | builds and runs it, a kernel runs in QEMU |
| `coal open FILE` | boots a kernel in a window you can type in |
| `coal test FILE` | runs the tests inside the file |
| `coal check FILE` | only looks for mistakes, and shows all of them |
| `coal build FILE` | makes a program, or a kernel |
| `coal image FILE` | makes a bootable disk image with the kernel |
| `coal fmt FILE` | tidies up the indentation |

`run`, `test` and `open` make the machine code themselves and are done at once. `build` and `image` let Clang do it when it
is installed, which takes longer and gives faster programs. `--own` and `--clang` choose. What `run` and `test` make lies in
`~/.cache/coal`, so your folder stays clean and may belong to somebody else.

## Sending

In Coal you don't call functions. You create a place, and then you send things to it.

```coal
#Out(file) <- text { text -> file }

#Main(linux) {
    +out = Out(linux @ 1)
    "hello\n" -> out
}
```
```text
hello
```

- `#Out` is a blueprint. `(file)` is what a place needs to be created.
- `<- text { ... }` is what happens when a text comes in.
- `+out = Out(linux @ 1)` creates the place. `linux @ 1` is the terminal.
- `->` sends, and waits until it is done.

`#Out` can only write to the file it was handed. Nothing in Coal can reach something it wasn't given, so the few
lines in `#Main` tell you what the whole program can touch.

You don't have to write `Out` yourself, the library has one:

```coal
<- io { Out }

#Main(linux) {
    +out = Out(linux @ 1)
    +name = "Ada"
    "hello \(name), 6 * 7 = \(6 * 7)\n" -> out
}
```
```text
hello Ada, 6 * 7 = 42
```

`\(...)` puts a value into a text. Behind a `:` you say how it should look:

```coal
<- io { Out }

#Main(linux) {
    +out = Out(linux @ 1)
    "[\(42:6)] [\(42:-6)] [\(42:06)]\n" -> out
    "\(255:hex) \(2.0 / 3:.2) \(65:letter) \(3 > 2)\n" -> out
}
```
```text
[    42] [42    ] [000042]
ff 0.67 A true
```

## Remembering

`+x = 5` creates something that holds a value. There is no `x = 6`: changing it is sending, too.

```coal
<- io { Out }

#Main(linux) {
    +out = Out(linux @ 1)
    +x = 5
    x + 1 -> x
    "x is \(x)\n" -> out
}
```
```text
x is 6
```

A number without a type is a `u64`. The others are `u8 u16 u32` and `i8 i16 i32 i64`, which can be below zero:
`+x:i32 = -5`. Small numbers grow into bigger ones by themselves. Going back is something you say: `x -> u8`.

`1.5` is an `f64`, a decimal number. Whole and decimal numbers don't mix by themselves:

```coal
<- io { Out }
<- math { pi, round }

#Main(linux) {
    +out = Out(linux @ 1)
    +people = 3
    +share = 10.0 / (people -> f64)
    "\(share) is about \(share -> round), \(share -> u64) without the rest\n" -> out
    "\(2.0.root) \(pi * 2 * 2:.3)\n" -> out
}
```
```text
3.3333333333333335 is about 3, 3 without the rest
1.4142135623730951 12.566
```

## Asking and repeating

```coal
<- io { Out }

#Main(linux) {
    +out = Out(linux @ 1)
    *i : 1..6 {
        ? i == 3 { next }
        ? i == 5 { leave }
        "\(i) is \(i % 2 == 0 ? "even" ! "odd")\n" -> out
    }
}
```
```text
1 is odd
2 is even
4 is even
```

`?` asks, `!` is otherwise. `*i : 6` counts 0 to 5, `*i : 1..6` counts 1 to 5, `*b : "text"` goes through the letters,
`* x < 10 { }` repeats while something is true and `* { }` forever.

## Calculations

A calculation gets values, answers one, and touches nothing.

```coal
<- io { Out }

max <- (a:u64, b:u64) = a > b ? a ! b

sum_to <- n:u64 -> r:u64 {
    +sum = 0
    *i : n + 1 { sum + i -> sum }
    sum -> r
}

#Main(linux) {
    +out = Out(linux @ 1)
    "\((3, 9) -> max) \(100 -> sum_to)\n" -> out
}
```
```text
9 5050
```

## Places with several doors

```coal
<- io { Out }

#Account {
    +money:u64 = 0

    <- amount:u64 { money + amount -> money }

    take <- amount:u64 {
        ? amount > money { fail "there is not enough money" }
        money - amount -> money
    }

    left -> n:u64 { money -> n }
}

#Main(linux) {
    +out = Out(linux @ 1)
    +account = Account()
    100 -> account
    30 -> account.take
    "\(account.left) left\n" -> out
}
```
```text
70 left
```

The door without a name is the main one. `left -> n:u64` is a door that answers without getting anything. `money`
belongs to the place, nobody else can see it.

## When something goes wrong

`fail` stops and says why. Behind `!` you say what happens then.

```coal
<- io { Out }
<- num { number }

#Main(linux) {
    +out = Out(linux @ 1)
    "\("12x" -> number ! 0)\n" -> out

    +n = "99999999999999999999" -> number ! why {
        "\(why)\n" -> out
        !!
    }
    "\(n)\n" -> out
}
```
```text
0
this number is too big
```

If nobody catches a failure, the program ends with the file, the line and the reason. A kernel has nobody above it,
so there it doesn't compile until you say what should happen.

## Lists and text

```coal
<- io { Out }

days = ["mon", "tue", "wed"]

#Main(linux) {
    +out = Out(linux @ 1)
    *d : days {
        d[0..2] -> out
        " " -> out
    }
    +line:u8[8] = '.'
    "abc" -> line[2..]
    line[0..8] -> out
    -> out.line
}
```
```text
mo tu we ..abc...
```

`x[a..b]` starts at `a` and stops before `b`. Reaching past the end never touches other memory: it doesn't compile
where the compiler can see it, and everywhere else the program stops and says where.

`+t:text = ...` is a text that can move on to another piece. It only looks at bytes and never copies them, so it may
not live longer than they do:

```coal
<- io { Out }
<- text { word, after_word }

#Main(linux) {
    +out = Out(linux @ 1)
    +rest:text = "send things to places"
    * rest.length > 0 {
        "[\(rest -> word)]" -> out
        rest -> after_word -> rest
    }
    "\n" -> out
}
```
```text
[send][things][to][places]
```

A text with values inside is a text like any other: `"\(w) x \(h)" == "3 x 4"`. When you don't know how long it gets,
build it in a `Line`:

```coal
<- io { Out }
<- text { Line }

#Main(linux) {
    +out = Out(linux @ 1)
    +name = Line[40]()
    *i : 3 { "part\(i) " -> name }
    "\(name.all)has \(name.count) letters\n" -> out
}
```
```text
part0 part1 part2 has 18 letters
```

## Text that stays

`text` is something you look at. A `note` is something you keep: it has room for a copy, and you say how much.

```coal
<- io { Out }

#Main(linux) {
    +out = Out(linux @ 1)
    +name:note[20] = "Ada"
    "\(name) Lovelace" -> name
    "\(name) has \(name.length) letters\n" -> out

    +three:note[8][3] = "-"
    "two" -> three[1]
    *t : three { "[\(t)]" -> out }
    -> out.line
}
```
```text
Ada Lovelace has 12 letters
[-][two][-]
```

## Records

A record is one value with named parts. Its name starts with a capital letter.

```coal
<- io { Out }

Size = (w:u64, h:u64)
Window = (title:note[20], size:Size)

screens:Size = [(1920, 1080), (1280, 720)]

dots <- s:Size = s.w * s.h
turned <- s:Size -> r:Size = (s.h, s.w)

#Main(linux) {
    +out = Out(linux @ 1)
    *s : screens { "\(s.w) x \(s.h) has \(s -> dots) dots\n" -> out }

    +w:Window = ("Paint", (640, 480))
    800 -> w.size.w
    "\(w.title) is \(w.size.w) wide, turned it is \((w.size -> turned).w)\n" -> out
    "\(w.size == ((800, 480) -> Size))\n" -> out
}
```
```text
1920 x 1080 has 2073600 dots
1280 x 720 has 921600 dots
Paint is 800 wide, turned it is 480
true
```

Sending or creating one makes a copy. `<` looks at the first part, then at the next one, so a list of them can be
sorted. `+s:Size = 0` starts with nothing in it.

A part can also be an array. In memory it lies like in C, so this is how tables on a disk or from another program are read:

```coal
<- io { Out }

Entry = (id:u32, name:u8[8], sizes:u64[3])

#Main(linux) {
    +out = Out(linux @ 1)
    +list:Entry[2] = 0
    (7, "boot", [10, 20, 30]) -> list[0]
    (8, "data", 0) -> list[1]

    5 -> list[1].sizes[2]
    "base" -> list[1].name[0..4]
    *e : list {
        +sum = 0
        *s : e.sizes { sum + s -> sum }
        "\(e.id) \(e.name[0..4]) \(sum)\n" -> out
    }
}
```
```text
7 boot 60
8 base 5
```

## Things of any size, and many of one kind

```coal
<- io { Out }

#Stack[size] {
    +items:u64[size] = 0
    +used:u64 = 0
    <- x:u64 {
        ? used == size { fail "the stack is full" }
        x -> items[used]
        used + 1 -> used
    }
    count -> n:u64 { used -> n }
}

#Player(out, number:u64) {
    greet <- {
        "player \(number)\n" -> out
    }
}

#Main(linux) {
    +out = Out(linux @ 1)
    +stack = Stack[2]()
    1 -> stack
    2 -> stack
    3 -> stack ! why { "\(why)\n" -> out }

    +players:Player[10]
    *i : 3 { Player(out, i + 1) -> players }
    -players[1]
    *p : players { -> p.greet }
}
```
```text
the stack is full
player 1
player 3
```

`Player[10]` is a group with room for ten. It never takes more memory than that, and an eleventh one fails.

In the brackets of a blueprint, a small letter is a number and a capital one is a type. That is how the library's lists
hold whatever you want. Without a type it is `u64`.

```coal
<- data { List, Book }
<- io { Out }

Score = (points:u64, name:note[12])

#Pair[Thing] {
    +a:Thing = 0
    +b:Thing = 0
    <- (x:Thing, y:Thing) {
        x -> a
        y -> b
    }
    bigger -> t:Thing { a > b ? a ! b -> t }
}

#Main(linux) {
    +out = Out(linux @ 1)
    +scores = List[100, Score]()
    (30, "Ada") -> scores
    (10, "Bo") -> scores
    (20, "Cy") -> scores
    -> scores.sort
    *s : scores { "\(s.name) \(s.points), " -> out }
    "the best is \(scores[2].name)\n" -> out

    +ages = Book[100, 20]()
    36 -> ages["Ada"]
    "\(ages["Ada"]) \(ages["Bo"] ! 0)\n" -> out

    +pair = Pair[f64]()
    (1.5, 2.5) -> pair
    "\(pair.bigger)\n" -> out
}
```
```text
Bo 10, Cy 20, Ada 30, the best is Ada
36 0
2.5
```

`scores[2]` is `2 -> scores.at`, `x -> scores[2]` is `(2, x) -> scores.set`, and `*s : scores` works for every place that has
`count` and `at`. Yours can have them, too.

## Fast output

`~>` sends soon: many messages travel together. `<~` waits until all of them have arrived, and the program doesn't
compile if you forget it.

```coal
<- io { Out }

#Main(linux) {
    +out = Out(linux @ 1)
    *i : 3 { "fast\n" ~> out }
    <~ out
}
```
```text
fast
fast
fast
```

## Tests

Tests live next to the code. `coal test FILE` runs them.

```coal
double <- x:u64 = x * 2

test "double" {
    must (21 -> double) == 42
}
```

## A real program

Options, JSON, other programs and dates are all in the library. `programs/` has whole tools written with it: `json`
shows JSON nicely, `stats` calculates with a column of numbers, `look` searches folders, `cal` is a calendar.

```coal
<- io { Out }
<- json { Json, Quote }
<- run { Run }
<- time { Date }

#Main(linux) {
    +out = Out(linux @ 1)

    +doc = Json[1000]()
    "{\"users\": [{\"name\": \"Ada\", \"age\": 36}]}" -> doc.read
    +user = (0, "users[0]") -> doc.get
    "\((user, "name") -> doc.get -> doc.text) is \((user, "age") -> doc.get -> doc.whole)\n" -> out
    +quote = Quote[100]()
    "{\"said\": \("\"hi\"" -> quote)}\n" -> out

    +run = Run(linux)
    "echo" -> run
    "hello from another program" -> run
    +status = run.go
    "it answered \(status)\n" -> out

    +date = Date()
    1798639509 -> date
    "\(date.day_name), \(date.all)\n" -> out
}
```
```text
Ada is 36
{"said": "\"hi\""}
hello from another program
it answered 0
Wednesday, 2026-12-30 14:05:09
```

## Several things at once

A program that waits for one thing misses all the others. `wait` waits for as many as you like: in every round you say what
matters now, and get back what is there. Everything that can be waited for has a `number`, and 0 is what is typed.

```coal
<- io { Out }
<- run { Run }
<- wait { Wait }

#Main(linux) {
    +out = Out(linux @ 1)
    +wait = Wait[2](linux)
    +slow = Run(linux)
    +fast = Run(linux)
    "sh" -> slow
    "-c" -> slow
    "sleep 0.3; echo slow" -> slow
    "echo" -> fast
    "fast" -> fast
    -> slow.start
    -> fast.start

    * slow.running or fast.running {
        slow.number -> wait
        fast.number -> wait
        // Not longer than this, then wait.quiet is true
        2000 -> wait.within
        -> wait.go
        ? slow.number -> wait.has { ? slow.next { slow.piece -> out } ! { "status \(slow.wait)\n" -> out } }
        ? fast.number -> wait.has { ? fast.next { fast.piece -> out } ! { "status \(fast.wait)\n" -> out } }
    }
}
```
```text
fast
status 0
slow
status 0
```

What a `Run` can do besides:

| | |
|---|---|
| `"C" -> run["LC_ALL"]` | a variable it finds in its environment |
| `-> run.quiet` | it gets nothing to read, and nobody sees its complaints |
| `-> run.bound` | it ends when this program ends, however that happens |
| `-> run.talk`, `"hi" -> run.say`, `-> run.said_all` | gives it something to read |
| `-> run.quit`, `-> run.stop` | asks it to end, ends it now |
| `-> run.launch` | starts something that goes on by itself |

`Ending` from `wait` is Ctrl-C and the system asking the program to end: wait for `ending.number`, and when `ending.asked`
says yes, tidy up and go.

## Being a server

A `Host` has a place in the network, and every `Guest` is one connection, with room for what was said and is not dealt with
yet. Nothing here waits by itself, that is what `wait` is for.

```coal
<- io { Out }
<- serve { Host, Guest }
<- wait { Wait }

#Main(linux) {
    +out = Out(linux @ 1)
    +wait = Wait[2](linux)
    +host = Host(linux)
    +here = Guest[1000](linux)
    +there = Guest[1000](linux)

    // 0 takes any port that is free
    0 -> host.open
    (0x7F000001, host.port_is) -> there.visit
    "hello\n" -> there

    host.number -> wait
    -> wait.go
    ? host.number -> here.let_in { "somebody is here\n" -> out }
    here.number -> wait
    -> wait.go
    ? here.hear { "they say: \(here.said)" -> out }
}
```
```text
somebody is here
they say: hello
```

`host.open` lets in programs on this computer, and only `host.open_to_all` everybody who can reach it. `examples/server.coal` is a web
server for sixteen at once in 70 lines. Whoever says more than fits or doesn't read the answer is sent away.

## A window

`coal new mine window` starts with one. It needs no toolkit: `window` talks to the desktop (Wayland) and draws every dot
itself, `ui` has buttons, choices, lists, menus, sliders, checks and text fields. In every round you say what is there, and get back
what it is now.

```coal
<- letters { big }
<- ui { Ui }
<- window { Window, esc_key }

#Main(linux) {
    +w = Window[400, 200](linux)
    "Hello" -> w.open
    +ui = Ui(w)

    +name:note[40] = ""
    +times = 0
    * ui.next {
        -> ui.clear
        (24, 20, big, 0xFFFFFF, "Hello \(name)") -> w.write
        (24, 70, 352, name, 40) -> ui.field -> name
        ? (24, 132, 352, 40, "Pressed \(times) times") -> ui.button { times + 1 -> times }
        ? esc_key -> ui.key_is { leave }
    }
}
```

For games, take `w.wait_up_to` instead of `ui`: it answers an `Event` with keys and mouse, or nothing after some
milliseconds. `examples/window.coal` shows everything `ui` has. The window needs about 1 MB of memory, and 3 MB when everything is
twice as big.

A window keeps its size until you allow others. `Window[1920, 1080](linux)` is the biggest it can get, `(600, 400) -> w.resizable`
before `open` is how it starts, and `(300, 200) -> w.smallest` how small it may become. `w.wide_now` and `w.high_now` say what it is right now,
so calculate places from them in every round. Without `ui`, an `Event` of the kind `resized` tells you to draw again. Where the desktop
draws no title bar, like GNOME, the window brings its own.

`text -> w.copy` puts something on the clipboard, and `w.paste` answers what is there, up to 64 KB. Text fields already
do that with ctrl+C, X and V, and marking works with shift, ctrl+A, the mouse and a double click.

On a screen where everything is shown one and a half times or twice as big, a window draws itself that much bigger, and
stays sharp. You don't have to do anything for it: all places and sizes stay the same numbers.

`(x, y, w, "Red|Green|Blue", color) -> ui.pick` is a list that opens, `(x, y, w, h, "Copy|Paste|-|Delete") -> ui.menu` what a click with the
right button offers, and `(x, y, w, word, 64) -> ui.secret` a field for passwords: it shows dots, and nothing can be copied out of it.
For something of your own that reaches over the edge of the window, take `w.popup`, `w.to_popup` and `w.to_window`.

To wait for something else besides the window, say `run.number -> w.also` in every round before `ui.next`.

A window doesn't have to be a window. Before `open`:

- `top_edge -> w.panel` makes a bar at an edge of the screen, and other windows stay off it.
- `(top_edge | right_edge, 8) -> w.floats` puts it above all others, there and 8 away from the edges. When somebody clicks anywhere else,
  the event `unfocused` comes, which is a good moment to leave.

`examples/desktop/panel.coal` shows both. GNOME has no room for bars of programs: `open` fails there for a bar, and what should
float is a normal window. `unfocused` also comes for those.

## The web

```coal
<- io { Out }
<- web { Web }

#Main(linux) {
    +out = Out(linux @ 1)
    +web = Web(linux)
    "https://example.com" -> web.open ! why {
        "\(why)\n" -> out
        !!
    }
    * web.next { web.piece -> out }
}
```

`web.status` is the number of the answer, and `web.leads_to` where it went when the page has moved. `programs/get.coal` follows
that. With `https://`, the server has to prove who it is with a certificate the system trusts, otherwise `open` fails and says why.

The encryption is written in Coal: TLS 1.3 and 1.2. It was tested against OpenSSL and with changed, cut off and forged
conversations, but no expert has looked at it. Take it for pages and downloads, and nothing that would hurt you in the wrong hands.

## As much as you like

`+line:u8[80]` has room for 80 and not one more. When nobody knows how much is coming, leave the number open: `+all:u64[..]`
starts empty, and `n -> all.length` makes it as long as you want. The library has lists, texts and names that do this by themselves:

```coal
<- io { Out }
<- many { Index, Many }

#Main(linux) {
    +out = Out(linux @ 1)
    +numbers = Many[u64]()
    *i : 100_000 { i * i -> numbers }
    "\(numbers.count) numbers, the last is \(numbers[99_999])\n" -> out

    +ages = Index[u8]()
    ("Ada", 36) -> ages
    ("Linus", 21) -> ages
    "Ada is \(ages["Ada"])\n" -> out
}
```
```text
100000 numbers, the last is 9999800001
Ada is 36
```

`many` also has `Pile` for a text without an end and `Shelf` for many texts. All of it works in a kernel, too, once that
says how much may grow. `data` has the same with a fixed size.

## Several cores

A place with `$core` behind its name works beside everything else, on a core of its own. You send to it with `~>` and go on, and
wait with `<~` when you need what it found:

```coal
<- io { Out }

#Counter $core {
    +found = 0
    <- (from:u64, to:u64) { *n : from..to { ? n % 7 == 0 and n % 11 == 0 { found + 1 -> found } } }
    how_many -> n:u64 { found -> n }
}

#Main(linux) {
    +out = Out(linux @ 1)
    +crew:Counter[4]
    *i : 4 { Counter() -> crew }
    *i : 100 { (i * 10_000, (i + 1) * 10_000) ~> crew[i % 4] }
    <~ crew
    +all = 0
    *c : crew { all + c.how_many -> all }
    "\(all)\n" -> out
}
```
```text
12988
```

Two of them can never get in each other's way: what a worker needs is copied or handed over for good with `=>`, and everything
else doesn't compile. `linux.cores` says how many cores there are. It pays off for work that takes longer than sending it.

## Pictures and sound

`picture` reads and writes PNG, and `view` shows one in a window, in any size:

```coal
<- io { Out }
<- picture { Picture }

#Main(linux) {
    +out = Out(linux @ 1)
    +p = Picture(1_000_000)
    (64, 64, 0xFF000000) -> p.make
    *i : 64 { (i, i, 0xFFFF8000) -> p.put }
    -> p.write
    "\(p.wide) x \(p.high) dots in \(p.png.length < 1000 ? "less" ! "more") than 1000 bytes\n" -> out
}
```
```text
64 x 64 dots in less than 1000 bytes
```

`examples/desktop/picture.coal` is a small picture viewer. `sound` plays and records, see `examples/sound.coal`:

```coal
<- sound { Speaker }

#Main(linux) {
    ? linux.count == 0 { !! }
    +s = Speaker(linux)
    (48000, 1) -> s.open
    (440.0, 300) -> s.beep
    -> s.finish
}
```

## Several files

`<- shapes { area }` looks for `shapes.coal` next to the file, then in the library. `<- parts/shapes { area }` looks into a
folder, `<- ../shared/shapes { area }` into one above.

Code of others comes with `coal get github.com/somebody/thing`, and then `<- thing { X }` finds it. Put `coal.lock` into your git: it
makes sure that everybody gets exactly the same.

While you work, `coal watch main.coal` runs the program again whenever you save, `coal test .` runs the tests of a whole folder,
`coal bench main.coal` says how long it takes, and `coal doc many` shows what is in a module.

## A kernel

`#Kernel` instead of `#Main`, and there is no Linux below it any more.

```coal
<- dev { Vga, Cursor, Window, Keyboard, Letters }

#Kernel(machine) {
    +vga = Vga(machine @ 0xB8000)
    +cursor = Cursor(machine @ 0x3D4)
    +window = Window(vga, 0, 0, 80, 25)
    +keyboard = Keyboard(machine @ 0x60)
    +letters = Letters()

    "\fThis is all there is. Type something.\n" -> window.text
    * {
        ?? keyboard.status & 1
        +letter = keyboard.code -> letters
        ? letter >= ' ' or letter == '\n' { letter -> window }
        window.place -> cursor
    }
}
```

`?? x` waits until something is true, and the processor sleeps meanwhile. `coal open FILE` boots it in a window.
A device you write yourself is only its registers:

```coal
#Serial(port) {
    data   -> @0
    status <- @5
    <- text {
        *b : text {
            ?? status & 0x20
            b -> data
        }
    }
}

#Kernel(machine) {
    +serial = Serial(machine @ 0x3F8)
    "hello from the serial port\n" -> serial
    !!
}
```
```text
hello from the serial port
```

Decimal numbers, records and everything else work like in a Linux program. Memory that grows and places with a core of their
own need one more thing: how much memory they may take.

```coal
<- dev { Serial }
<- many { Many }

#Sum $core {
    +all:u64 = 0
    <- (from:u64, to:u64) { *i : from..to { all + i -> all } }
    so_far -> n:u64 { all -> n }
}

#Kernel(machine) $heap:1000000 {
    +serial = Serial(machine @ 0x3F8)

    +list = Many[f64]()
    *i : 1000 { (i -> f64) / 4 -> list ! { } }
    "\(list.count) numbers, the last is \(list[999])\n" -> serial ! { }

    +crew:Sum[3]
    *i : 3 { Sum() -> crew ! { } }
    *i : 30 { (i * 1000, (i + 1) * 1000) ~> crew[i % 3] ! { } }
    <~ crew ! { }
    +sum = 0
    *s : crew { sum + s.so_far -> sum }
    "\(sum)\n" -> serial
    !!
}
```
```text
1000 numbers, the last is 249.75
449985000
```

`machine.cores` says how many cores there are. Where none is free, the work is simply done right away, so this runs everywhere.
`examples/cores.coal` paints a picture with all of them.

The library has drivers for bigger ones: memory, disks, USB, network cards and FAT32. `examples/drivers.coal` looks at every disk of a
computer with them. A disk that `coal image` didn't make can only be read, until you say `-> disk.trust`.

`examples/small-os/` is a small system built like this, and `os/` a big one with windows, files and a network.

## The library

| Module | What is in it |
|---|---|
| `io` | `Out`, `Lines`, `Pieces`, `Whole`: writing, reading line by line, in big pieces or all at once |
| `args` | `Args`: options and words behind the name of the program |
| `json` | `Json` reads and finds, `Quote` writes texts |
| `run` | `Run`: starts other programs, reads what they say, talks to them and ends them |
| `wait` | `Wait`: for several things at once, `Ending`: Ctrl-C and being asked to end |
| `serve` | `Host` and `Guest`: being the one others connect to |
| `color` | `Colors` for the terminal, empty where nobody sees them |
| `time` | `Date`, `Zone` with summer time, `days`, names of days and months |
| `math` | `pi`, `sin cos tan atan angle exp ln log10 pow round down up`, and `Row` for many decimal numbers |
| `float` | `Shown` and `Reader`: decimal numbers to text and back, exactly |
| `num` | `max min abs between gcd power root ones is_prime`, `number signed hex` from text, `Decimal Hex` to text |
| `text` | `trim word after_word part find contains starts ends compare upper lower`, and `Line` to build a text |
| `many` | `Many Pile Shelf Index`: the same without an end, and texts that grow |
| `picture`, `view` | `Picture`: reads and writes PNG, and `View` shows it in a window |
| `sound` | `Speaker`, `Microphone`, and `Wav` for files |
| `pack` | `Pack` and `Unpack`: gzip, zlib and what is inside of them |
| `data` | `List Queue Map Book` for things of any type, `Texts Bits`, all with a fixed size |
| `window` | `Window`: dots, lines, text, mouse, keys, popups and the clipboard on a Linux desktop, also as a bar or floating |
| `ui` | `Ui`: buttons, choices, lists, menus, sliders, checks, text fields and passwords for it |
| `letters`, `sharp`, `shapes` | the font, in the sizes `small`, `normal` and `big`, and for screens where everything is bigger |
| `settings` | `Settings`: what a program remembers until next time |
| `hash` | `Quick`, `Crc32`, `Sha256`, `Sha512`, and `Signed` with a key (HMAC) |
| `os` | `Console` for whole windows with keys and mouse, `Folder Paths Nap`, `Socket Names` for the network. `paths.secret` writes a file only you can read |
| `web` | `Web`: asks a web server for something, http or https, and `Address` to follow links |
| `tls` | `Tls`: talks with a server so that nobody else can read it |
| `cert` | `Trust`: whether a server is who it says it is, `Signatures`, `read_cert` |
| `seal`, `aes` | `Seal` and `Aes`: hide text and notice changes (ChaCha20-Poly1305, AES-128-GCM) |
| `curve`, `mod` | `Secret` for keys with somebody far away, `Curve` for signatures, `Mod`: big numbers modulo another one |
| `dev` | `Serial Vga Cursor Window Keyboard Letters Calendar Pci` for kernels |
| `ram`, `pci`, `disk`, `usb`, `card`, `net`, `fat` | drivers for kernels: `Ram Pci Disk Usb Card Net Fat Open` |
| `mach` | `Mailbox` and `Task`: ports and messages of the kernel in a Mac |

The files in `lib/` are short and have their tests at the end, which are also examples.
