#!/usr/bin/env python3
"""The font of the Coal OS: 8 x 16 dots, drawn for it. Every line: the letter, the first row, then a byte per row.
Writes ../font.coal, and a picture with all letters if a file name is given. Codes above 127 are the old PC ones."""
import pathlib, sys
G = {}
def g(c, row, dots): G[c if isinstance(c, int) else ord(c)] = [0]*row+[int(x, 16) for x in dots.split()]
def r(c, row, dots, times): g(c, row, " ".join([dots]*times))
for line in """A 2 38 6C C6 C6 C6 FE C6 C6 C6 C6
B 2 FC C6 C6 C6 FC C6 C6 C6 C6 FC
C 2 7C C6 C0 C0 C0 C0 C0 C0 C6 7C
D 2 F8 CC C6 C6 C6 C6 C6 C6 CC F8
E 2 FE C0 C0 C0 FC C0 C0 C0 C0 FE
F 2 FE C0 C0 C0 FC C0 C0 C0 C0 C0
G 2 7C C6 C0 C0 C0 DE C6 C6 C6 7C
H 2 C6 C6 C6 C6 FE C6 C6 C6 C6 C6
I 2 7E 18 18 18 18 18 18 18 18 7E
J 2 1E 06 06 06 06 06 C6 C6 C6 7C
K 2 C6 CC D8 F0 E0 F0 D8 CC C6 C6
L 2 C0 C0 C0 C0 C0 C0 C0 C0 C0 FE
M 2 C6 EE FE D6 D6 C6 C6 C6 C6 C6
N 2 C6 E6 E6 F6 D6 DE CE CE C6 C6
O 2 7C C6 C6 C6 C6 C6 C6 C6 C6 7C
P 2 FC C6 C6 C6 C6 FC C0 C0 C0 C0
Q 2 7C C6 C6 C6 C6 C6 C6 D6 CE 7E 03
R 2 FC C6 C6 C6 FC F0 D8 CC C6 C6
S 2 7C C6 C0 C0 7C 06 06 06 C6 7C
T 2 7E 18 18 18 18 18 18 18 18 18
U 2 C6 C6 C6 C6 C6 C6 C6 C6 C6 7C
V 2 C6 C6 C6 C6 C6 C6 6C 6C 38 38
W 2 C6 C6 C6 C6 C6 D6 D6 FE EE C6
X 2 C6 C6 6C 6C 38 38 6C 6C C6 C6
Y 2 66 66 66 66 3C 18 18 18 18 18
Z 2 FE 06 0C 0C 18 30 60 60 C0 FE
0 2 7C C6 CE DE D6 D6 F6 E6 C6 7C
1 2 18 38 78 18 18 18 18 18 18 7E
2 2 7C C6 06 06 0C 18 30 60 C0 FE
3 2 7C C6 06 06 3C 06 06 06 C6 7C
4 2 0C 1C 3C 6C CC CC FE 0C 0C 0C
5 2 FE C0 C0 C0 FC 06 06 06 C6 7C
6 2 3C 60 C0 C0 FC C6 C6 C6 C6 7C
7 2 FE 06 06 0C 0C 18 18 30 30 30
8 2 7C C6 C6 C6 7C C6 C6 C6 C6 7C
9 2 7C C6 C6 C6 C6 7E 06 06 0C 78
a 5 7C 06 7E C6 C6 C6 7E
b 2 C0 C0 C0 FC C6 C6 C6 C6 C6 FC
c 5 7C C6 C0 C0 C0 C6 7C
d 2 06 06 06 7E C6 C6 C6 C6 C6 7E
e 5 7C C6 C6 FE C0 C6 7C
f 2 1E 30 30 7C 30 30 30 30 30 30
g 5 7E C6 C6 C6 C6 C6 7E 06 06 7C
h 2 C0 C0 C0 FC C6 C6 C6 C6 C6 C6
i 2 18 18 00 38 18 18 18 18 18 3C
j 2 0C 0C 00 1C 0C 0C 0C 0C 0C 0C 0C 0C 78
k 2 C0 C0 C0 CC D8 F0 E0 F0 D8 CC
l 2 38 18 18 18 18 18 18 18 18 3C
m 5 EC FE D6 D6 D6 D6 D6
n 5 FC C6 C6 C6 C6 C6 C6
o 5 7C C6 C6 C6 C6 C6 7C
p 5 FC C6 C6 C6 C6 C6 FC C0 C0 C0
q 5 7E C6 C6 C6 C6 C6 7E 06 06 06
r 5 DC E6 C0 C0 C0 C0 C0
s 5 7E C0 C0 7C 06 06 FC
t 3 30 30 7C 30 30 30 30 30 1E
u 5 C6 C6 C6 C6 C6 C6 7E
v 5 C6 C6 C6 C6 6C 6C 38
w 5 C6 C6 D6 D6 D6 FE 6C
x 5 C6 C6 6C 38 6C C6 C6
y 5 C6 C6 C6 C6 C6 C6 7E 06 06 7C
z 5 FE 06 0C 38 60 C0 FE
! 2 18 18 18 18 18 18 18 00 18 18
" 2 66 66 66
# 3 6C 6C FE 6C 6C 6C FE 6C 6C
$ 1 18 7E C0 C0 C0 7C 06 06 06 FC 18
% 2 C2 C6 06 0C 18 30 60 C0 C6 86
& 2 38 6C 6C 38 76 DC CC CC CC 76
' 2 18 18 18
( 2 0C 18 30 30 30 30 30 30 18 0C
) 2 30 18 0C 0C 0C 0C 0C 0C 18 30
* 4 66 3C FF 3C 66
+ 5 18 18 7E 18 18
, 10 18 18 18 30
- 7 7E
. 10 18 18
/ 2 06 06 0C 0C 18 18 30 30 60 60
: 5 18 18 00 00 00 18 18
; 5 18 18 00 00 00 18 18 30
< 3 06 0C 18 30 60 30 18 0C 06
= 5 7E 00 00 7E
> 3 60 30 18 0C 06 0C 18 30 60
? 2 7C C6 06 0C 18 18 18 00 18 18
@ 2 7C C6 C6 DE DE DE DE DC C0 7C
[ 2 3C 30 30 30 30 30 30 30 30 3C
\\ 2 60 60 30 30 18 18 0C 0C 06 06
] 2 3C 0C 0C 0C 0C 0C 0C 0C 0C 3C
^ 1 10 38 6C C6
_ 13 FE
` 1 30 18 0C
{ 2 0E 18 18 18 70 70 18 18 18 0E
| 1 18 18 18 18 18 18 18 18 18 18 18 18
} 2 70 18 18 18 0E 0E 18 18 18 70
~ 6 76 DC""".splitlines():
    c, row, dots = line.split(" ", 2); g("\\" if c == "\\\\" else c, int(row), dots)
def dots_on(c, base, row=2, top="6C 6C"): g(c, 0, "00 "*row+top); G[c] = [a | b for a, b in zip(G[c]+[0]*16, G[ord(base)]+[0]*16)][:16]
dots_on(0x84, "a"); dots_on(0x94, "o"); dots_on(0x81, "u")                               # ä ö ü
g(0x8E, 0, "6C 6C 00 38 6C C6 C6 FE C6 C6 C6 C6"); g(0x99, 0, "6C 6C 00 7C C6 C6 C6 C6 C6 C6 C6 7C"); g(0x9A, 0, "6C 6C 00 C6 C6 C6 C6 C6 C6 C6 C6 7C")
g(0xE1, 2, "78 CC CC CC D8 CC C6 C6 C6 DC C0"); dots_on(0x82, "e", 1, "0C 18 30"); dots_on(0x85, "a", 1, "30 18 0C"); dots_on(0x8A, "e", 1, "30 18 0C")
g(0xF8, 1, "38 6C 6C 38"); g(0xE6, 5, "C6 C6 C6 C6 C6 C6 FC C0 C0 C0"); g(0x15, 2, "7C C6 60 38 6C C6 6C 38 0C C6 7C"); g(0xFD, 1, "70 18 30 60 78"); g(0xEE, 3, "3E 60 FC 60 60 FC 60 3E")
g(0xF1, 4, "18 18 7E 18 18 00 7E"); g(0xF6, 4, "18 18 00 7E 00 18 18"); g(0x9E, 4, "00 C6 6C 38 6C C6")
# lines, blocks, arrows
for c, up, down, left, right in ((0xC4,0,0,1,1),(0xB3,1,1,0,0),(0xDA,0,1,0,1),(0xBF,0,1,1,0),(0xC0,1,0,0,1),(0xD9,1,0,1,0),(0xC3,1,1,0,1),(0xB4,1,1,1,0),(0xC2,0,1,1,1),(0xC1,1,0,1,1),(0xC5,1,1,1,1)):
    G[c] = [0x18*up]*7+[0x18 | 0xF8*left | 0x1F*right]+[0x18*down]*8
G[0xDB] = [255]*16; G[0xDF] = [255]*8; G[0xDC] = [0]*8+[255]*8; G[0xDD] = [0xF0]*16; G[0xDE] = [0x0F]*16
G[0xB0] = [0x88, 0, 0x22, 0]*4; G[0xB1] = [0xAA, 0x55]*8; G[0xB2] = [0xEE, 0xFF, 0xBB, 0xFF]*4; G[0xFE] = [0]*4+[0x7E]*7
g(0x07, 6, "3C 3C 3C 3C"); g(0x10, 3, "80 E0 F8 FE FF FE F8 E0 80"); g(0x11, 3, "01 07 1F 7F FF 7F 1F 07 01"); g(0x1E, 4, "10 10 38 38 7C 7C FE FE"); g(0x1F, 4, "FE FE 7C 7C 38 38 10 10")
g(0x18, 3, "18 3C 7E 18 18 18 18 18 18"); g(0x19, 3, "18 18 18 18 18 18 7E 3C 18"); g(0x1A, 5, "18 0C FE FE 0C 18"); g(0x1B, 5, "30 60 FE FE 60 30"); g(0xFB, 3, "03 06 06 0C CC D8 78 30"); g(0x09, 4, "3C 66 C3 C3 66 3C")
table = []
for c in range(256): table += (G.get(c, []) + [0]*16)[:16]
here = pathlib.Path(__file__).resolve().parent
out = "// Made by font/make.py, change the letters there. 16 rows of 8 dots for each of the 256 letters.\n\nfont:u8 = [\n"
for c in range(256): out += "    " + ", ".join(f"0x{b:02x}" for b in table[c*16:c*16+16]) + ("," if c < 255 else "") + "\n"
(here.parent/"font.coal").write_text(out + "]\n")
if len(sys.argv) > 1:
    w, h, z = 32*10, 8*18, 3; pix = [[0]*(w*z) for _ in range(h*z)]
    for c in range(256):
        for y in range(16):
            for x in range(8):
                if table[c*16+y] >> (7-x) & 1:
                    for a in range(z):
                        for b in range(z): pix[(c//32*18+y)*z+a][(c%32*10+x)*z+b] = 255
    pathlib.Path(sys.argv[1]).write_bytes(f"P5 {w*z} {h*z} 255\n".encode()+bytes(p for row in pix for p in row))
