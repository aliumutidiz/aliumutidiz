"""Seamless pixel fire: periodic noise scrolled a whole number of periods per loop."""
import numpy as np

PALETTE = np.array([(0, 0, 0, 0), (122, 22, 30, 255), (196, 44, 26, 255), (240, 84, 24, 255),
                    (255, 134, 30, 255), (255, 186, 54, 255), (255, 226, 120, 255), (255, 250, 214, 255)], "uint8")
THRESHOLDS = (0, .09, .22, .40, .60, .83, 1.06)
# (flame height, half width) in scene pixels; odd entries are the in-between sizes used while growing
LEVELS = [(9, 7), (13, 9), (17, 10), (22, 12), (28, 13), (34, 15), (40, 16), (46, 17), (53, 18), (60, 19), (67, 20), (75, 21),
          (84, 22), (96, 23.5), (108, 25)]


def lattice(shape, seed):
    return np.random.default_rng(seed).random(shape)


def sample(lat, x, y, z):
    ease = lambda t: t * t * (3 - 2 * t)
    c = [np.floor(v).astype(int) for v in (x, y, z)]
    f = [ease(v - np.floor(v)) for v in (x, y, z)]
    out = 0
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                w = (f[0] if i else 1 - f[0]) * (f[1] if j else 1 - f[1]) * (f[2] if k else 1 - f[2])
                out = out + w * lat[(c[0] + i) % lat.shape[0], (c[1] + j) % lat.shape[1], (c[2] + k) % lat.shape[2]]
    return out


def tongue(xs, up, h, hw, cx, t, frames, seed):
    one, u = np.ones_like(up), up / h
    turns = max(1, round(frames / 18))
    sx, sy = 1 / max(3.6, hw * .46), 1 / max(6., h * .19)
    sway = (sample(lattice((8, 6, 6), seed + 2), 2.3 * one, up / max(12, h * .5) - t * 6 * turns, t * 6 * one) - .5) \
        * hw * 1.5 * np.clip(u, 0, 1.1) ** 1.2
    x = xs - cx * (1 - .42 * np.clip(u, 0, 1)) - sway
    n = sample(lattice((64, 12, 8), seed), x * sx + 30, up * sy - t * 12 * turns, t * 8 * one) * .62 \
        + sample(lattice((64, 10, 8), seed + 1), x * sx * 2.2 + 30, up * sy * 2 - t * 20 * turns, t * 8 * one) * .38
    width = hw * np.clip(1.05 - u ** .95 * .95, .05, None) * (.74 + .26 * np.clip(up / 5, 0, 1))
    f = (1 - (np.abs(x) / width) ** 1.8) * .95 + (n - .5) * (.95 + 1.7 * u) - .10 - u * .45 \
        + .25 * np.clip(1 - u * 2.4, 0, 1)
    return np.where(u > 1.12, f - (u - 1.12) * 5, f), n


def flame(h, hw, frames, seed, w=72, height=132):
    ys, xs = np.mgrid[:height, :w].astype(float)
    xs, up = xs - w / 2 + .5, height - 1 - ys
    tongues = [(0, 1, .74)] + ([(-.62, .62, .50), (.60, .55, .52), (-.25, .84, .5), (.30, .80, .5)] if h > 22
                               else [(-.5, .6, .55), (.5, .55, .55)])
    out = []
    for n in range(frames):
        heat = np.zeros((height, w), int)
        for i, (cx, hh, ww) in enumerate(tongues):
            f, nz = tongue(xs, up, h * hh, hw * ww, cx * hw, (n / frames + i * .21) % 1, frames, seed + i * 11)
            q = sum((f > z).astype(int) for z in THRESHOLDS)
            v = up / h + (nz - .5) * .30                      # noisy ceiling keeps the white core low
            cap = np.select([v > .72, v > .54, v > .38, v > .25], [3, 4, 5, 6], 7)
            heat = np.maximum(heat, np.minimum(q, cap))
        m = heat > 0
        near = sum(np.roll(np.roll(m, a, 0), b, 1) for a in (-1, 0, 1) for b in (-1, 0, 1)) - m
        heat[near < 2] = 0
        out.append(PALETTE[heat])
    return np.stack(out)
