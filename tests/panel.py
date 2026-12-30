"""Uses examples/desktop/panel.coal on a pretend desktop: bars, what floats, popups, passwords and bigger screens: python3 tests/panel.py PROGRAM WINDOW BESIDE"""
import sys
from desktop import Desktop

def must(ok, what):
    if not ok: print("FAIL panel:", what); sys.exit(1)
def panel(**more): d = Desktop([sys.argv[1]], **more); d.read(0.6); return d
CTRL = 4

d = panel(layers=4, fractions=True, scale=1.5); l = d.surfaces[d.main]["layer"]
must(l["name"] == "coal" and l["over"] == 3 and l[0] == (320, 268) and l[1] == (1 | 8,) and l[3] == (12,) * 4 and d.size == (480, 402), "in the corner, one and a half times as big")
must(d.behind and d.surfaces[d.behind]["layer"]["over"] == 2, "something behind it that notices clicks")
d.give_keys(); must(d.interactive == [0, 1, 2] or d.interactive == [1, 2], f"first all keys, then only when wanted: {d.interactive}")
red = lambda: any(b[2] > 200 and b[1] < 110 for b in (d.pixels()[i:i + 4] for i in range(0, 480 * 80 * 4, 4)))
must(not red(), "white at first"); d.enter(100, 80); d.button(1); must(not d.popup, "nothing before the button is up"); d.button(0)
must(d.popup and d.place[1] == (272, 128) and d.place[2] == (24, 66, 272, 34) and d.what[d.popup_parent] == "layer" and d.picture(d.popup)[:2] == (408, 192) and d.grabbed, "a list below it")
must(d.at(4, 4, d.popup) == 0xFFFFFF and d.at(4, 60, d.popup) == 0x1E1E1E, "the first one is marked")
d.enter(20, 40, d.popup); must(d.at(4, 4, d.popup) == 0x1E1E1E and d.at(4, 60, d.popup) == 0xFFFFFF, "the mark follows the mouse"); n = d.shows; d.move(30, 41); must(d.shows == n, "nothing new, nothing drawn")
d.button(1); d.button(0); must(not d.popup and red(), "red was taken")
d.enter(100, 80); d.button(1); d.button(0); d.end_popup(); must(not d.popup and d.program.poll() is None, "a click elsewhere closes the list")
d.click(100, 80); d.enter(9, 9, d.behind); d.button(1); d.button(0); must(not d.popup and d.program.poll() is None, "also when the desktop leaves that to us"); d.enter(5, 5)
d.click(100, 80); must(d.popup, "and it opens again"); d.click(100, 240); must(not d.popup and d.program.poll() is None, "a click in the window closes the list and does nothing else")
d.click(100, 80); d.key(108); d.key(108); d.key(28); must(not d.popup and not red(), "with the keys"); d.click(100, 80); d.key(1); must(not d.popup and d.program.poll() is None, "Esc closes only the list")
d.click(100, 140); [d.key(k) for k in (38, 24, 40, 21, 38)]; full = d.pixels(); d.key(30, CTRL); d.key(46, CTRL); must(not hasattr(d, "selected"), "a password is not copied")
d.key(14); must(d.pixels() != full, "but it can be deleted"); one = d.pixels(); d.key(38); two = d.pixels(); d.key(14); d.key(21); must(d.pixels() == two and one != two, "every letter looks the same")
d.key(14); d.copied("abc"); d.key(47, CTRL); d.move(200, 200); d.button(1, 273); d.button(0, 273); must(d.popup and d.place[1][1] == 128 and d.place[2] == (200, 200, 1, 1), "a menu where the mouse is")
d.enter(20, 80, d.popup); d.button(1); d.button(0); must(d.popup, "a line between others cannot be taken"); d.enter(20, 40, d.popup); d.button(1); before = d.pixels(); d.button(0); must(not d.popup and d.pixels() != before, "the second one is taken")
d.rescale(2); must(d.size == (640, 536), "twice as big now"); d.rescale(1); must(d.size == (320, 268), "and as it is")
d.enter(5, 5, d.behind); d.button(1); must(d.program.wait(3) == 0, "a click anywhere else closes it")
d = panel(layers=4, fractions=True); d.give_keys(); d.give_keys(0); must(d.program.wait(3) == 0, "when somebody else gets the keys, too")
d = panel(layers=3); d.give_keys(); must(d.interactive == [1] and not d.behind, "an older desktop"); d.program.kill()
d = panel(scale=2); must(d.size == (640, 536) and d.surfaces[d.main]["scale"] == 2 and d.limits[7] == (320, 268), "a window on a desktop without all that")
d.enter(100, 80); d.button(1); d.button(0); must(d.popup and d.surfaces[d.popup]["scale"] == 2 and d.what[d.popup_parent] == "xdg_surface", "with a list, twice as big"); d.close(); must(d.program.wait(3) == 0, "closing it")
d = panel(bars=False); d.enter(100, 80 + 36); d.button(1); d.button(0); must(d.place[2] == (24, 66 + 36, 272, 34), "a list below our own bar"); d.program.kill()

def bar(**more): d = Desktop([sys.argv[1], "bar"], **more); d.read(0.4); return d
d = bar(layers=4, screen=(2560, 1440), scale=1.25, fractions=True); l = d.surfaces[d.main]["layer"]
must(d.size == (3200, 35) and l[0] == (0, 28) and l[1] == (1 | 4 | 8,) and l[2] == (28,) and not d.behind, "a bar over the whole edge")
d.enter(9, 9); d.button(1); must(d.program.wait(3) == 0, "a click on it")
d = Desktop([sys.argv[1], "bar"]); d.read(0.4); d.program.wait(3); must(b"no room for bars" in d.program.stderr.read(), "no bars on this desktop")

for scale, size in ((1.25, (600, 450)), (1.5, (720, 540)), (1.75, (840, 630)), (2, (960, 720)), (3, (960, 720))):
    d = Desktop([sys.argv[2]], scale=scale, fractions=True); d.read(0.6); d.enter(5, 5); d.click(400, 140)
    k = d.size[0] / 480
    # A window that can get as big as 1920 x 1200 has room for twice that, and the desktop makes the rest bigger
    must(d.size == size or scale == 3 and d.size[0] >= 960, f"{scale} times as big: {d.size}"); must(d.at(round(400 * k), round(134 * k)) == 0xFFFFFF, "a click hits what is there")
    d.resize(1920, 1200); must(abs(d.size[0] / 1920 - min(scale, 2)) < 0.05, f"as big as it gets: {d.size}"); d.key(1); must(d.program.wait(3) == 0, "Esc ends it")
d = Desktop([sys.argv[3]]); d.read(0.4); d.enter(5, 5); [d.move(x, 9) for x in range(5, 9)]; d.read(0.5); d.read(0.5); d.key(1); must(d.program.wait(3) == 0, "Esc ends it")
said = d.program.stdout.read(); must(said.startswith(b"hello after 7 in ") and int(said.split()[4]) < 7, f"another program ends the waiting, once: {said}")
print("ok   bars, panels, popups, passwords and bigger screens")
