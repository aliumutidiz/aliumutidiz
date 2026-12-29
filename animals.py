"""Constellations. Points in a box about 150x55; `skin` outlines the faint body, `bright` are the lead stars."""


def _parse(points, lines, skin, bright):
    p = {}
    for item in points.split():
        k, v = item.split(":"); x, y = v.split(","); p[k] = (float(x), float(y))
    return dict(points=p, lines=[c.split() for c in lines.split("|")], skin=skin.split(), bright=set(bright.split()))


ANIMALS = {
    "fox": _parse(
        "nose:150,25 brow:135,15 ear1:131,3 dip:126,12 ear2:119,4 nape:113,17 back:88,20 rump:60,17 t1:43,9 t2:22,5 tip:2,14 t3:18,21 t4:42,24 hip:62,31 "
        "knee:47,38 hock:33,40 paw1:20,50 belly:86,33 chest:110,34 elbow:128,41 paw2:149,42 knee2:116,45 paw3:133,54 jaw:136,28 throat:122,26 hock2:60,45 paw4:48,55",
        "nose brow ear1 dip ear2 nape back rump t1 t2 tip t3 t4 rump|t4 hip knee hock paw1|hip belly chest elbow paw2|chest knee2 paw3|chest throat jaw nose|nape throat|hip hock2 paw4",
        "nose brow ear1 dip ear2 nape back rump t1 t2 tip t3 t4 hip belly chest throat jaw", "nose ear1 ear2 tip chest hip paw2 paw1"),
    "whale": _parse(
        "nose:142,30 head:131,18 b1:107,10 b2:80,11 fin:56,17 stock:32,23 join:18,20 f1:3,3 notch:9,15 f2:0,29 s2:34,31 v1:62,41 v2:94,46 v3:122,43 eye:122,29 tipf:82,57 a2:88,44 "
        "spout:112,1 sp2:120,-3",
        "nose head b1 b2 fin stock join f1 notch f2 join|s2 stock|join s2 v1 a2 v2 v3 nose|v2 tipf a2",
        "nose head b1 b2 fin stock join f1 notch f2 join s2 v1 a2 v2 v3", "nose f1 f2 eye b1 tipf"),
    "deer": _parse(
        "nose:92,24 brow:80,16 ear:69,14 a0:76,13 a1:70,4 a2:60,-1 a3:74,-3 b0:81,14 b1:86,5 b2:96,1 b3:84,-3 nape:67,23 wither:56,29 back:34,28 rump:14,29 tail:7,35 "
        "belly1:22,39 belly2:46,40 chest:62,36 throat:77,27 h1:12,43 h2:16,49 hoof1:12,57 h3:25,48 hoof2:24,57 k1:62,47 hoof3:64,57 k2:49,48 hoof4:47,57",
        "nose brow a0 a1 a2|a1 a3|brow b0 b1 b2|b1 b3|a0 ear nape wither back rump tail belly1 belly2 chest throat nose|rump h1 h2 hoof1|belly1 h3 hoof2|chest k1 hoof3|belly2 k2 hoof4",
        "nose brow a0 ear nape wither back rump tail belly1 belly2 chest throat", "nose a2 a3 b2 b3 rump chest hoof1 hoof3"),
    "owl": _parse(
        "crown:75,9 earl:66,2 earr:84,2 eyel:69,14 eyer:81,14 beak:75,21 shl:59,19 shr:91,19 l1:39,8 l2:17,5 l3:0,15 l4:13,25 l5:29,31 l6:46,34 bl:62,39 "
        "r1:111,8 r2:133,5 r3:150,15 r4:137,25 r5:121,31 r6:104,34 br:88,39 tl:67,52 t:75,57 tr:83,52",
        "earl crown earr shr r1 r2 r3 r4 r5 r6 br tr t tl bl l6 l5 l4 l3 l2 l1 shl earl|eyel beak eyer|bl t br",
        "earl crown earr shr r1 r2 r3 r4 r5 r6 br tr t tl bl l6 l5 l4 l3 l2 l1 shl", "eyel eyer l3 r3 t earl earr"),
    "bear": _parse(
        "nose:108,29 brow:97,18 ear:90,10 nape:81,16 hump:66,8 back:42,11 rump:18,14 tail:7,25 thigh:11,38 p1:5,52 p1b:17,53 in1:26,39 p2:36,53 belly:49,41 chest:70,39 p3:64,53 p3b:75,54 "
        "sh:80,36 kn:92,44 p4:100,53 jaw:102,34 throat:91,32",
        "nose brow ear nape hump back rump tail thigh p1 p1b in1 belly chest p3 p3b sh throat jaw nose|in1 p2|sh kn p4",
        "nose brow ear nape hump back rump tail thigh p1 p1b in1 belly chest p3 p3b sh throat jaw", "nose ear hump rump p1 p3b p4"),
    "rabbit": _parse(
        "nose:70,31 brow:61,22 e1:55,19 tip1:50,-3 e2:47,17 tip2:33,2 e3:42,20 back1:28,25 back2:13,34 rump:5,45 tail:-4,43 foot:12,56 toe:34,57 knee:28,43 belly:43,47 paw:62,57 pawb:52,56 chest:59,42 throat:62,35",
        "nose brow e1 tip1 e2 tip2 e3 back1 back2 rump foot toe belly pawb paw chest throat nose|rump tail|toe knee foot",
        "nose brow e1 tip1 e2 tip2 e3 back1 back2 rump foot toe belly pawb paw chest throat", "nose tip1 tip2 tail toe paw"),
    "wolf": _parse(
        "nose:80,-3 brow:66,4 ear:53,2 earb:54,11 nape:46,16 back:33,27 rump:20,40 t1:9,47 t2:-6,45 t3:-18,37 t4:-3,53 seat:20,56 hp:46,57 knee:36,43 belly:49,45 p1:57,57 p2:67,57 chest:66,31 throat:65,18 jaw:75,6",
        "nose brow ear earb nape back rump t1 t2 t3 t4 seat hp knee belly p1 p2 chest throat jaw nose|knee seat",
        "nose brow ear earb nape back rump t1 t2 t3 t4 seat hp knee belly p1 p2 chest throat jaw", "nose ear t3 hp p2 chest"),
}


def placed(name, cx=208, top=33, scale=.95):
    """Scaled, centred and snapped to whole pixels."""
    a = ANIMALS[name]; xs = [p[0] for p in a["points"].values()]; mid = (min(xs) + max(xs)) / 2
    return dict(a, points={k: (round(cx + (x - mid) * scale), round(top + y * scale)) for k, (x, y) in a["points"].items()})
