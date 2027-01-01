"""GitStarFall: a year of contributions falls into a campfire. Emits one self-contained animated SVG.

usage: python generate.py <login> [-o dist/starfall.svg] [--data sample.json]
Everything runs on SMIL so the whole scene shares a single clock and works inside <img>.
"""
import argparse, base64, datetime, json, math, pathlib, random
import animals
import data as gh
import font

ROOT = pathlib.Path(__file__).resolve().parent
META = json.loads((ROOT / "assets/sprites.json").read_text())
SPR, (FX, FY) = META["sprites"], META["hearth"]
W, SCENE = META["w"], META["h"]
H = SCENE + SPR["sign"]["h"] - 1
GX, GY, PITCH = 30, 45, 7                                   # calendar grid origin and pitch
CREAM, GOLD, DIM = "#e8d8c4", "#ffcf6b", "#7d84b8"
STAGES = ["EMBERS", "SPARK", "KINDLING", "CAMPFIRE", "BONFIRE", "BLAZE", "INFERNO", "WILDFIRE", "SUPERNOVA"]

WINDOWS = set()                                             # clip sizes in use, emitted once into <defs>
T = 76.0                                                    # full loop, seconds
FIRST, RUSH, NOVA, HOLD_END = 1.5, 17.0, 23.9, 62.0


# ------------------------------------------------------------------ helpers
def n(v): return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)
def key(t): return f"{min(max(t / T, 0), 1):.5f}".rstrip("0").rstrip(".") or "0"


def track(attr, points, mode="linear", extra=""):
    """One <animate> over the whole loop from (second, value) pairs."""
    pts, out = sorted(points, key=lambda p: p[0]), []
    if pts[0][0] > 0: pts.insert(0, (0, pts[0][1] if mode == "linear" else pts[0][1]))
    for t, v in pts:
        if mode == "discrete" and out and out[-1][1] == v: continue
        if out and key(out[-1][0]) == key(t): out[-1] = (out[-1][0], v) if mode == "discrete" else out[-1]; continue
        out.append((t, v))
    if mode == "linear" and key(out[-1][0]) != "1": out.append((T, out[-1][1]))
    if len(out) == 1: out.append((T, out[0][1]))
    m = "" if mode == "linear" else f' calcMode="{mode}"'
    return (f'<animate attributeName="{attr}" dur="{n(T)}s" repeatCount="indefinite"{m} '
            f'keyTimes="{";".join(key(t) for t, _ in out)}" values="{";".join(n(v) for _, v in out)}"{extra}/>')


def shown(spans):
    """Visibility only inside the given (start, end) spans."""
    p = [(0, "hidden")]
    for a, b in spans: p += [(a, "visible"), (b, "hidden")]
    return track("visibility", p, "discrete")


def loop(attr, values, dur, mode="linear", begin=0):
    m = "" if mode == "linear" else f' calcMode="{mode}"'
    b = f' begin="{n(begin)}s"' if begin else ""
    return f'<animate attributeName="{attr}" dur="{n(dur)}s"{b} repeatCount="indefinite"{m} values="{";".join(n(v) for v in values)}"/>'


def uri(name): return "data:image/png;base64," + base64.b64encode((ROOT / f"assets/{name}.png").read_bytes()).decode()


def image(name, x=None, y=None, inner="", attrs=""):
    s = SPR[name]; x = s.get("x", 0) if x is None else x; y = s.get("y", 0) if y is None else y
    return f'<image x="{x}" y="{y}" width="{s["w"]}" height="{s["h"]}" href="{uri(name)}"{attrs}>{inner}</image>'


def window(x, y, w, h, body, inner="", attrs=""):
    """Clipped box. Not a nested <svg>: Chrome gives those a separate animation clock."""
    WINDOWS.add((w, h))
    return f'<g transform="translate({x} {y})" clip-path="url(#w{w}x{h})"{attrs}>{inner}{body}</g>'


def frame(s, i): return -(s["fw"] if s["axis"] == "x" else s["fh"]) * i


def sprite(name, inner="", attrs="", drive=None):
    """A film strip behind a window. Loops forever unless `drive` supplies its own frame track."""
    s = SPR[name]; k = s["n"]
    strip = drive or loop(s["axis"], [frame(s, i) for i in range(k)], k / s["fps"], "discrete")
    off = f' {s["axis"]}="{frame(s, -1)}"' if drive else ""
    return window(s["x"], s["y"], s["fw"], s["fh"], f'<image{off} width="{s["w"]}" height="{s["h"]}" href="{uri(name)}">{strip}</image>', inner, attrs)


def path(d, fill, extra="", inner=""):
    return f'<path fill="{fill}" d="{d}"{extra}>{inner}</path>' if inner else f'<path fill="{fill}" d="{d}"{extra}/>'


# ------------------------------------------------------------------ story: who falls when
def plan(info, rng):
    days = [d for d in info["days"] if d["n"]]
    top = max((d["n"] for d in days), default=1)
    for d in days:
        r = math.log1p(d["n"]) / math.log1p(top)
        d["lv"] = 1 if r < .36 else 2 if r < .52 else 3 if r < .68 else 4
        d["x"], d["y"] = GX + d["col"] * PITCH, GY + d["row"] * PITCH
        d["r"] = rng.random()
    days.sort(key=lambda d: (d["n"], d["r"]))                 # least to most, ties scattered over the sky
    if not days: return days
    for d in days: d["r"] = rng.random()                      # decouple flight variance from sort order
    days[-1]["lv"] = 5
    nova, rest = days[-1], days[:-1]
    big = rest[-min(8, len(rest) // 4):] if len(rest) >= 4 else []
    small = rest[:len(rest) - len(big)]
    span = min(RUSH - FIRST, 1.1 * len(small) + 1)            # a quiet year does not have to wait around
    k0 = (.8 / (len(small) + .8)) ** .70 if small else 0
    for i, d in enumerate(small):
        u = (((i + .8) / (len(small) + .8)) ** .70 - k0) / (1 - k0)
        go = FIRST + span * u + (rng.uniform(-.04, .04) if i else 0)
        d["go"] = max(FIRST, min(FIRST + span, go))
        dist = math.hypot(FX - d["x"], FY - 9 - d["y"])
        d["fly"] = .28 + .095 * math.sqrt(dist) + rng.uniform(-.06, .06)
    end = FIRST + span if small else FIRST
    for i, d in enumerate(big):
        d["go"] = end + .35 + i * min(.72, (NOVA - .9 - end) / len(big))
        dist = math.hypot(FX - d["x"], FY - 9 - d["y"])
        d["fly"] = .36 + .095 * math.sqrt(dist) + rng.uniform(-.04, .04)
    nova["go"], nova["fly"] = NOVA, 2.1
    for d in days: d["hit"] = d["go"] + d["fly"]
    return days


# ------------------------------------------------------------------ scene pieces
FALL_SPLINE = (.33, .06, .67, .39)                          # constant gravitational pull (v: 0.18x -> 1.85x)
RISE_SPLINE = (.24, .60, .38, 1)                            # buoyant lift out of the fire, gentle settle

STAR = {1: ("M-1 0h3v1h-3zM0-1h1v3h-1z", "#5f7ccc", "#a9c2ff"), 2: ("M-1 0h3v1h-3zM0-1h1v3h-1z", "#7fa8f2", "#e4eeff"),
        3: ("M-2 0h5v1h-5zM0-2h1v5h-1z", "#8fc0f6", "#ffffff"), 4: ("M-2 0h5v1h-5zM0-2h1v5h-1zM-1-1h3v3h-3z", "#f3b04e", "#fff3c4"),
        5: ("M-4 0h9v1h-9zM0-4h1v9h-1zM-2-1h5v3h-5zM-1-2h3v5h-3z", "#ffc65c", "#ffffff")}
TRAIL = {1: (10, "#8fb0ff", "#cfe0ff"), 2: (13, "#a8c6ff", "#e8f2ff"), 3: (17, "#c4dcff", "#ffffff"),
         4: (24, "#f5ae4a", "#ffe6a3"), 5: (40, "#ffb84d", "#fff0bc")}


def symbols():
    o = []
    for lv, (d, c, core) in STAR.items():
        halo = {3: 5, 4: 7, 5: 14}.get(lv)
        o.append(f'<g id="s{lv}">' + (f'<circle cx=".5" cy=".5" r="{halo}" fill="url(#{"gw" if lv > 3 else "gc"})" opacity=".82"/>' if halo else "")
                 + path(d, c) + (f'<path fill="{core}" d="M-1 0h3v1h-3zM0-1h1v3h-1z"/>' if lv > 3 else f'<path fill="{core}" d="M0 0h1v1h-1z"/>') + "</g>")
    for lv, (L, c, hi) in TRAIL.items():
        halo = {1: 3, 2: 3.5, 3: 5, 4: 8, 5: 15}[lv]
        # pixel-stepped comet wake + trailing micro-sparks (scaled along -X as speed builds)
        thick = 2 if lv == 5 else 1
        y0 = -thick / 2
        outer = f"M0 {n(y0)}h-{L}v{thick}h{L}z" + (f"M0-1.5h-{int(L * .42)}v3h{int(L * .42)}z" if lv >= 4 else "")
        mid = f"M0 {n(y0)}h-{int(L * .62)}v{thick}h{int(L * .62)}z"
        core_t = f"M0-.5h-{max(2, int(L * .28))}v1h{max(2, int(L * .28))}z"
        dots = f"M-{int(L * .82)}-.5h1v1h-1zM-{L + 2} .5h1v1h-1z" + (f"M-{int(L * .55)}-1.5h1v1h-1zM-{L + 5}-.5h1v1h-1z" if lv >= 4 else "")
        o.append(f'<g id="ct{lv}">{path(outer, c, " opacity=\".28\"")}{path(mid, hi, " opacity=\".6\"")}{path(core_t, "#fff", " opacity=\".85\"")}{path(dots, hi, " opacity=\".48\"")}</g>')
        # pixel-art star head matching its resting star
        if lv <= 2:
            head = path("M-1.5-.5h3v1h-3zM-.5-1.5h1v3h-1z", hi) + path("M-.5-.5h1v1h-1z", "#fff")
        elif lv == 3:
            head = path("M-2.5-.5h5v1h-5zM-.5-2.5h1v5h-1z", c) + path("M-1.5-.5h3v1h-3zM-.5-1.5h1v3h-1z", "#fff")
        elif lv == 4:
            head = path("M-2.5-.5h5v1h-5zM-.5-2.5h1v5h-1zM-1.5-1.5h3v3h-3z", c) + path("M-1.5-.5h3v1h-3zM-.5-1.5h1v3h-1z", "#fff5cc") + path("M-.5-.5h1v1h-1z", "#fff")
        else:
            head = path("M-4.5-.5h9v1h-9zM-.5-4.5h1v9h-1zM-2.5-1.5h5v3h-5zM-1.5-2.5h3v5h-3z", c) + path("M-1.5-1.5h3v3h-3z", "#fff8dc") + path("M-.5-.5h2v1h-2z", "#fff")
        o.append(f'<g id="ch{lv}"><circle r="{halo}" fill="url(#{"gw" if lv > 3 else "gc"})" opacity=".78"/>{head}</g>')
    o.append('<g id="ut"><path fill="#ff8a2a" opacity=".32" d="M0-.5h-10v1h10zM-12 .5h1v1h-1z"/><path fill="#ffb94d" opacity=".65" d="M0-.5h-6v1h6z"/><path fill="#fff0b8" opacity=".85" d="M0-.5h-2.5v1h2.5z"/></g>')
    o.append('<g id="uh"><circle r="3.4" fill="url(#gw)" opacity=".75"/><path fill="#ffae45" d="M-1.5-.5h3v1h-3zM-.5-1.5h1v3h-1z"/><path fill="#fff5cc" d="M-.5-.5h1v1h-1z"/></g>')
    o.append('<g id="ns"><circle cx=".5" cy=".5" r="5" fill="url(#gw)" opacity=".7"/><path fill="#ffae45" d="M-2 0h5v1h-5zM0-2h1v5h-1z"/><path fill="#ffe08a" d="M-1-1h3v3h-3z"/><path fill="#fffbe0" d="M0 0h1v1h-1z"/></g>')
    return "".join(o)


def backdrop_stars(rng):
    """Small far-away stars around the calendar: static dust plus a few that twinkle."""
    box = lambda x, y: 26 < x < 400 and 31 < y < 92
    dust = {1: "", 2: "", 3: ""}
    twinkles = ""
    pts = 0
    while pts < 120:
        x, y = rng.randrange(4, W - 4), int(rng.random() ** 1.2 * 86) + 2
        if box(x, y) or (x < 40 and y > 24) or (x > 350 and y > 36) or (x > 382 and y < 38) or (32 < x < 146 and y < 28) or (x > 260 and 6 < y < 18): continue
        pts += 1; dust[1 + pts % 3] += f"M{x} {y}h1v1h-1z"
        if pts % 11 == 0:
            twinkles += path(f"M{x - 1} {y}h3v1h-3zM{x} {y - 1}h1v3h-1z", "#cfd8ff", ' opacity=".2"', loop("opacity", [.1, .1, 1, .1, .1], 3 + rng.random() * 4, begin=-rng.random() * 6))
    return path(dust[1], "#4a5596") + path(dust[2], "#7a86c4", "", loop("opacity", [1, .35, 1], 4.7)) + path(dust[3], "#aab4e4", "", loop("opacity", [.4, 1, .4], 6.1)) + twinkles


def level_story(days):
    """(second, level) steps of the fire, driven by how much of the year has burned."""
    if not days: return [(0, -1)], []
    total, cum, steps, flares, last = sum(d["n"] for d in days), 0, [(0, -1)], [], -1
    order = sorted(days, key=lambda d: d["hit"])
    for i, d in enumerate(order[:-1], 1):
        cum += d["n"]
        p = .5 * i / len(days) + .5 * cum / total
        lv = max(last, 0, min(6, int(p ** .8 * 7.4)))
        if lv != last: steps.append((d["hit"], lv)); last = lv
        elif d["lv"] == 4 and lv < 6: flares.append(d["hit"])
    nova = order[-1]["hit"]
    steps += [(nova - .62, 3), (nova + .1, 7), (nova + 3.6, 6)]
    for i, lv in enumerate((5, 4, 3, 2, 1, 0, -1)): steps.append((HOLD_END + .6 + i * 1.05, lv))
    return steps, [f for f in flares if f < nova - .6]


def lerp_level(steps, table, ramp=.5):
    """Smooth track that follows the fire level through a value table (index 0 is level -1)."""
    pts, prev = [], table[0]
    for t, lv in steps:
        v = table[lv + 1]
        if t > 0: pts += [(t, prev), (t + ramp, v)]
        else: pts.append((0, v))
        prev = v
    clean = []
    for t, v in pts:
        if clean and t <= clean[-1][0]: t = clean[-1][0] + .02
        clean.append((t, v))
    return clean


def light(steps, nova):
    o = []
    tables = {"light1": [.42, .8, 1, 1, 1, 1, 1, 1, 1], "light2": [0, .22, .55, .8, 1, 1, 1, 1, 1],
              "light3": [0, 0, .1, .28, .52, .78, .95, 1, 1], "light4": [0, 0, 0, .05, .16, .34, .6, .82, 1]}
    flick = {"light1": ([1, .8, .95, .72, 1, .88, 1], .9), "light2": ([1, .9, .98, .86, 1, .93, 1], 1.3),
             "light3": ([1, .93, .99, .9, 1], 1.7), "light4": ([1, .94, 1, .91, 1], 2.3)}
    for k, tb in tables.items():
        o.append(f'<g opacity="0">{track("opacity", lerp_level(steps, tb))}{image(k, inner=loop("opacity", *flick[k]))}</g>')
    return "".join(o)


def smooth(attr_points):
    """Keep a hand-built linear track strictly increasing in time."""
    out = []
    for t, v in attr_points:
        if out and t <= out[-1][0]: t = out[-1][0] + .015
        out.append((t, v))
    return out


def flame_track(steps, flares):
    """Walk the level story through the half-size sheets: [(second, sheet index or None)]."""
    want = sorted([(t, lv * 2 if lv >= 0 else None) for t, lv in steps] + [(f, "up") for f in flares], key=lambda p: p[0])
    seq, busy = [(0, None)], 0
    for t, target in want:
        cur = seq[-1][1]; t = max(t, busy)
        if target == "up":
            if cur is not None and cur < 13: seq += [(t, cur + 1), (t + .55, cur)]; busy = t + .8
            continue
        if target == cur: continue
        if target is None or cur is None: seq.append((t, target)); busy = t + .3; continue
        way = 1 if target > cur else -1; hops = abs(target - cur); gap = .3 if hops <= 3 else .55 / hops
        for h in range(hops): seq.append((t + h * gap, cur + way * (h + 1)))
        busy = t + hops * gap
    return seq


def fire(steps, flares):
    seq = flame_track(steps, flares); pts = {i: [(0, 0)] for i in range(15)}
    for k, (a, i) in enumerate(seq):                          # taller sheets sit on top, so growing fades in and shrinking fades out
        if i is None: continue
        prev = seq[k - 1][1]; b, nxt = seq[k + 1] if k + 1 < len(seq) else (T, None)
        f = min(.34, max(.08, (b - a) * .9)); p = pts[i]
        p += [(a, p[-1][1]), (a + f, 1)] if prev is None or prev < i else [(a, p[-1][1]), (a + .02, 1)]
        p += [(b, 1), (b + .34, 1), (b + .38, 0)] if nxt is not None and nxt > i else [(b, 1), (b + .34, 0)]
    glow = [2, 14, 24, 36, 50, 66, 82, 100, 150]
    o = f'<circle cx="{FX}" cy="{FY - 16}" r="2" fill="url(#gf)">{track("r", lerp_level(steps, glow, .6))}{loop("opacity", [1, .84, .96, .78, 1, .9, 1], 1.1)}</circle>'
    o += sprite("embers")
    for i, p in pts.items():
        if len(p) > 1: o += sprite(f"fire{i}", track("opacity", smooth(p)), ' opacity="0"')
    o += image("logs", inner=track("opacity", lerp_level(steps, [0, .5, .9, 1, 1, 1, 1, 1, 1])), attrs=' opacity="0"')
    for i, table in enumerate(([0, 1, 1, 1, .4, 0, 0, 0, 0], [0, 0, 0, .3, 1, 1, 1, .5, .5], [0, 0, 0, 0, 0, 0, .4, 1, 1])):
        o += sprite(f"sparks{i}", track("opacity", lerp_level(steps, table, .7)), ' opacity="0"')
    return o


def merge(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1] + .001: out[-1] = (out[-1][0], max(b, out[-1][1]))
        else: out.append((a, b))
    return out


def bursts(days):
    o, order = "", sorted(days, key=lambda d: d["hit"])
    for name, pick, gap in (("burst0", [d["hit"] for d in order if d["lv"] < 4], .62), ("burst1", [d["hit"] for d in order if d["lv"] == 4], .9)):
        s = SPR[name]; pts, last = [(0, frame(s, -1))], -9
        for t in pick:
            if t - last < gap: continue
            last = t; pts += [(t + i / s["fps"], frame(s, i)) for i in range(s["n"])] + [(t + s["n"] / s["fps"], frame(s, -1))]
        if len(pts) > 1: o += sprite(name, drive=track(s["axis"], pts, "discrete"))
    return o


def calendar(info, days, rng, nova):
    lit = {(d["col"], d["row"]) for d in days}
    ghosts = "".join(f"M{GX + d['col'] * PITCH} {GY + d['row'] * PITCH}h1v1h-1z" for d in info["days"] if not d["n"])
    months, last = "", -9
    seen = None
    for d in info["days"]:
        m = d["date"][5:7]
        if d["row"] == 0 and m != seen:
            if d["col"] - last >= 3 and d["col"] < 51 and seen is not None or (seen is None and int(d["date"][8:]) < 12):
                name = "JANFEBMARAPRMAYJUNJULAUGSEPOCTNOVDEC"[int(m) * 3 - 3:int(m) * 3]
                months += font.small(name, GX + d["col"] * PITCH - 1, 35); last = d["col"]
            seen = m
    away = track("opacity", [(0, 1), (nova + .2, 1), (nova + 2, 0), (HOLD_END - .5, 0), (HOLD_END + 1.5, 1), (T, 1)]) if days else ""
    o = f'<g>{away}{path(ghosts, "#2a3466", " opacity=\".62\"")}{path(months, "#7f87ba", " opacity=\".85\"")}</g>'
    twinkle = {1: ([1, .45, 1], 3.4), 2: ([1, .55, 1], 2.9), 3: ([1, .6, 1], 2.3), 4: ([1, .72, 1], 1.7)}
    groups = {}
    for d in days:
        back = HOLD_END + 2.4 + d["col"] / 52 * 5 + d["r"] * .8
        d["back"] = back
        use = (f'<use href="#s{d["lv"]}" x="{d["x"]}" y="{d["y"]}">'
               + track("opacity", [(0, 1), (d["go"] - .02, 1), (d["go"], 0), (back, 0), (back + 1.2, 1), (T, 1)]) + "</use>")
        groups.setdefault((d["lv"], int(d["r"] * 3)), []).append(use)
    for (lv, b), us in groups.items():
        if lv in twinkle: v, s = twinkle[lv]; o += f'<g>{loop("opacity", v, s + b * .7, begin=-b * 1.3)}{"".join(us)}</g>'
        else:                                                 # the brightest day holds its breath before it falls
            go = days[-1]["go"]; x, y = days[-1]["x"] + .5, days[-1]["y"] + .5
            o += (f'<g><circle cx="{x}" cy="{y}" r="0" fill="url(#gw)">' + track("r", [(0, 0), (go - 2.2, 0), (go - .25, 34), (go, 6), (go + .1, 0), (T, 0)]) + "</circle>"
                  + path(f"M{x - 26} {y - .5}h52v1h-52zM{x - .5} {y - 20}h1v40h-1z", "#fff0b8", ' opacity="0"', track("opacity", [(0, 0), (go - 1.5, 0), (go - .3, .95), (go, 0), (T, 0)]))
                  + "".join(us) + "</g>")
    return o


def falling(days, rng):
    o = []
    sp = " ".join(n(v) for v in FALL_SPLINE)
    for d in days:
        x0, y0 = d["x"] + .5, d["y"] + .5
        x1, y1 = FX + (d["r"] - .5) * 14, FY - 7 - rng.random() * 5
        dx, dy = x1 - x0, y1 - y0
        sway = rng.uniform(-14, 14) if abs(dx) < 35 else rng.uniform(-8, 8)
        cx = x0 + dx * rng.uniform(.46, .58) + sway
        cy = y0 + dy * rng.uniform(.16, .30)
        if d["lv"] == 5: o.append(stardust(d, ((x0, y0), (cx, cy), (x1, y1)), rng))
        go, hit = d["go"], d["hit"]
        a, mid, b = key(go), key(go + d["fly"] * .42), key(hit)
        tail = (f'<use href="#ct{d["lv"]}"><animateTransform attributeName="transform" type="scale" dur="{n(T)}s" repeatCount="indefinite" '
                f'keyTimes="0;{a};{mid};{b};1" values=".08 1;.08 1;1 1;1.12 1;1 1"/></use>')
        o.append(f'<g visibility="hidden">{shown([(go, hit)])}<animateMotion dur="{n(T)}s" repeatCount="indefinite" calcMode="spline" rotate="auto" '
                 f'keyPoints="0;0;1;1" keyTimes="0;{a};{b};1" keySplines="0 0 1 1;{sp};0 0 1 1" path="M{n(x0)} {n(y0)}Q{n(cx)} {n(cy)} {n(x1)} {n(y1)}"/>'
                 f'{tail}<use href="#ch{d["lv"]}"/></g>')
    return "".join(o)


def hush(nova):
    """The valley holds its breath while the brightest star comes down."""
    return (f'<rect width="{W}" height="{SCENE}" fill="#02030d" opacity="0">'
            + track("opacity", [(0, 0), (nova - 2.6, 0), (nova - .7, .42), (nova - .04, .62), (nova, 0), (T, 0)]) + "</rect>")


def ease(t, x1=FALL_SPLINE[0], y1=FALL_SPLINE[1], x2=FALL_SPLINE[2], y2=FALL_SPLINE[3]):
    """Cubic-bezier easing, the same curve the falling stars use."""
    lo, hi = 0, 1
    for _ in range(24):
        m = (lo + hi) / 2; x = 3 * (1 - m) ** 2 * m * x1 + 3 * (1 - m) * m * m * x2 + m ** 3
        lo, hi = (m, hi) if x < t else (lo, m)
    return 3 * (1 - lo) ** 2 * lo * y1 + 3 * (1 - lo) * lo * lo * y2 + lo ** 3


def stardust(d, curve, rng):
    """Glitter shed by the brightest star along its way."""
    (x0, y0), (cx, cy), (x1, y1) = curve; o = ""
    for i in range(30):
        u = .12 + .86 * i / 30; p = ease(u); t = d["go"] + d["fly"] * u
        x = (1 - p) ** 2 * x0 + 2 * (1 - p) * p * cx + p * p * x1 + rng.gauss(0, 2.2); y = (1 - p) ** 2 * y0 + 2 * (1 - p) * p * cy + p * p * y1 + rng.gauss(0, 2.2)
        big = i % 4 == 0; e = t + rng.uniform(.5, 1.3)
        o += (f'<path fill="{rng.choice(["#fff3c4", "#ffd070", "#ffad48"])}" opacity="0" d="{"M-1 0h3v1h-3zM0-1h1v3h-1z" if big else "M0 0h1v1h-1z"}" transform="translate({int(x)} {int(y)})">'
              + track("opacity", [(0, 0), (t, 0), (t + .04, 1), (t + .3, .8), (e, 0), (T, 0)]) + "</path>")
    return o


def nova_light(nova):
    """The whole valley flares up in its own colours, clouds lit from below."""
    return (f'<g opacity="0">{track("opacity", [(0, 0), (nova, 0), (nova + .03, 1), (nova + .22, 1), (nova + .6, .62), (nova + 1.2, .25), (nova + 2.1, 0), (T, 0)])}{image("valley")}</g>')


def nova_fx(nova, rng):
    s = SPR["blast"]
    drive = track(s["axis"], [(0, frame(s, -1))] + [(nova + i / s["fps"], frame(s, i)) for i in range(s["n"])] + [(nova + s["n"] / s["fps"], frame(s, -1))], "discrete")
    o = (f'<circle cx="{FX}" cy="{FY - 20}" r="260" fill="url(#gn)" opacity="0">{track("opacity", [(0, 0), (nova, 0), (nova + .03, .6), (nova + .14, .4), (nova + .8, 0), (T, 0)])}</circle>'
         + sprite("blast", drive=drive))
    for i in range(34):                                       # glowing ash comes down over the camp for a while
        t = nova + rng.uniform(1, 5.5); dur = rng.uniform(5, 9); x = FX + rng.gauss(0, 95); y = rng.uniform(20, 70); sway = rng.uniform(5, 13)
        fall = rng.uniform(80, 125)
        o += (f'<path fill="{rng.choice(["#ff9a3c", "#ffc66a", "#e8622a"])}" opacity="0" d="M0 0h1v1h-1z">'
              + track("opacity", [(0, 0), (t, 0), (t + .5, .95), (t + dur * .6, .7), (t + dur, 0), (T, 0)])
              + f'<animateMotion dur="{n(T)}s" repeatCount="indefinite" calcMode="linear" keyPoints="0;0;1;1" keyTimes="0;{key(t)};{key(t + dur)};1" '
              f'path="M{n(x)} {n(y)}q{n(sway)} {n(fall * .17)} 0 {n(fall * .33)}t0 {n(fall * .33)}t0 {n(fall * .33)}"/></path>')
    return o


def shake(nova):
    seq = [(0, 0), (-2, 2), (3, -2), (-3, -1), (2, 2), (-2, 1), (2, -1), (-1, 1), (1, 0), (-1, 0), (0, 1), (0, 0)]
    pts = [(0, "0 0")] + [(nova + .05 + i * .05, f"{x} {y}") for i, (x, y) in enumerate(seq)]
    ks, vs = ";".join(key(t) for t, _ in pts), ";".join(v for _, v in pts)
    return f'<animateTransform attributeName="transform" type="translate" calcMode="discrete" dur="{n(T)}s" repeatCount="indefinite" keyTimes="{ks}" values="{vs}"/>'


# ------------------------------------------------------------------ after the blast: a sky of its own
def on_turn(i, count):
    """Show a group only on every count-th run of the loop, so each run ends with another animal."""
    if count == 1: return ""
    vals = ["none"] * count; vals[i] = "inline"
    return (f'<animate attributeName="display" dur="{n(T * count)}s" repeatCount="indefinite" calcMode="discrete" '
            f'keyTimes="{";".join(f"{k / count:.6f}" if k else "0" for k in range(count))}" values="{";".join(vals)}"/>')


def night_sky(days, nova, rng, first_animal):
    """Days that burned rise again as stars; the brightest ones draw an animal, a different one each time around."""
    first = nova + 1.1

    def rise(x, y, go, dur, lv, gone, pulse=""):
        x0, y0 = FX + rng.gauss(0, 7), FY - 18 - rng.random() * 24
        cx, cy = x0 + (x - x0) * rng.uniform(.16, .30), min(y0 - 22, y + (y0 - y) * rng.uniform(.10, .24))
        a, mid, b = key(go), key(go + dur * .45), key(go + dur)
        sp = " ".join(n(v) for v in RISE_SPLINE)
        tail = (f'<use href="#ut"><animateTransform attributeName="transform" type="scale" dur="{n(T)}s" repeatCount="indefinite" '
                f'keyTimes="0;{a};{mid};{b};1" values="1 1;1 1;.85 1;.08 1;1 1"/></use>')
        fly = (f'<g visibility="hidden">{shown([(go, go + dur)])}<animateMotion dur="{n(T)}s" repeatCount="indefinite" calcMode="spline" rotate="auto" keyPoints="0;0;1;1" '
               f'keyTimes="0;{a};{b};1" keySplines="0 0 1 1;{sp};0 0 1 1" path="M{n(x0)} {n(y0)}Q{n(cx)} {n(cy)} {x + .5} {y + .5}"/>{tail}<use href="#uh"/></g>')
        return fly, f'<g>{pulse}<use href="#s{lv}" x="{x}" y="{y}" visibility="hidden">{shown([(go + dur, gone)])}</use></g>'

    names = list(animals.ANIMALS); names = names[first_animal % len(names):] + names[:first_animal % len(names)]
    flying, resting = "", ""
    for i, name in enumerate(names):
        a = animals.placed(name); pts = a["points"]; up, stars, lines = "", "", ""; left = min(x for x, _ in pts.values())
        for k, (x, y) in pts.items():
            f, s = rise(x, y, first + rng.random() * 1.8, 1.5 + rng.random() * .6, 4 if k in a["bright"] else 3, HOLD_END + .6 + rng.random() * 2,
                        loop("opacity", [1, 1, .65, 1, 1], 6.5, begin=-10 + (x - left) * .02))
            up += f; stars += s
        t = nova + 5; size = sum(math.dist(pts[p], pts[q]) for c in a["lines"] for p, q in zip(c, c[1:]))
        for c in a["lines"]:
            for p, q in zip(c, c[1:]):                        # drawn stroke by stroke, like a finger tracing it
                (x0, y0), (x1, y1) = pts[p], pts[q]; L = math.hypot(x1 - x0, y1 - y0); u = min(.35, 3.4 / L); dur = 4.6 * L / size
                lines += (f'<path pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" d="M{n(.5 + x0 + (x1 - x0) * u)} {n(.5 + y0 + (y1 - y0) * u)}'
                          f'L{n(.5 + x1 - (x1 - x0) * u)} {n(.5 + y1 - (y1 - y0) * u)}">'
                          + track("stroke-dashoffset", [(0, 1), (t, 1), (t + dur, 0), (HOLD_END + 1.2, 0), (HOLD_END + 1.25, 1), (T, 1)]) + "</path>"); t += dur
        skin = " ".join(f"{pts[k][0] + .5},{pts[k][1] + .5}" for k in a["skin"])
        body = track("opacity", [(0, 0), (t - .4, 0), (t + 1.6, .22), (HOLD_END - .5, .22), (HOLD_END + .8, 0), (T, 0)])
        stroke = track("opacity", [(0, 0), (nova + 4.9, 0), (nova + 5, .85), (HOLD_END - .3, .85), (HOLD_END + .9, 0), (T, 0)])
        hide = ' display="none"' if i else ""
        flying += f"<g{hide}>{on_turn(i, len(names))}{up}</g>"
        resting += (f'<g{hide}>{on_turn(i, len(names))}<polygon points="{skin}" fill="#a9c4ff" opacity="0">{body}</polygon>'
                    f'<g class="ln" fill="none" stroke="#eef3ff" stroke-width=".9" opacity="0">{stroke}{lines}</g>{stars}</g>')
    scattered = []                                            # a handful of loose stars, kept well apart and away from the animal
    for _ in range(4000):
        if len(scattered) >= min(24, max(0, len(days) - 27)): break
        x, y = rng.randrange(44, 384), rng.randrange(28, 86)
        if 122 < x < 294 or (x > 345 and y > 70) or any(math.dist((x, y), q) < 15 for q in scattered): continue
        scattered.append((x, y))
        f, s = rise(x, y, first + rng.random() * 3.2, 1.4 + rng.random(), rng.choice((1, 1, 1, 1, 2)), HOLD_END + rng.random() * 2.6)
        flying += f; resting += s
    return flying, resting


def aurora(nova):
    fade = lambda top: track("opacity", [(0, 0), (nova + 2.2, 0), (nova + 7, top), (HOLD_END - 1, top), (HOLD_END + 3, 0), (T, 0)])
    return f'<g opacity="0">{fade(.8)}{sprite("aurora")}</g>', f'<g opacity="0">{fade(.7)}{sprite("lake_aurora")}</g>'


# ------------------------------------------------------------------ life around the fire
def fireflies(rng, steps):
    zones = [((10, 44), (112, 150)), ((126, 174), (124, 148)), ((242, 272), (132, 148)), ((342, 412), (122, 166))]
    o = ""
    for i in range(12):
        (xa, xb), (ya, yb) = zones[i % len(zones)]
        x, y = rng.uniform(xa, xb), rng.uniform(ya, yb)
        p = [(x + rng.uniform(-11, 11), y + rng.uniform(-7, 7)) for _ in range(4)]
        d = f"M{n(x)} {n(y)}C" + " ".join(f"{n(a)} {n(b)}" for a, b in p[:2]) + f" {n(p[2][0])} {n(p[2][1])}S{n(p[3][0])} {n(p[3][1])} {n(x)} {n(y)}"
        dur = rng.uniform(10, 18)
        r_glow = 3.2 if i % 3 == 0 else 2.5
        core = "#f5ffaa" if i % 2 else "#ffea84"
        o += (f'<g><animateMotion dur="{n(dur)}s" begin="-{n(rng.uniform(0, 10))}s" repeatCount="indefinite" path="{d}"/>'
              f'<g>{loop("opacity", [0, 0, .95, .7, .12, 0, 0, 0], rng.uniform(4.2, 7.2), begin=-rng.uniform(0, 6))}'
              f'<circle cx=".5" cy=".5" r="{n(r_glow)}" fill="url(#gy)" opacity=".82"/><path fill="{core}" d="M0 0h1v1h-1z"/></g></g>')
    dim = lerp_level(steps, [1, 1, .95, .8, .55, .35, .2, .15, .12], 1.2)
    return f'<g opacity="1">{track("opacity", dim)}{o}</g>'


def shooting(times):
    o = ""
    for t, x, y, dx, dy in times:
        o += (f'<g visibility="hidden">{shown([(t, t + .95)])}<animateMotion dur="{n(T)}s" repeatCount="indefinite" rotate="auto" keyPoints="0;0;1;1" keyTimes="0;{key(t)};{key(t + .95)};1" '
              f'calcMode="linear" path="M{x} {y}l{dx} {dy}"/><g>{track("opacity", [(0, 0), (t, 0), (t + .2, 1), (t + .6, .9), (t + .95, 0), (T, 0)])}'
              '<path fill="#9fc0ff" opacity=".42" d="M0-.5h-34v1h34zM-38-.5h2v1h-2zM-43 .5h1v1h-1z"/><path fill="#d8e8ff" opacity=".78" d="M0-.5h-15v1h15z"/><path fill="#fff" d="M-1-.5h2v1h-2zM-.5-1h1v2h-1z"/></g></g>')
    return o


def village():
    o = ""
    for i, (x, y) in enumerate([(256, 137), (280, 140), (311, 138), (320, 135), (330, 136), (343, 116)]):
        o += path(f"M{x} {y}h{2 if i in (2, 3, 4) else 1}v{2 if i > 1 else 1}h-{2 if i in (2, 3, 4) else 1}z", "#ffc56a", "", loop("opacity", [.9, .6, .95, .7, .9], 3 + i * .9))
    return o


def steam(steps):
    o = ""
    for i in range(3):
        o += (f'<path fill="none" stroke="#cfc6d8" stroke-width="1" opacity="0" d="M{284 + i * 2} 153c-2-3 2-5 0-8s2-5 0-8">{loop("opacity", [0, .5, 0], 3.3, begin=-i * 1.1)}'
              f'<animateTransform attributeName="transform" type="translate" values="0 3;1 -6" dur="3.3s" begin="-{n(i * 1.1)}s" repeatCount="indefinite"/></path>')
    return f'<g opacity="0">{track("opacity", lerp_level(steps, [0, 0, 0, .3, .7, 1, 1, 1, 1], 1))}{o}</g>'


def smoke(steps):
    o = ""
    for i in range(4):
        x = FX - 3 + i * 2
        o += (f'<path fill="none" stroke="#8b8fb5" stroke-width="{1 + i % 2}" opacity="0" d="M{x} {FY - 6}c-5-8 6-12 1-21s5-12 1-22">{loop("opacity", [0, .3, .16, 0], 5.2, begin=-i * 1.3)}'
              f'<animateTransform attributeName="transform" type="translate" values="0 6;{(-1) ** i * 5} -20" dur="5.2s" begin="-{n(i * 1.3)}s" repeatCount="indefinite"/></path>')
    return f'<g opacity="1">{track("opacity", lerp_level(steps, [1, .5, 0, 0, 0, 0, 0, 0, 0], .8))}{o}</g>'


# ------------------------------------------------------------------ the sign
def odometer(days, total, x, y):
    marks, cum = [(0, 0)], 0
    for d in sorted(days, key=lambda d: d["hit"]): cum += d["n"]; marks.append((d["hit"], cum))
    if marks[-1][1]:                                          # count the total, which can include private work
        k = total / marks[-1][1]; marks = [(t, round(v * k)) for t, v in marks]
    end = marks[-1][1]
    marks += [(HOLD_END + 1 + i * .22, round(end * (1 - (i + 1) / 32) ** 1.6)) for i in range(32)]
    digits, o = max(1, len(str(end))), ""
    reel = "".join(f'<path d="{font.big(str(i), 0, i * 8)}"/>' for i in range(10))
    o += f'<defs><g id="reel">{reel}</g></defs>'
    cx = x
    for p in range(digits):
        place = 10 ** (digits - 1 - p)
        pts = [(t, -8 * (v // place % 10) if v >= place or place == 1 else 9) for t, v in marks]
        o += window(cx, y, 5, 7, f'<use href="#reel" fill="{GOLD}" y="{0 if place == 1 else 9}">{track("y", pts, "discrete")}</use>')
        cx += 6
        if place in (1000, 1000000):
            on = next(t for t, v in marks if v >= place); off = [t for t, v in marks if t > HOLD_END and v < place][0]
            o += f'<path fill="{GOLD}" visibility="hidden" d="M{cx} {y + 5}h1v2h-1zM{cx - 1} {y + 7}h1v1h-1z">{shown([(on, off)])}</path>'; cx += 3
    return o, cx


def sign(info, days, steps, nova):
    y = SCENE - 1
    o = [image("sign", 0, y)]
    cur, best = gh.streaks(info["days"])
    # left: streak
    o.append('<g>' + path(f"M13 {y + 8}h1v1h1v1h1v2h1v-1h1v2h1v4h-1v1h-1v1h-5v-1h-1v-1h-1v-3h1v-2h1v-1h1z", "#f0541c") + path(f"M14 {y + 12}h1v1h1v2h1v2h-1v1h-3v-1h-1v-2h1v-1h1z", "#ffb93a", "", loop("opacity", [1, .7, 1, .8, 1], .9)) + "</g>")
    o.append(path(font.big(f"{cur} DAY", 25, y + 7) , GOLD) + path(font.small("STREAK", 25 + len(f"{cur} DAY") * 6 + 2, y + 9), CREAM)
             + path(font.small(f"LONGEST {best} DAY{'S' * (best != 1)}", 25, y + 17), "#9a7d72"))
    # middle: how far the fire has come, then what it was fed with
    x0, x1, by = 121, 302, y + 16; w = x1 - x0
    total = sum(d["n"] for d in days) or 1; pts, cum = [(0, 0)], 0
    for d in sorted(days, key=lambda d: d["hit"]):
        pts.append((d["hit"], pts[-1][1])); cum += d["n"]; pts.append((d["hit"] + .3, round(w * (.5 * cum / total + .5 * min(1, (d["hit"] - FIRST) / max(1, nova - FIRST))))))
    clean = []
    for t, v in pts:
        if clean and t <= clean[-1][0]: t = clean[-1][0] + .01
        clean.append((t, max(v, clean[-1][1] if clean else 0)))
    if days: clean[-1] = (clean[-1][0], w); clean += [(HOLD_END + 1, w), (HOLD_END + 8, 0)]
    o.append(path(f"M{x0} {by}h{w}v4h-{w}z", "#2c1a24"))
    o.append(f'<g fill="url(#bar)"><rect x="{x0}" y="{by}" height="4" width="0">{track("width", clean)}</rect></g><path fill="#fff1c0" opacity=".55" d="M{x0} {by}h{w}v1h-{w}z" clip-path="url(#fuel)"/>')
    o.append(f'<clipPath id="fuel"><rect x="{x0}" y="{by}" height="4" width="0">{track("width", clean)}</rect></clipPath>')
    swap, back = nova + 6.5, HOLD_END - .4
    names, lvls = {}, [p for p in steps if not nova - .7 < p[0] < nova] + [(T, None)]
    for (a, lv), (b, _) in zip(lvls, lvls[1:]):
        if lv == 6 and a > nova: names.setdefault(8, []).append((nova, swap))
        elif lv == 7: continue
        else: names.setdefault(lv + 1, []).append((a, b))
    for i, sp in names.items():
        s = STAGES[i] if i else "AWAITING STARS"
        o.append(path(font.small(s, (x0 + x1 - font.small_w(s)) // 2, y + 8), "#ffe3a0" if i > 5 else "#d99a5c", ' visibility="hidden"', shown(sp)))
    langs, rest = info["langs"][:4], 1 - sum(l["share"] for l in info["langs"][:4])
    if langs:
        shares = [max(l["share"], .02) for l in langs] + ([max(rest, 0)] if rest > .005 else []); k = w / sum(shares)
        g, x = "", x0
        labels = [f"{l['name']} {l['share'] * 100:.0f}%" if l["share"] >= .01 else f"{l['name']}" for l in langs]
        while labels and sum(font.small_w(t) + 9 for t in labels) - 4 > w: labels.pop()
        lx = x0 + (w - sum(font.small_w(t) + 9 for t in labels) + 4) // 2
        for i, s in enumerate(shares):
            ww = round(s * k) if i < len(shares) - 1 else x1 - x; c = langs[i]["color"] if i < len(langs) else "#6d6480"
            g += path(f"M{x} {by}h{ww}v4h-{ww}z", c) + path(f"M{x} {by}h{ww}v1h-{ww}z", "#fff", ' opacity=".28"') + (path(f"M{x} {by}h1v4h-1z", "#130b14") if i else ""); x += ww
        for i, t in enumerate(labels):
            g += path(f"M{lx} {y + 9}h3v3h-3z", langs[i]["color"]) + path(font.small(t, lx + 5, y + 8), CREAM); lx += font.small_w(t) + 9
        o.append(f'<g opacity="0">{track("opacity", [(0, 0), (swap, 0), (swap + .6, 1), (back, 1), (back + .5, 0), (T, 0)])}{g}</g>')
    # right: the odometer
    wid = len(f"{info['total']:,}") * 6; dx = 323
    odo, _ = odometer(days, info["total"], dx, y + 7); o.append(odo)
    o.append(path(font.small("CONTRIBUTIONS", dx, y + 17), "#9a7d72") + path(font.small("IN 365 DAYS", dx + wid + 3, y + 9), CREAM))
    return "".join(o)


def header(info):
    who = info["login"]
    if len(who) > 20: who = who[:19] + "."
    if info["days"]:
        y0, y1 = info["days"][0]["date"][:4], info["days"][-1]["date"][:4]
        span = y0 if y0 == y1 else f"{y0}-{y1}"
        sub = f"{who} / {span}" if font.small_w(f"{who} / {span}") <= 145 else who
    else: sub = who
    o = image("logo", 11, 6) + path(font.big("STARLIGHT LOG", 38, 9), CREAM) + path(font.small(sub, 38, 20), "#7d85b8")
    x = 264; o += path(font.small("DUSK", x, 10), "#9ca4d1"); x += font.small_w("DUSK") + 6
    for i, (step, sec) in enumerate(((8, 3.4), (9, 2.9), (11, 2.3), (13, 1.9), (0, 1.6)), 1):
        o += f'<g>{loop("opacity", [1, .6, 1], sec, begin=-i * .7)}<use href="#s{i}" x="{x}" y="12"/></g>'; x += step
    return o + path(font.small("SUPERNOVA", x + 10, 10), GOLD)


# ------------------------------------------------------------------ assembly
def render(info, first_animal=0):
    rng = random.Random(info["login"])
    days = plan(info, rng); steps, flares = level_story(days)
    nova = days[-1]["hit"] if days else T
    grad = lambda i, *stops: f'<radialGradient id="{i}">' + "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops) + "</radialGradient>"
    defs = (grad("gf", (0, "#ffd080", .62), (.3, "#ff8a30", .34), (.65, "#e0461c", .12), (1, "#b02a20", 0)) + grad("gw", (0, "#fff1b8", .9), (.35, "#ffb648", .4), (1, "#ff8a2a", 0))
            + grad("gc", (0, "#cfe2ff", .7), (.4, "#7fb0ff", .28), (1, "#4a78e0", 0)) + grad("gy", (0, "#ffe97a", .75), (.4, "#ffc83a", .25), (1, "#ffb020", 0)) + grad("gm", (0, "#ffe2a0", .34), (.5, "#c78a78", .13), (1, "#6a5aa0", 0))
            + grad("gn", (0, "#fffdf0", 1), (.16, "#fff0b4", .92), (.38, "#ffc04e", .5), (.7, "#f0702a", .2), (1, "#a03050", .05))
            + '<linearGradient id="bar"><stop offset="0" stop-color="#b8321c"/><stop offset=".5" stop-color="#f26a1e"/><stop offset="1" stop-color="#ffc74a"/></linearGradient>'
            + f'<clipPath id="card"><rect width="{W}" height="{H}" rx="5"/></clipPath><clipPath id="view"><rect width="{W}" height="{SCENE}"/></clipPath>' + symbols())
    up, reborn = night_sky(days, nova, rng, first_animal) if days else ("", "")
    curtains, shimmer = aurora(nova) if days else ("", "")
    lamp = lerp_level(steps, [0, 0, 0, .0, .75, 1, 1, 1, 1], .25)
    fox = lerp_level(steps, [0, .18, .5, .85, 1, 1, 1, 1, 1])
    owl = lerp_level(steps, [.12, .12, .15, .2, .35, .6, .85, 1, 1])
    lake = lerp_level(steps, [0, 0, 0, .15, .4, .65, .9, 1, 1])
    scene = "".join([
        image("night"), backdrop_stars(rng),
        f'<circle cx="402" cy="19" r="34" fill="url(#gm)">{loop("opacity", [1, .8, 1], 7)}</circle>', image("moon", 389, 5),
        curtains, header(info), village(), sprite("glitter"), light(steps, nova), nova_light(nova) if days else "",
        f'<g opacity="0">{track("opacity", lake)}{sprite("reflection")}</g>', shimmer,
        f'<g opacity="0">{track("opacity", lamp)}{image("lantern", inner=loop("opacity", [1, .93, 1, .9, .97, 1], 2.1))}</g>',
        f'<g opacity=".12">{track("opacity", owl)}{sprite("owl")}</g>',
        sprite("fox_dark"), f'<g opacity="0">{track("opacity", fox)}{sprite("fox")}</g>',
        hush(nova) if days else "", calendar(info, days, rng, nova), reborn, steam(steps), smoke(steps), fire(steps, flares), bursts(days), fireflies(rng, steps),
        shooting([(9.5, 250, 22, -120, 26), (41, 330, 22, -150, 30), (56, 90, 24, 130, 22)]),
        nova_fx(nova, rng) if days else "", up, falling(days, rng)])
    footer = sign(info, days, steps, nova)
    defs += "".join(f'<clipPath id="w{w}x{h}"><rect width="{w}" height="{h}"/></clipPath>' for w, h in sorted(WINDOWS))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * 3}" height="{H * 3}" role="img" aria-labelledby="t">'
            f'<title id="t">{info["login"]}: {info["total"]:,} contributions in the last year, falling as stars into a campfire</title>'
            f'<style>image{{image-rendering:pixelated}}path,rect{{shape-rendering:crispEdges}}.ln path{{shape-rendering:auto}}</style><defs>{defs}</defs>'
            f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="#05060f"/><g clip-path="url(#view)"><g>{shake(nova) if days else ""}{scene}</g></g>{footer}</g>'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="4.5" fill="none" stroke="#222645"/></svg>')


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("login"); ap.add_argument("-o", default="dist/starfall.svg"); ap.add_argument("--data"); ap.add_argument("--animal", type=int, help="which animal opens; defaults to the day, so it changes daily")
    a = ap.parse_args()
    info = json.loads(pathlib.Path(a.data).read_text()) if a.data else gh.fetch(a.login)
    out = pathlib.Path(a.o); out.parent.mkdir(parents=True, exist_ok=True); svg = render(info, datetime.date.today().toordinal() if a.animal is None else a.animal); out.write_text(svg, encoding="utf-8")
    print(f"{out}: {len(svg) / 1024:.0f} KB, {info['total']} contributions on {sum(1 for d in info['days'] if d['n'])} days")
