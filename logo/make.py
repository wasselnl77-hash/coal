#!/usr/bin/env python3
"""Draws the Coal logo as plain one-colour SVG paths."""
import pathlib
here = pathlib.Path(__file__).resolve().parent

def path(polys): return "".join("M"+"L".join(f"{x:.1f} {y:.1f}" for x, y in p)+"Z" for p in polys)
# The word as four slabs with chipped corners and thin cuts
def move(polys, dx, dy=0, k=1): return [[(x*k+dx, y*k+dy) for x, y in p] for p in polys]
c_ = [[(14,0),(70,0),(82,11),(82,39),(40,39),(40,61),(82,61),(82,100),(9,100),(0,88),(0,17)]]
o_ = [[(8,0),(76,0),(86,14),(86,84),(74,100),(17,100),(0,91),(0,10)], [(34,30),(34,70),(52,70),(52,30)]]
a_ = [[(24,0),(66,0),(90,100),(56,100),(53,78),(37,78),(34,100),(0,100)], [(42,34),(39,58),(51,58),(48,34)]]
l_ = [[(0,0),(26,0),(34,9),(34,66),(72,66),(72,90),(63,100),(0,100)]]
word = c_ + move(o_, 90) + move(a_, 180) + move(l_, 276)

# The icon: a hard block with an arrow driven into it: what is left is a C
arrow = [[(28,8),(172,8),(192,30),(192,78),(124,78),(124,46),(66,100),(124,154),(124,122),(192,122),(192,192),(24,192),(8,168),(8,34)]]

def write(name, box, polys):
    """Black, white, and one that takes the colour of the text around it."""
    d = path(polys)
    for suffix, fill in (("", "currentColor"), ("-black", "#000"), ("-white", "#fff")):
        (here/f"{name}{suffix}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}"><title>Coal</title><path fill="{fill}" fill-rule="evenodd" d="{d}"/></svg>\n')

write("coal-icon", "0 0 200 200", arrow)
write("coal-word", "0 0 348 100", word)
# Icon and word on one line, centred on the arrow.
k = 1.32
lock = arrow + move(word, 236, 100 - 50*k, k)
write("coal-logo", f"0 0 {236 + 348*k + 8:.0f} 200", lock)
print("ok")
