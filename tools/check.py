"""Validate generated SVGs on awkward inputs: empty year, one day, every day busy, long names."""
import copy, datetime, pathlib, random, sys
import xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import generate as g

# a made-up year: quiet at first, then busier
_r, _start = random.Random(4), datetime.date(2025, 1, 5)
base = dict(login="octocat", days=[dict(date=str(_start + datetime.timedelta(i)), n=int(_r.expovariate(.12)) if i > 150 and _r.random() < .5 else 0,
                                        col=i // 7, row=i % 7) for i in range(366)],
            langs=[dict(name="Rust", share=.6, color="#dea584"), dict(name="Python", share=.3, color="#3572A5"), dict(name="C", share=.1, color="#555555")])
base["total"] = sum(d["n"] for d in base["days"])


def variant(login, fn, langs=None):
    v = copy.deepcopy(base); v["login"] = login
    for i, d in enumerate(v["days"]): d["n"] = fn(i, d)
    v["total"] = sum(d["n"] for d in v["days"]); v["langs"] = base["langs"] if langs is None else langs; return v


r = random.Random(1); last = len(base["days"]) - 1
cases = {"typical": base, "empty": variant("nobody", lambda i, d: 0, []), "one-day": variant("x", lambda i, d: 3 * (i == last)),
         "three-days": variant("ab-c", lambda i, d: (i > last - 3) * (i % 3 + 1)), "flat": variant("same-every-day", lambda i, d: 1),
         "heavy": variant("a-very-long-user-name-that-does-not-fit", lambda i, d: r.randrange(1, 400))}
bad = 0
for name, info in cases.items():
    svg = g.render(info); root = ET.fromstring(svg); errs = []
    ids = {e.get("id") for e in root.iter() if e.get("id")}
    for e in root.iter():
        kt = e.get("keyTimes")
        if kt:
            k = [float(x) for x in kt.split(";")]; v = (e.get("values") or e.get("keyPoints")).split(";")
            if len(k) != len(v): errs.append("length")
            if k != sorted(k) or k[0] != 0 or k[-1] > 1: errs.append(f"order {kt[:60]}")
            if e.get("calcMode") in (None, "linear", "spline") and k[-1] != 1: errs.append("end")
        for a in e.attrib.values():
            if "url(#" in a and a.split("url(#")[1].split(")")[0] not in ids: errs.append("missing " + a)
        h = e.get("href") or ""
        if h.startswith("#") and h[1:] not in ids: errs.append("missing " + h)
        if h and not h.startswith(("#", "data:image/png")): errs.append("external " + h[:40])
    out = ROOT / f"dist/case-{name}.svg"; out.parent.mkdir(exist_ok=True); out.write_text(svg, encoding="utf-8")
    print(f"{name:11} {len(svg) / 1024:5.0f} KB  {sum(1 for _ in root.iter()):6} nodes  {'OK' if not errs else errs[:3]}"); bad += len(errs)
sys.exit(bool(bad))
