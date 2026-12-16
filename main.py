#!/usr/bin/env python3
"""Sofa Fluff Denial: a golden retriever, proudly innocent, amid the wreckage.
Pure-stdlib supersampled flat-cartoon rasteriser; writes a 1024x1024 PNG.
"""
import math, os, random, struct, zlib

SS = 2
W = H = 1024
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)
rng = random.Random(48346)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

INK    = C("3b2314")
WALL   = C("2e7d78")
WALL_D = C("256863")
WALL_L = C("3a948c")
FLOOR  = C("b5793f")
FLOOR_D= C("9c6330")
RUG    = C("e8d9b0")
RUG_R  = C("c8553d")
SOFA   = C("c8553d")
SOFA_D = C("a8432f")
SOFA_L = C("dd7452")
CUSH   = C("e07a52")
GOLD   = C("eda94e")
GOLD_D = C("d98c33")
GOLD_DD= C("b96f24")
CREAM  = C("fbe3b8")
FLUFF  = C("fff6e3")
FLUFF_S= C("ecd9b4")
PINK   = C("e88a7a")
NOSE   = C("40251c")

def put(x, y, col):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i+3] = bytes(col)

def blend(x, y, col, a):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        for k in range(3):
            buf[i+k] = int(buf[i+k] * (1 - a) + col[k] * a)

def fill_span(y, x0, x1, col, a=1.0):
    y = int(y); x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if y < 0 or y >= SH or x1 < x0:
        return
    if a >= 1.0:
        i = (y * SW + x0) * 3
        buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, col, a)

def rect(x, y, w, h, col, a=1.0):
    for yy in range(int(y*SS), int((y+h)*SS)):
        fill_span(yy, x*SS, (x+w)*SS - 1, col, a)

def ell(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    cx, cy, rx, ry = cx*SS, cy*SS, rx*SS, ry*SS
    cr, sr = math.cos(rot), math.sin(rot)
    R = max(rx, ry) + 2
    for yy in range(int(cy-R), int(cy+R)+1):
        dy = yy - cy
        # span from rotated ellipse equation, solved per row by sampling ends
        xs = []
        for xx in range(int(cx-R), int(cx+R)+1, 4):
            dx = xx - cx
            u = (dx*cr + dy*sr) / rx
            v = (-dx*sr + dy*cr) / ry
            if u*u + v*v <= 1.0:
                xs.append(xx)
        if xs:
            fill_span(yy, min(xs)-2, max(xs)+2, col, a)

def disc(cx, cy, r, col, a=1.0):
    ell(cx, cy, r, r, col, a)

def poly(pts, col, a=1.0):
    P = [(x*SS, y*SS) for x, y in pts]
    ys = [p[1] for p in P]
    for yy in range(int(min(ys)), int(max(ys))+1):
        nodes = []
        n = len(P)
        for i in range(n):
            x1, y1 = P[i]; x2, y2 = P[(i+1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            fill_span(yy, nodes[i], nodes[i+1], col, a)

def capsule(x1, y1, x2, y2, w, col, a=1.0):
    steps = max(2, int(math.hypot(x2-x1, y2-y1) / 3))
    for i in range(steps+1):
        t = i / steps
        disc(x1 + (x2-x1)*t, y1 + (y2-y1)*t, w/2, col, a)

def curve(pts, w, col, a=1.0):
    # quadratic-ish smoothing through control points via Catmull-Rom
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(P)-3):
        p0, p1, p2, p3 = P[i], P[i+1], P[i+2], P[i+3]
        for s in range(21):
            t = s / 20
            x = 0.5*((2*p1[0]) + (-p0[0]+p2[0])*t + (2*p0[0]-5*p1[0]+4*p2[0]-p3[0])*t*t + (-p0[0]+3*p1[0]-3*p2[0]+p3[0])*t*t*t)
            y = 0.5*((2*p1[1]) + (-p0[1]+p2[1])*t + (2*p0[1]-5*p1[1]+4*p2[1]-p3[1])*t*t + (-p0[1]+3*p1[1]-3*p2[1]+p3[1])*t*t*t)
            disc(x, y, w/2, col, a)

def rrect(x, y, w, h, r, col, a=1.0):
    rect(x+r, y, w-2*r, h, col, a)
    rect(x, y+r, w, h-2*r, col, a)
    for cx, cy in ((x+r, y+r), (x+w-r, y+r), (x+r, y+h-r), (x+w-r, y+h-r)):
        disc(cx, cy, r, col, a)

def puff(cx, cy, r, seed=0):
    """One cloud of cushion stuffing: shaded base, bright lobes."""
    r2 = random.Random(seed)
    ell(cx, cy+r*0.28, r*1.05, r*0.62, FLUFF_S)
    lobes = 6
    for i in range(lobes):
        ang = i / lobes * math.tau + r2.uniform(-0.2, 0.2)
        lx = cx + math.cos(ang) * r * 0.55
        ly = cy + math.sin(ang) * r * 0.34
        disc(lx, ly, r * r2.uniform(0.42, 0.58), FLUFF)
    disc(cx, cy-r*0.12, r*0.62, FLUFF)
    ell(cx-r*0.2, cy-r*0.34, r*0.34, r*0.2, C("ffffff"))

def room():
    rect(0, 0, W, 700, WALL)
    # gentle wall panels + warm light pool behind the dog
    for x in (60, 300, 700, 900):
        rect(x, 0, 10, 700, WALL_D, 0.55)
    ell(512, 360, 430, 360, WALL_L, 0.5)
    ell(512, 350, 300, 270, C("57ab9f"), 0.45)
    rect(0, 688, W, 14, WALL_D)                      # skirting
    rect(0, 700, W, 324, FLOOR)
    for i, y in enumerate(range(724, 1024, 52)):     # floorboards
        rect(0, y, W, 5, FLOOR_D, 0.8)
        for x in range((i * 173) % 300, W, 300):
            rect(x, y-48, 5, 48, FLOOR_D, 0.6)
    # crooked picture frame, knocked askew by the incident
    cx, cy, ang = 828, 150, 0.16
    def rot(x, y):
        return (cx + x*math.cos(ang) - y*math.sin(ang),
                cy + x*math.sin(ang) + y*math.cos(ang))
    poly([rot(-95,-72), rot(95,-72), rot(95,72), rot(-95,72)], C("7a4a26"))
    poly([rot(-80,-57), rot(80,-57), rot(80,57), rot(-80,57)], C("f3e5c3"))
    disc(*rot(-34, -16), 20, C("f2b84b"))            # painted sun
    poly([rot(-80,57), rot(-18,-6), rot(24,57)], C("5d9c72"))
    poly([rot(-6,57), rot(42,2), rot(80,57)], C("487f5c"))
    # small straight frame on the left for contrast
    rrect(96, 84, 128, 104, 8, C("7a4a26"))
    rrect(108, 96, 104, 80, 5, C("dcefe8"))
    ell(160, 140, 30, 20, GOLD)                      # painted dog blob
    disc(186, 124, 15, GOLD)
    ell(196, 116, 7, 13, GOLD_D)
    # rug
    ell(512, 928, 470, 118, RUG)
    ell(512, 928, 428, 100, RUG_R)
    ell(512, 928, 386, 84, RUG)
    for i in range(26):
        ang = i / 26 * math.tau
        disc(512 + math.cos(ang)*406, 928 + math.sin(ang)*92, 7, RUG_R)

def sofa():
    ell(512, 792, 452, 52, C("000000"), 0.22)        # ground shadow
    # backrest
    rrect(92, 392, 840, 300, 56, SOFA_D)
    rrect(104, 402, 816, 280, 48, SOFA)
    # left back cushion: intact, smug buttons
    rrect(138, 428, 330, 218, 40, CUSH)
    rrect(150, 440, 306, 194, 34, SOFA_L)
    for bx in (226, 303, 380):
        for by in (498, 572):
            disc(bx, by, 10, SOFA_D)
            disc(bx-3, by-3, 4, CUSH)
    # right back cushion: EXPLODED — torn shell, springs, stuffing bursting
    rrect(556, 428, 330, 218, 40, C("8a3a28"))
    poly([(566,448),(700,470),(660,540),(740,520),(720,632),(580,636),(556,540)], C("6e2c1e"))
    for sx, sy, ln in ((736,492,150),(806,552,196),(700,600,96),(862,512,168),(652,512,120)):
        pts = []
        for i in range(13):
            t = i / 12
            pts.append((sx + math.sin(t*math.tau*3)*13, sy - ln*t))
        curve(pts, 10, C("d7dbe2"))
        disc(sx, sy-ln, 11, C("9aa0ab"))
    puff(640, 512, 66, 11); puff(782, 486, 78, 12); puff(716, 592, 72, 13)
    puff(848, 574, 58, 14); puff(596, 606, 48, 15)
    # torn fabric flaps drooping off the burst cushion + dark gutted hole
    poly([(800,430),(872,404),(846,486),(806,478)], SOFA_L)
    poly([(856,540),(922,522),(896,596),(858,584)], CUSH)
    poly([(768,600),(836,584),(852,648),(786,668),(752,634)], C("5d2417"))
    puff(802, 624, 34, 22)
    # seat cushions
    rrect(128, 636, 360, 104, 34, CUSH)
    rrect(140, 646, 336, 84, 28, SOFA_L)
    rrect(536, 636, 360, 104, 34, SOFA_D)            # right seat: gutted
    poly([(560,652),(700,640),(664,712),(800,700),(872,724),(560,736)], C("6e2c1e"))
    puff(650, 676, 58, 16); puff(790, 668, 66, 17); puff(724, 716, 52, 18)
    # arms
    rrect(64, 512, 118, 252, 46, SOFA_D)
    rrect(76, 522, 94, 232, 40, SOFA)
    ell(123, 536, 47, 30, SOFA_L)
    rrect(842, 512, 118, 252, 46, SOFA_D)
    rrect(854, 522, 94, 232, 40, SOFA)
    ell(901, 536, 47, 30, SOFA_L)
    puff(918, 512, 40, 19)                           # fluff landed on arm
    rect(150, 752, 26, 44, C("6e4525")); rect(848, 752, 26, 44, C("6e4525"))
    # torn cushion corner on the floor, stuffing spilling out
    poly([(742,856),(900,830),(936,916),(788,944),(730,902)], SOFA)
    poly([(766,862),(884,842),(908,904),(800,924),(756,894)], C("6e2c1e"))
    puff(838, 876, 56, 20); puff(786, 908, 42, 21)
    curve([(742,856),(700,884),(664,876)], 10, SOFA_D)   # ripped seam flap

def dog():
    ell(512, 952, 300, 54, C("000000"), 0.25)        # shadow
    # tail sweeping out to the left, feathered
    curve([(392,880),(300,916),(196,908),(150,862)], 62, GOLD_D)
    curve([(392,872),(306,900),(214,892),(168,856)], 40, GOLD)
    for i in range(7):
        t = i / 6
        curve([(360-190*t, 892+14*math.sin(t*3)), (330-200*t, 930)], 13, CREAM)
    # haunches (sitting, splayed)
    ell(372, 842, 118, 128, GOLD_D, rot=0.35)
    ell(652, 842, 118, 128, GOLD_D, rot=-0.35)
    ell(380, 834, 96, 108, GOLD, rot=0.35)
    ell(644, 834, 96, 108, GOLD, rot=-0.35)
    # hind paws forward
    for px in (330, 694):
        ell(px, 946, 72, 34, GOLD)
        ell(px, 938, 60, 26, C("f4bc66"))
        for tx in (-34, 0, 34):
            curve([(px+tx, 922), (px+tx, 944)], 6, GOLD_DD)
    # torso: chest puffed with pride
    poly([(392,520),(632,520),(676,800),(640,930),(384,930),(348,800)], GOLD)
    ell(512, 700, 168, 238, GOLD)
    ell(512, 742, 118, 196, CREAM)                   # cream chest bib
    for i in range(6):                               # soft chest feathering (not ribs)
        y = 620 + i * 52
        wdt = 78 - abs(i-2) * 8
        curve([(512-wdt, y), (512, y+34), (512+wdt, y)], 15, C("f7d9a4"), 0.38)
    # planted front leg (viewer left): straight, formal, innocent
    capsule(430, 700, 424, 916, 74, GOLD)
    capsule(418, 716, 414, 900, 26, GOLD_D)
    ell(424, 932, 56, 30, GOLD)
    ell(424, 924, 46, 22, C("f4bc66"))
    for tx in (-26, 0, 26):
        curve([(424+tx, 910), (424+tx, 930)], 6, GOLD_DD)
    # raised front paw (viewer right): the "wasn't me" shrug
    capsule(596, 690, 700, 596, 72, GOLD)
    capsule(612, 706, 702, 622, 24, GOLD_D)
    ell(724, 574, 54, 62, GOLD, rot=-0.5)            # paw pad up
    ell(730, 566, 40, 48, C("f4bc66"), rot=-0.5)
    ell(724, 584, 24, 18, PINK)                      # main pad
    for tx, ty in ((-30,-34), (-6,-44), (20,-40), (38,-22)):
        ell(724+tx, 574+ty, 12, 15, PINK)
    # neck ruff: two soft cheek-to-chest sweeps, not a scarf ring
    for sgn in (-1, 1):
        for i in range(4):
            disc(512 + sgn*(138-i*22), 512 + i*30, 40-i*4, CREAM)
    # ears: long, floppy, feathered — behind head sides
    ell(356, 392, 62, 138, GOLD_D, rot=0.28)
    ell(668, 392, 62, 138, GOLD_D, rot=-0.28)
    ell(362, 398, 44, 116, GOLD_DD, rot=0.28)
    ell(662, 398, 44, 116, GOLD_DD, rot=-0.28)
    for sgn in (-1, 1):
        for i in range(5):
            curve([(512+sgn*(150-i*6), 470+i*16),
                   (512+sgn*(172-i*8), 516+i*14)], 11, GOLD_D, 0.55)
    # head: broad, chin high
    ell(512, 368, 168, 152, GOLD)
    ell(512, 322, 150, 112, C("f2b45e"))
    ell(420, 430, 74, 62, C("f4bc66"))               # cheeks
    ell(604, 430, 74, 62, C("f4bc66"))
    # muzzle
    ell(512, 452, 92, 66, CREAM)
    ell(512, 436, 74, 48, C("fdf0d2"))
    ell(512, 414, 42, 30, NOSE)                      # nose
    ell(496, 402, 16, 10, C("7a5546"))
    curve([(512,442),(512,468)], 7, INK)
    # smug closed-mouth smile, tilted: pure denial
    curve([(452,472),(492,492),(540,488),(576,464)], 9, INK)
    curve([(576,464),(588,452)], 8, INK)             # smirk hook
    disc(448, 468, 6, INK)
    # guilty tell: one strand of fluff hanging from the mouth corner
    curve([(452,474),(440,506),(448,534)], 9, FLUFF)
    puff(446, 546, 20, 31)
    # eyes glancing sideways, away from the wreckage (to viewer left)
    for ex in (436, 588):
        ell(ex, 352, 34, 40, C("ffffff"))
        disc(ex-15, 346, 19, INK)                    # pupil hard left+up
        disc(ex-21, 338, 7, C("ffffff"))
        curve([(ex-34,330),(ex,310),(ex+34,330)], 8, INK)     # soft upper lid
    # eyebrows raised high and arched: who, me? (never angled = never angry)
    curve([(400,282),(436,258),(474,280)], 13, GOLD_DD)
    curve([(550,280),(588,258),(624,282)], 13, GOLD_DD)
    # wide innocent eye-shine dots, second smaller sparkle
    disc(424, 362, 5, C("ffffff")); disc(576, 362, 5, C("ffffff"))
    # blush of innocence
    ell(398, 440, 30, 17, PINK, 0.55)
    ell(626, 440, 30, 17, PINK, 0.55)
    # forehead shine
    ell(462, 272, 58, 30, C("f8cd85"), 0.8, rot=-0.3)

def fluff_storm():
    # drifts on the floor, deep around the dog
    drifts = [(150,872,72),(250,938,76),(110,972,60),(902,972,62),
              (512,1002,78),(352,990,56),(672,992,58),(196,806,48),
              (824,800,50),(96,760,42),(928,748,44)]
    for i, (x, y, r) in enumerate(drifts):
        puff(x, y, r, 100+i)
    # floating puffs still settling
    floats = [(176,300,34),(262,196,26),(700,214,30),(902,330,36),
              (120,520,30),(896,640,28),(330,120,24),(640,108,22),
              (452,150,20),(770,420,26),(238,430,24)]
    for i, (x, y, r) in enumerate(floats):
        puff(x, y, r, 200+i)
    # scattered single wisps everywhere
    for i in range(90):
        x = rng.uniform(30, 994); y = rng.uniform(90, 990)
        if 360 < x < 664 and 210 < y < 560:
            continue                                  # keep the face clear
        ell(x, y, rng.uniform(7, 17), rng.uniform(4, 9), FLUFF, 0.92,
            rot=rng.uniform(0, 3.14))
    # fluff ON the dog: a wig on top, ears, nose, chest, tail, paw
    puff(512, 198, 64, 300)
    puff(440, 226, 42, 301)
    puff(586, 224, 44, 302)
    puff(356, 316, 34, 303)
    puff(670, 330, 36, 304)
    puff(548, 404, 22, 305)                           # on the nose bridge
    puff(452, 640, 40, 306)                           # chest
    puff(588, 764, 36, 307)
    puff(216, 884, 38, 308)                           # tail tip
    puff(724, 520, 26, 309)                           # raised paw
    puff(424, 884, 30, 310)                           # planted paw

def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y*SS+dy) * SW + x*SS) * 3
                for dx in range(SS):
                    i = base + dx*3
                    r += buf[i]; g += buf[i+1]; b += buf[i+2]
            n = SS * SS
            raw += bytes((r//n, g//n, b//n))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)

def main():
    room()
    sofa()
    dog()
    fluff_storm()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    save_png(out)

if __name__ == "__main__":
    main()
