"""Hand-placed pixels: the fox by the fire and the owl in the pine."""
import numpy as np

PAL = {"k": (34, 16, 22), "o": (232, 116, 40), "d": (176, 74, 30), "D": (118, 46, 26), "w": (255, 232, 196),
       "c": (226, 186, 148), "b": (22, 12, 18), "y": (255, 206, 84), "n": (96, 66, 54), "N": (62, 42, 40), "g": (146, 108, 82)}
FOX = """
..............k....k....
.............kDk..kDk...
.............kdokkodk...
.............koooooook..
............kooooooook..
............koooobooowk.
............koooooowwwkk
............kdoooowwwwk.
.............kdoowwwkk..
.............kdoooowk...
............kdooooowwk..
...........kdooooowwwk..
..........kdoooooowwwk..
.........kdooooooowwwk..
.kkkk...kdoooooooowwk...
kwwwokk.kdooooooookok...
kwwwwoookdooooodookok...
.kwwwoooodooooDdokkok...
..kkwoooooddddDDokDokk..
....kkkkkkkkkkkkkkkkkk..
"""
TAIL_UP = {13: ".kkk.....kdooooooowwwk..", 14: "kwwwk...kdoooooooowwk...", 15: "kwwwwokkkdooooooookok...",
           16: ".kwwwoookdooooodookok...", 17: "..kwwoooodooooDdokkok..."}
OWL = """
.n.....n.
.nn...nn.
.nnnnnnn.
nNyynyyNn
nNybnybNn
nnNNyNNnn
nggnnnggn
NgngggngN
NggngnggN
.NgngngN.
..NN.NN..
...y.y...
"""


def grid(s, swap=None):
    rows = [r for r in s.strip("\n").split("\n")]
    for k, v in (swap or {}).items(): rows[k] = v
    w = max(map(len, rows)); a = np.zeros((len(rows), w, 4))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in PAL: a[y, x] = (*PAL[c], 255)
    return a


def moonlit(a):
    o = a.copy(); l = a[..., :3] @ np.array([.299, .587, .114])
    o[..., :3] = np.stack([l * .24, l * .30, l * .56], -1) * (a[..., 3:] > 0); return o


def fox():
    sit, up = grid(FOX), grid(FOX, TAIL_UP)
    blink = sit.copy(); blink[5, 17] = (*PAL["D"], 255)
    ear = sit.copy(); ear[0:2, 13:16] = 0; ear[1, 13:15] = (*PAL["k"], 255)
    order = [sit] * 14 + [up] * 3 + [sit] * 3 + [up] * 3 + [sit] * 9 + [blink] + [sit] * 8 + [ear, sit, ear] + [sit] * 5
    return np.stack(order)


def owl():
    o = grid(OWL); shut = o.copy(); shut[3:5, 2:4] = (*PAL["n"], 255); shut[3:5, 5:7] = (*PAL["n"], 255); shut[4, 2:4] = shut[4, 5:7] = (*PAL["N"], 255)
    look = o.copy()
    for x in (3, 6): look[4, x] = (*PAL["y"], 255); look[4, x - 1] = (*PAL["b"], 255)
    return np.stack([o] * 12 + [shut] + [o] * 7 + [look] * 9 + [shut] + [o] * 6)
