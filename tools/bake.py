"""Bake the art in tools/art into the small sprites that generate.py embeds. Needs numpy, Pillow, scipy."""
import json, os, pathlib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
import blast, fire
from concurrent.futures import ProcessPoolExecutor


def main():
    pool = ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 2) - 2)))      # the simulations run side by side
    BL, AU = pool.submit(blast.explosion), pool.submit(blast.aurora, 423, 96)
    FL = [pool.submit(fire.flame, h, hw, 72 if i == 12 else 36, 40) for i, (h, hw) in enumerate(fire.LEVELS)]
    ROOT = pathlib.Path(__file__).resolve().parent.parent
    ART, OUT = ROOT / "tools/art", ROOT / "assets"
    OUT.mkdir(exist_ok=True)
    rgb = lambda f: np.asarray(Image.open(ART / f).convert("RGB")).astype(float)
    night, lit = rgb("night.png"), rgb("lit.png")
    H, W = night.shape[:2]
    yy, xx = np.mgrid[:H, :W]
    BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
    bayer = BAYER[yy % 4, xx % 4]
    HEARTH = (209, 169)                      # x, y of the flame base
    meta = {"w": W, "h": H, "hearth": HEARTH, "sprites": {}}


    def save(name, a, **info):
        im = Image.fromarray(a.clip(0, 255).astype("uint8"))
        if im.mode == "RGBA":
            cols = np.unique(a.reshape(-1, 4).astype("uint8"), axis=0)
            if len(cols) <= 256:             # exact palette + tRNS, no loss
                idx = {tuple(c): i for i, c in enumerate(cols.tolist())}
                p = np.array([idx[tuple(c)] for c in a.reshape(-1, 4).astype("uint8").tolist()], "uint8").reshape(a.shape[:2])
                im = Image.fromarray(p, "P"); im.putpalette(cols[:, :3].tobytes())
                im.save(OUT / f"{name}.png", optimize=True, transparency=bytes(cols[:, 3].tolist())); done = True
            else:
                im.save(OUT / f"{name}.png", optimize=True)
        else:
            im.quantize(256, method=Image.MEDIANCUT, dither=0).save(OUT / f"{name}.png", optimize=True)
        meta["sprites"][name] = dict(w=a.shape[1], h=a.shape[0], **info)


    def sheet(name, frames, x, y, fps):
        """Trim the frames to a shared box and lay them out in one row."""
        m = frames[..., 3].any(0); ys, xs = np.where(m)
        a, b, c, d = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        f = frames[:, a:b, c:d]; tall = (d - c) * len(f) > 8000             # keep textures inside what phones can decode
        save(name, np.concatenate(list(f), 0 if tall else 1), n=len(f), fw=int(d - c), fh=int(b - a), axis="y" if tall else "x",
             x=int(x + c), y=int(y + a), fps=fps)


    save("night", night)
    moon = np.asarray(Image.open(ART / "moon.png")).astype(float); save("moon", moon)

    # ---- light: the same view as the fire would show it, revealed ring by ring with ordered dither
    d = np.hypot((xx - HEARTH[0]) / 1.65, (yy - HEARTH[1] + 4) * np.where(yy > HEARTH[1], 1.5, 1.0))
    mask = Image.new("L", (W, H))                 # canvas only, so the ground in front of the tent follows the fire
    ImageDraw.Draw(mask).polygon([(56, 109), (86, 99), (97, 99), (121, 152), (121, 168), (60, 171), (30, 153)], fill=255)
    tent = np.asarray(mask) > 0
    cols = np.round(lit / 6) * 6
    changed = np.abs(lit - night).sum(2) > 9
    for i, (inner, outer) in enumerate([(6, 34), (26, 78), (60, 135), (110, 250)], 1):
        a = np.clip(1 - (d - inner) / (outer - inner), 0, 1)
        a = np.floor(a * 6 + bayer) / 6 * np.where(tent, .55 if i > 2 else .3, 1) * changed
        save(f"light{i}", np.dstack([np.where(a[..., None] > 0, cols, 0), np.round(a * 255)]))
    dl = np.hypot(xx - 91, (yy - 135) * 1.0)
    a = np.floor(np.clip(1.25 - dl / 62, 0, 1) * 6 + bayer) / 6 * tent
    save("lantern", np.dstack([np.where(a[..., None] > 0, cols, 0), np.round(a * 255)]))
    front = np.asarray(Image.open(ART / "front_logs.png")) > 0
    ys, xs = np.where(front); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    save("logs", np.dstack([lit * [1, .8, .7], front * 255.])[y0:y1, x0:x1], x=int(x0), y=int(y0))
    # embers glowing in the pit and along the logs before anything has burned
    rng = np.random.default_rng(5)
    base = nd.gaussian_filter(rng.random((16, H, W)), (2, .9, 1.1), mode="wrap"); base = (base - base.min()) / np.ptp(base)
    pit = (((xx - 209) / 21) ** 2 + ((yy - 167.5) / 5.5) ** 2 < 1) & (yy < 169 + 3) & (((night.sum(2)) < 150))
    heat = np.where(pit, base * 1.15 - .28 - .35 * (np.abs(xx - 209) / 21) ** 2, 0)
    epal = np.array([(0, 0, 0, 0), (74, 18, 24, 255), (134, 30, 24, 255), (206, 62, 24, 255), (250, 122, 40, 255), (255, 200, 96, 255)])
    sheet("embers", epal[np.digitize(heat, [.14, .27, .38, .48, .56])], 0, 0, 7)

    # ---- flames
    for i, (h, hw) in enumerate(fire.LEVELS):
        f = FL[i].result().astype(float)      # one seed: neighbours share their shape and blend
        sheet(f"fire{i}", f, HEARTH[0] - 36, HEARTH[1] - 131, 18)


    # ---- rising sparks (three densities) as looping particle sheets
    def sparks(count, height, spread, frames, seed):
        r = np.random.default_rng(seed); w, h = 120, 170
        out = np.zeros((frames, h, w, 4))
        pal = [(255, 244, 190), (255, 200, 80), (255, 140, 34), (226, 74, 28), (140, 34, 32)]
        for _ in range(count):
            t0, life = r.integers(frames), r.uniform(.45, .95) * frames
            top, x0 = height * r.uniform(.45, 1), r.normal(0, spread)
            amp, ph, turns, drift = r.uniform(1.5, 6), r.uniform(0, 6.28), r.uniform(1, 2.6), r.normal(0, 13)
            big = r.random() < .22
            for k in range(int(life)):
                u = k / life; n = (t0 + k) % frames
                x = w / 2 + x0 * (1 - u * .4) + drift * u ** 1.5 + amp * u * np.sin(ph + u * 6.28 * turns)
                y = h - 8 - top * (1 - (1 - u) ** 1.35)
                if u > .72 and (k + t0) % 3 == 0: continue
                c = pal[min(4, int(u * 5.2))]
                for dy in range(2 if big and u < .6 else 1):
                    for dx in range(2 if big and u < .35 else 1):
                        X, Y = int(x) + dx, int(y) + dy
                        if 0 <= X < w and 0 <= Y < h: out[n, Y, X] = (*c, 255)
        return out


    for i, (c, hh, sp) in enumerate([(9, 60, 6), (30, 105, 9), (80, 150, 12)]):
        sheet(f"sparks{i}", sparks(c, hh, sp, 40, 90 + i), HEARTH[0] - 60, HEARTH[1] - 170, 13)


    # ---- impact burst: a crown of sparks thrown out of the fire
    def burst(frames, count, power, seed):
        r = np.random.default_rng(seed); w, h = 110, 90; out = np.zeros((frames, h, w, 4))
        pal = [(255, 255, 236), (255, 232, 140), (255, 176, 48), (240, 96, 26), (150, 36, 30)]
        for _ in range(count):
            a = r.uniform(-2.75, -.39); v = power * r.uniform(.45, 1); g = r.uniform(.16, .26)
            life = r.uniform(.55, 1) * frames
            for k in range(int(life)):
                for tail in (0, .45):
                    q = max(0, k - tail); x = w / 2 + np.cos(a) * v * q; y = h - 14 + np.sin(a) * v * q * 1.15 + g * q * q * .5
                    X, Y = int(round(x)), int(round(y))
                    if 0 <= X < w and 0 <= Y < h: out[k, Y, X] = (*pal[min(4, int(k / life * 5) + (tail > 0))], 255)
        return out


    sheet("burst0", burst(9, 9, 2.6, 3), HEARTH[0] - 55, HEARTH[1] - 90, 15)
    sheet("burst1", burst(13, 34, 4.4, 4), HEARTH[0] - 55, HEARTH[1] - 94, 15)

    # ---- finale
    sheet("blast", BL.result(), HEARTH[0] - 130, HEARTH[1] - 164, 18)
    deep = np.median(night[:, 150:300, 2], 1)[:, None]                      # open sky: no pine, no cloud, no ridge above it
    shut = (yy > 26) & ((night[..., 2] < deep * .66) | (night[..., 0] > np.maximum(40, night[..., 2] * .36)))
    shut |= yy > 104
    lab, k = nd.label(shut, np.ones((3, 3))); size = nd.sum(shut, lab, range(k + 1)); shut &= size[lab] > 40      # stray specks do not count
    sky = ~np.maximum.accumulate(shut, 0)
    au = AU.result(); au[:, ~sky[8:104]] = 0; sheet("aurora", au, 0, 8, 6)
    # the whole valley overexposed by the blast: rim light by distance, clouds lit from below
    d = np.hypot((xx - HEARTH[0]) / 1.7, yy - HEARTH[1] + 10); near = np.clip(1 - d / 210, 0, 1)
    l = lit @ np.array([.299, .587, .114]); cloud = np.clip((116 - yy) / 14, 0, 1) * ((night[..., 0] > 44) & (night[..., 2] > 100))
    gain = (1 + 1.05 * near ** 1.6) * (1 + .10 * np.clip((yy - 84) / 40, 0, 1))
    hot = lit * gain[..., None] + (np.clip(l / 60, 0, 1.6) * near ** 1.2 * (.3 + .7 * np.clip((yy - 84) / 40, 0, 1)))[..., None] * np.array([150, 74, 18.])
    hot += (cloud * np.clip(l / 90, 0, 1) * (.35 + near))[..., None] * np.array([170, 70, 6.])
    hot += (np.clip((yy - 40) / 80, 0, 1) * np.clip((122 - yy) / 26, 0, 1) * near ** 1.5)[..., None] * np.array([96, 34, 0.])
    veil = np.floor(np.clip((yy - 26) / 52, 0, 1) * 8 + bayer) / 8        # leave the title and the moon alone
    save("valley", np.dstack([np.where(veil[..., None] > 0, np.round(np.minimum(hot, 252) / 6) * 6, 0), np.round(veil * 255)]))

    # ---- lake: moon glitter that breathes, and the fire's own reflection once it is big enough
    g = (xx > 288) & (xx < 342) & (yy > 142) & (yy < 163) & (night[..., 0] > 95) & (night[..., 0] > night[..., 2] * .8)
    fr = []
    for k in range(10):
        f = np.zeros((H, W, 4)); r = np.random.default_rng(200 + k)
        for y in range(143, 162):
            run = np.where(g[y])[0]
            if len(run) == 0: continue
            for _ in range(2):
                x = r.choice(run); L = r.integers(2, 6)
                f[y, x:x + L] = (*(night[y - 1, 300] * .9), 255) if r.random() < .5 else (255, 226, 150, 255)
        fr.append(f)
    fr = np.stack(fr); fr[:, night.sum(2) < 75] = 0; sheet("glitter", fr, 0, 0, 5)
    lake = (yy > 145) & (yy < 164) & (xx > 192) & (xx < 292) & (night[..., 2] > 62) & (night[..., 2] > night[..., 0] * 2.0)
    fr = []
    for k in range(12):
        f = np.zeros((H, W, 4)); r = np.random.default_rng(300 + k)
        for y in range(146, 164):
            for _ in range(3):
                x = int(r.normal(238, 9 + (y - 146) * .7)); L = r.integers(2, 8)
                f[y, x:x + L] = [(255, 170, 70, 255), (236, 104, 40, 255), (170, 66, 52, 255)][r.integers(3)]
        f[~lake] = 0; fr.append(f)
    sheet("reflection", np.stack(fr), 0, 0, 7)
    fr = []
    for k in range(12):                                                     # the aurora on the water
        f = np.zeros((H, W, 4)); r = np.random.default_rng(400 + k)
        for y in range(146, 164):
            for _ in range(2):
                x = int(r.uniform(196, 262)); f[y, x:x + r.integers(3, 11)] = [(70, 200, 170, 110), (120, 236, 180, 130), (128, 96, 210, 100)][r.integers(3)]
        f[~lake] = 0; fr.append(f)
    sheet("lake_aurora", np.stack(fr), 0, 0, 2.5)


    # ---- company
    import critters
    f = critters.fox(); sheet("fox", f, 146, 157, 8); sheet("fox_dark", np.stack([critters.moonlit(a) for a in f]), 146, 157, 8)
    f = critters.owl(); sheet("owl", f, 391, 101, 6)
    save("logo", np.asarray(Image.open(ART / "logo.png")).astype(float))

    # ---- wooden sign under the scene
    SH = 28; r = np.random.default_rng(11)
    wood = np.zeros((SH, W, 4)); g = nd.gaussian_filter(r.random((SH, W)), (.45, 7), mode="wrap"); g = (g - g.mean()) / g.std()
    tone = np.array([(38, 18, 22), (56, 27, 27), (76, 37, 31), (96, 48, 36), (120, 62, 42)])
    idx = np.clip(np.round(2 + g * .75), 0, 4).astype(int); wood[..., :3] = tone[idx]; wood[..., 3] = 255
    for y in (0, SH - 1): wood[y, :, :3] = (22, 10, 16)
    wood[1, :, :3] = np.clip(wood[1, :, :3] * 1.5 + [18, 8, 2], 0, 255); wood[SH - 2, :, :3] *= .55
    for x in (110, 312):
        wood[1:-1, x, :3] = (24, 11, 17); wood[1:-1, x + 1, :3] *= 1.25
    PANELS = [(5, 105), (115, 307), (317, 417)]
    for a, b in PANELS:
        y0, y1 = 5, SH - 5
        wood[y0 - 1, a - 1:b + 1, :3] = (30, 14, 19); wood[y1, a - 1:b + 1, :3] = (140, 76, 50)
        wood[y0:y1, a - 1, :3] = (30, 14, 19); wood[y0:y1, b, :3] = (112, 58, 42)
        wood[y0:y1, a:b, :3] = (19, 11, 20); wood[y0, a:b, :3] = (11, 6, 14)
    for x in (2, 108, 113, 309, 314, 420):
        for y in (3, SH - 4): wood[y, x, :3] = (190, 150, 110); wood[y + 1, x, :3] = (26, 12, 16)
    save("sign", wood)

    (OUT / "sprites.json").write_text(json.dumps(meta, separators=(",", ":")))
    tot = 0
    for f in sorted(OUT.glob("*.png")): tot += f.stat().st_size; print(f"{f.name:16}{f.stat().st_size/1024:7.1f} KB")
    print("total", round(tot / 1024), "KB")


if __name__ == "__main__":
    main()
