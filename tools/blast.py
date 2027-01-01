"""The finale: a puff-based explosion, plus the aurora that follows it. Both are baked frame by frame."""
import numpy as np
from fire import lattice, sample

HEAT = np.array([(0, 0, 0, 0), (118, 30, 36, 185), (182, 44, 28, 240), (228, 74, 24, 255), (255, 122, 28, 255),
                 (255, 172, 46, 255), (255, 216, 104, 255), (255, 244, 188, 255), (255, 255, 250, 255)], float)
SMOKE = np.array([(0, 0, 0, 0), (42, 32, 58, 82), (58, 40, 66, 126), (86, 52, 66, 162)], float)


def explosion(frames=44, w=260, h=176, ground=164, seed=3):
    r = np.random.default_rng(seed); cx = w / 2
    ys, xs = np.mgrid[:h, :w].astype(float)
    puffs = []                                               # born, x, y, vx, vy, drag, r0, r1, heat, cooling, lift
    for _ in range(30):                                      # the fireball itself
        a = r.uniform(np.pi * 1.04, np.pi * 1.96); v = r.uniform(3, 10)
        puffs.append([0, cx, ground - 8, np.cos(a) * v * 1.05, np.sin(a) * v, .80, r.uniform(6, 10), r.uniform(13, 22), 1.25, r.uniform(.042, .064), .16])
    for i in range(20):                                      # a tighter, broader crown that stays below the sky header
        puffs.append([i * .26, cx + r.normal(0, 5), ground - 10, r.normal(0, 2.2), -r.uniform(5.2, 8.8), .85, r.uniform(5, 8), r.uniform(9, 14), 1.18, r.uniform(.052, .074), .05])
    for i in range(34):                                      # hot air hugging the ground
        s = 1 if i % 2 else -1; v = r.uniform(4, 13)
        puffs.append([r.uniform(0, 2), cx + s * 8, ground - r.uniform(0, 3), s * v, -r.uniform(0, .7), .86, r.uniform(2.5, 4), r.uniform(5, 9), .92, r.uniform(.058, .088), .04])
    debris = [[r.uniform(np.pi * 1.06, np.pi * 1.94), r.uniform(4, 12.5), r.uniform(.20, .32), r.uniform(20, 44), r.random()] for _ in range(115)]
    n1, n2 = lattice((40, 40, 12), 8), lattice((40, 40, 12), 9)
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16
    dith = bayer[ys.astype(int) % 4, xs.astype(int) % 4]
    out = []
    for f in range(frames):
        heat, smoke = np.zeros((h, w)), np.zeros((h, w))
        for b, x, y, vx, vy, drag, r0, r1, t0, cool, lift in puffs:
            k = f - b
            if k < 0: continue
            g = (1 - drag ** k) / (1 - drag)
            px, py = x + vx * g, y + vy * g - lift * k * k * .10
            t = t0 - cool * k; rad = r0 + (r1 - r0) * (1 - np.exp(-k * .22))
            if py > ground + 2: py = ground + 2
            d2 = ((xs - px) ** 2 + ((ys - py) * 1.08) ** 2) / rad ** 2
            m = d2 < 1.6
            if t > -.08: heat[m] = np.maximum(heat[m], t * (1.12 - .72 * d2[m])) + np.clip(.13 * (1 - d2[m]), 0, None) * max(t, 0)
            age = k / 28
            if .22 < age < 1.35: smoke[m] += np.clip(1 - d2[m], 0, 1) * (np.clip((age - .22) * 3, 0, 1) * np.clip(1.22 - age, 0, 1)) * .7
        one = np.ones_like(xs)
        fine = sample(n2, xs / 4 + 60, (ys + f * 3) / 3.6, f * .22 * one)
        nz = sample(n1, xs / 9 + 60, (ys + f * 2.1) / 8, f * .16 * one) * .6 + fine * .4
        q = heat + (nz - .5) * np.where(heat > .95, .03, .55 + f * .012)
        q[heat <= .02] = 0
        k = sum((q > z).astype(int) for z in (.14, .24, .34, .47, .62, .80, .96, 1.10))
        s = smoke + (nz - .5) * 1.0; sk = np.where(smoke > .07, sum((s > z).astype(int) for z in (.32, .54, .82)), 0)
        img = SMOKE[sk]; img[k > 0] = HEAT[k[k > 0]]
        if f < 3:                                            # first instants: overexposed star shape
            R, L = (9, 15, 10)[f], (46, 84, 60)[f]
            dx, dy = np.abs(xs - cx), np.abs(ys - (ground - 9))
            star = (np.hypot(dx, dy) < R) | (dx * (1 + dy * .9) < L * .16 * np.clip(1 - dy / L, 0, 1) + .6) & (dy < L) | (dy * (1 + dx * .9) < L * .14 * np.clip(1 - dx / (L * 1.3), 0, 1) + .6) & (dx < L * 1.3)
            img[star] = HEAT[8]
        # dissolve cooling fire and smoke into pixel-dithered wisps instead of large chunks
        fade = np.clip((f - frames * .52) / (frames * .46), 0, 1)
        dissolve = fine * .62 + dith * .38
        img[dissolve < fade * .98] = 0
        # keep sparks crisp above the fading cloud so the handoff to rising stars stays clean
        for a, v, gr, life, c in debris:
            if f >= life: continue
            for tail in (0, .5, 1.0):
                t = max(0, f - tail); g = (1 - .955 ** t) / .045
                X, Y = int(cx + np.cos(a) * v * g), int(ground - 8 + np.sin(a) * v * g * 1.05 + gr * t * t * .5)
                if 0 <= X < w and 0 <= Y < min(h, ground + 8):
                    img[Y, X] = HEAT[max(2, int(8 - 5.8 * f / life - tail * 1.5))]
                    if c > .72 and tail == 0 and f < life * .5 and X + 1 < w: img[Y, X + 1] = img[Y, X]
        img[ground + 9:] = 0
        out.append(img)
    return np.stack(out)


AURORA = np.array([(0, 0, 0, 0), (38, 78, 150, 26), (36, 108, 156, 46), (36, 138, 156, 66), (42, 166, 154, 86), (58, 192, 152, 104),
                   (90, 214, 158, 122), (132, 234, 174, 140), (184, 250, 200, 160)], float)
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16


def aurora(w, h, frames=60, seed=5):
    """One quiet curtain on the left of the sky: a slow hem, soft rays, dithered between tones."""
    ys, xs = np.mgrid[:h, :w].astype(float); out = []; one = np.ones_like(xs); x = xs / w
    fold, ray = lattice((16, 6, 2), seed), lattice((400, 6, 2), seed + 1)      # only two time cells per loop, so it barely stirs
    bayer = BAYER[ys.astype(int) % 4, xs.astype(int) % 4]
    env = np.clip((x - .07) / .16, 0, 1) * np.clip((.66 - x) / .34, 0, 1); env = env * env * (3 - 2 * env)
    for f in range(frames):
        t = f / frames; z = t * 2 * one
        hem = h * .62 + 9 * np.sin(x * 6.4 + .5 + .22 * np.sin(6.283 * t)) + (sample(fold, x * 6, z, z) - .5) * 5
        fine, wide = sample(ray, x * 96, 3 * one, z), sample(ray, x * 22, one, z)
        up = hem - ys; tall = 27 * (.7 + wide * .6)
        g = np.where(up >= 0, np.clip(up / 5, 0, 1) * np.exp(-np.clip(up, 0, None) / tall * 1.9), 0) \
            * (.5 + wide * .4 + (fine - .45) * .5 * np.clip(up / 12, .15, 1)) * env * 1.15
        hue = np.clip(up / tall, 0, 1.6)
        img = AURORA[np.clip(np.floor(np.clip(g, 0, .98) * 9.2 - .25 + bayer * .9), 0, 6).astype(int)]
        mix = np.floor(np.clip((hue - .55) * 1.4, 0, .8) * 3 + bayer)[..., None] / 3
        img[..., :3] = np.where(img[..., 3:] > 0, img[..., :3] * (1 - mix) + np.array([138, 96, 206]) * mix, 0)
        out.append(np.round(img))
    return np.stack(out)
