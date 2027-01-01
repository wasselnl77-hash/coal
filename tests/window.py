"""Runs examples/window.coal on a pretend desktop and uses it with the mouse and the keys: python3 tests/window.py PROGRAM"""
import struct, sys, time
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

# Copying and pasting: L O C, then all of it is marked
d = Desktop([sys.argv[1]]); d.read(0.5); d.enter(5, 5); d.click(60, 90)
CTRL, SHIFT = 4, 1
for k in (38, 24, 46, 40): d.key(k)
d.key(30, CTRL); d.key(46, CTRL); must(d.pasted() == "locä" and d.pasted("text/plain;charset=utf-8") == "locä", "copying for others")
full = d.pixels(); d.key(45, CTRL); must(d.pasted() == "locä" and d.pixels() != full, "cutting"); blank = d.pixels()
d.key(47, CTRL); d.key(47, CTRL); d.key(105, SHIFT); d.key(105, SHIFT); d.key(46, CTRL); must(d.pasted() == "cä", "pasting what was copied here, marking with shift")
d.key(102); d.key(106, SHIFT | CTRL); d.key(46, CTRL); must(d.pasted() == "locälocä", "a whole word")
d.key(14); must(d.pixels() == blank, "deleting what is marked")
d.copied("Grüße\nan alle"); d.key(47, CTRL); d.key(30, CTRL); d.key(46, CTRL); must(d.pasted() == "Grüße an alle", "pasting from others, on one line")
d.move(33, 90); d.button(1); d.move(400, 90); d.button(0); d.key(46, CTRL); must(d.pasted() == "Grüße an alle", "marking with the mouse")
d.click(50, 90); d.click(50, 90); d.key(46, CTRL); must(d.pasted() == "Grüße", "twice is a word")
d.copied("ä" * 5000); d.key(30, CTRL); d.key(47, CTRL); d.key(30, CTRL); d.key(46, CTRL); must(d.pasted() == "ä" * 20, "as much as fits, no half letters")
d.copied("no", ["image/png"]); d.key(47, CTRL); d.copied(None); d.key(47, CTRL); d.read(1.5); must(d.ping(), "somebody who never answers")

# The key goes up while the program waits for that somebody: it was pressed once, so it asks once
g = Desktop([sys.argv[1]]); g.read(0.5); g.enter(5, 5); g.click(60, 90); g.copied(None); g.wanted = 0; g.mods(CTRL)
for down in (1, 0): g.serial += 1; g.event(g.ids["wl_keyboard"], 3, struct.pack("<IIII", g.serial, 1, 47, down)); time.sleep(0.3)
g.mods(0); time.sleep(3); g.read(0.2); must(g.wanted == 1, f"a key that is up writes again, {g.wanted} times"); g.close()

# Another size
d.resize(1000, 700); must(d.size == (1000, 700) and d.at(960, 140) == 0xFFFFFF or d.at(967, 140) != 0, "a bigger window")
d.resize(5000, 5000); must(d.size == (1920, 1200), "not bigger than it can be"); d.resize(10, 10); must(d.size == (400, 340), "not smaller than it may be")
must(d.limits == {7: (1920, 1200), 8: (400, 340)}, "the desktop knows")

# A desktop that gives windows no bar and has no mouse arrows, like GNOME
e = Desktop([sys.argv[1]], bars=False, shapes=False); e.read(0.5); must(e.size == (480, 396) and e.at(5, 30) == 0x1E1E1E and e.at(5, 40) == 0, "a bar of our own")
if len(sys.argv) > 2: e.png(sys.argv[2])
e.enter(200, 200); must(e.arrow, "an arrow of our own")
e.click(40, 238 + 36); must(e.at(42, 238 + 36) == 0xFFFFFF, "a click below the bar")
e.move(200, 15); e.button(1); must(e.dragged == e.serial, "moving it"); e.button(0)
e.move(478, 394); e.button(1); e.button(0); e.click(480 - 60, 15); e.click(480 - 100, 15); must(e.asked == [("resize", 10), "big", "away"], "edges and buttons")
e.resize(1300, 800, 1); must(e.size == (1300, 800) and e.at(1295, 10) == 0x1E1E1E and e.at(5, 790) == 0, "as big as the screen")
e.asked = []; e.move(1299, 400); e.button(1); e.button(0); e.click(1300 - 60, 15); must(e.asked == ["small again"], "and back")
e.click(1300 - 20, 15); must(e.program.wait(3) == 0, "the cross ends it")
e = Desktop([sys.argv[1]], bars=False); e.read(0.5); e.close(); must(e.program.wait(3) == 0, "closing the window")
f = Desktop([sys.argv[1]]); f.read(0.5); f.sock.close(); f.program.wait(3); must(b"desktop" in f.program.stderr.read(), "a desktop that goes away")
print("ok   a window with a mouse, keys, a clipboard, a bar and other sizes")
