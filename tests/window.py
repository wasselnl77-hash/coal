"""Runs examples/window.coal on a pretend desktop and uses it with the mouse and the keys: python3 tests/window.py PROGRAM"""
import sys
from desktop import Desktop

def must(ok, what):
    if not ok: print("FAIL window:", what); sys.exit(1)

d = Desktop([sys.argv[1]]); d.read(0.5)
must((d.title, d.app, d.size) == ("Coal", "coal", (480, 360)) and d.shows == 1, "title, name and size")
must(d.ping(), "answering whether it is still alive")
d.enter(5, 5); must(d.cursor == 1, "an arrow")
empty = d.pixels()
d.click(60, 90); must(d.cursor == 9, "a line over the field")
for k in (38, 24, 40): d.key(k)
umlaut = d.pixels()
d.key(14); lo = d.pixels(); d.key(41); d.key(18); d.key(14); must(d.pixels() == lo and lo != umlaut, "writing, deleting and accents")
d.key(14); d.key(14); d.move(5, 5); d.click(5, 5); must(d.pixels() == empty, "an empty field looks like before")
must(d.at(400, 134) == 0, "Big is not chosen"); d.click(400, 140); must(d.at(400, 134) == 0xFFFFFF, "Big is chosen")
d.click(40, 238); must(d.at(42, 238) == 0xFFFFFF, "the check is on"); d.click(40, 238); must(d.at(42, 238) == 0, "and off again")
d.move(180, 198); d.button(1); d.move(2000, 400); must(d.at(328, 190) == 0xFFFFFF, "the slider follows, also outside"); d.move(0, 0); must(d.at(35, 190) == 0xFFFFFF, "back to 0"); d.button(0)
d.move(300, 60); n = d.shows
for x in range(300, 310): d.move(x, 60)
must(d.shows == n, "nothing is drawn when nothing changes")
before = d.pixels(); d.key(15); d.key(15); d.key(57); must(d.pixels() != before, "tab and space")
for x, y, w, h in d.damage: must(x + w <= 480 and y + h <= 360 and h > 0, "only what is there changes")
d.key(1); must(d.program.wait(3) == 0, "Esc ends it")
e = Desktop([sys.argv[1]], bars=False); e.read(0.5); e.close(); must(e.program.wait(3) == 0, "closing the window")
f = Desktop([sys.argv[1]]); f.read(0.5); f.sock.close(); f.program.wait(3); must(b"desktop" in f.program.stderr.read(), "a desktop that goes away")
print("ok   a window with a mouse and keys")
