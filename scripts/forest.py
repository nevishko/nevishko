#!/usr/bin/env python3
"""Draw a year of GitHub activity as a swaying forest: one tree per week,
one cluster of leaves (or pine branch) per active day, coloured by season.

Usage: python3 scripts/forest.py <login> <output-dir> [days.json]
Needs GH_TOKEN, unless a saved days.json ({"total": n, "days": {"2026-01-31": 4}}) is given.
"""
import datetime
import json
import math
import os
import pathlib
import random
import sys
import urllib.request
from html import escape

W, H, GROUND = 1200, 700, 528
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
THEMES = {
    "dark": dict(
        night=1, sky=["#071426", "#12395a", "#3f7f86"], ink="#f4fbf6", soft="#b3d0d0", hot="#ffd66b",
        far=["#1f5563", "#174552", "#103642"], soil=["#0d2c33", "#081f26"], trunk=["#6b4a3a", "#4c3429"], disc="#fdf3d3",
        winter=("#1d6b6a", "#6cc7b4"), spring=("#b8507f", "#ffb3cf"), summer=("#23804f", "#8fe07a"), autumn=("#b8432c", "#ffb347"),
        snow="#eaf7ff", fox="#f07a3c", bird="#cfe6e6"),
}


def fetch(login):
    query = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": login}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"], "User-Agent": "forest-profile"})
    with urllib.request.urlopen(req, timeout=30) as r:
        result = json.load(r)
    if result.get("errors") or not (result.get("data") or {}).get("user"):
        raise SystemExit(f"Could not read contributions: {result.get('errors')}")
    cal = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], {
        d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}


def mix(a, b, t):
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(f"{max(0, min(255, round(x + (y - x) * t))):02x}" for x, y in zip(a, b))


def season(month):
    return ("winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer",
            "autumn", "autumn", "autumn", "winter")[month - 1]


def ground_at(x):
    return GROUND + 5 * math.sin(x / 130) + 3 * math.sin(x / 47)


def leafy(x, y, r, color, rnd):
    """A crown of leaves: a ring of uneven round lobes."""
    turn, n = rnd.random() * math.tau, 8
    pts = []
    for i in range(n):
        q = r * rnd.uniform(.76, .94)
        pts.append((x + q * math.cos(turn + i * math.tau / n), y + q * math.sin(turn + i * math.tau / n)))
    arc = r * .38
    path = "".join(f"A{arc:.1f} {arc:.1f} 0 0 1 {a:.1f} {b:.1f}" for a, b in pts[1:] + pts[:1])
    return f'<path d="M{pts[0][0]:.1f} {pts[0][1]:.1f}{path}z" fill="{color}"/>'


def tree(x, week, size, top, best, c, rnd):
    """size is 0..1 for the week's total; every active day adds one piece of foliage."""
    kind = season(datetime.date.fromisoformat(week[len(week) // 2][0]).month)
    low, high = c[kind]
    base, busy = ground_at(x) + 6, [(d, n) for d, n in week if n]
    if not busy:  # a quiet week is a seedling
        return (f'<path d="M{x:.1f} {base:.1f}v-15m0 5q-8 -1 -9 -8q8 0 9 8m0 -3q8 -1 9 -8q-8 0 -9 8" '
                f'stroke="{low}" stroke-width="1.6" fill="{high}"/>')
    h = 46 + 262 * size
    tip = base - h
    out = [f'<path d="M{x - 1.5 - 3 * size:.1f} {base:.1f}L{x - .8:.1f} {tip + 8:.1f}h1.600L{x + 1.5 + 3 * size:.1f} {base:.1f}z" '
           f'fill="{c["trunk"][0]}"/>']
    glow = ""
    m = len(busy)
    if kind == "winter":
        step = h * .8 / (m + .6)
        for i, (day, n) in enumerate(busy):
            k = math.sqrt(n / top)
            q = (11 + 12 * k + 7 * size) * (1 - .55 * i / m)
            y = base - h * .16 - i * step
            peak = y - step * 1.6
            leaf = "#ffcf3f" if day == best else mix(low, high, .1 + .8 * k)
            out.append(f'<path d="M{x - q:.1f} {y:.1f}Q{x:.1f} {y + 7:.1f} {x + q:.1f} {y:.1f}L{x:.1f} {peak:.1f}z" fill="{leaf}"/>'
                       f'<path d="M{x:.1f} {y + 3.5:.1f}Q{x + q * .55:.1f} {y + 3:.1f} {x + q:.1f} {y:.1f}L{x:.1f} {peak:.1f}z" fill="#04202a" opacity=".22"/>'
                       f'<path d="M{x - q * .42:.1f} {y - step * .93:.1f}L{x:.1f} {peak:.1f}L{x + q * .42:.1f} {y - step * .93:.1f}'
                       f'Q{x + q * .2:.1f} {y - step * .7:.1f} {x:.1f} {y - step * .9:.1f}Q{x - q * .2:.1f} {y - step * .65:.1f} {x - q * .42:.1f} {y - step * .93:.1f}z" '
                       f'fill="{c["snow"]}" opacity=".9"/>')
            if day == best:
                glow = f'<circle class="a" cx="{x:.1f}" cy="{y - step / 2:.1f}" r="44" fill="url(#glow)"/>'
    else:
        blobs = []
        for i, (day, n) in enumerate(busy):
            k = math.sqrt(n / top)
            r = 8.5 + 11 * k + 4 * size
            v = (i + 1) / m
            y = tip + r * .8 + (1 - v) * h * .62
            side = 0 if i == m - 1 else (-1 if i % 2 else 1) * (r * .55 + 2)
            blobs.append((x + side, y, r, k, day))
            if side:
                out.append(f'<path d="M{x:.1f} {y + r * 1.1:.1f}L{x + side:.1f} {y:.1f}" stroke="{c["trunk"][1]}" stroke-width="2"/>')
        for i, (bx, y, r, k, day) in enumerate(blobs):
            leaf = "#ffcf3f" if day == best else mix(low, high, .12 + .8 * k)
            if day == best:
                glow = f'<circle class="a" cx="{bx:.1f}" cy="{y:.1f}" r="58" fill="url(#glow)"/>'
            shade, lit = mix(leaf, "#0a2230", .26), mix(leaf, "#fff6d8", .3)
            flecks = "".join(
                f'<path d="M{bx + dx * r:.1f} {y + dy * r:.1f}q{r * .16:.1f} {-r * .2:.1f} {r * .34:.1f} 0q{-r * .16:.1f} {r * .2:.1f} {-r * .34:.1f} 0z" fill="{lit}"/>'
                for dx, dy in ((-.55, -.3), (-.1, -.62), (.12, -.08), (-.42, .22)))
            out.append(
                f'<g class="l" style="animation-delay:-{rnd.random() * 4:.1f}s">{leafy(bx, y, r * 1.12, shade, rnd)}'
                f'{leafy(bx - r * .12, y - r * .16, r * .88, leaf, rnd)}{flecks}</g>')
    return glow + "".join(out)


def falling(xs, c, rnd):
    """Snow in winter, petals in spring, leaves in autumn, each over its own trees."""
    out = []
    for x, kind in xs:
        if kind == "summer" or rnd.random() < .25:
            continue
        t, y = rnd.uniform(7, 13), rnd.uniform(250, 420)
        style = f'style="animation-duration:{t:.1f}s;animation-delay:-{rnd.random() * t:.1f}s"'
        px = x + rnd.uniform(-14, 14)
        if kind == "winter":
            out.append(f'<circle class="n" {style} cx="{px:.0f}" cy="{y:.0f}" r="{rnd.uniform(1.4, 2.6):.1f}" fill="{c["snow"]}"/>')
        else:
            out.append(f'<path class="n" {style} d="M{px:.0f} {y:.0f}q5 -6 10 0q-5 6 -10 0z" fill="{mix(*c[kind], rnd.uniform(.4, 1))}"/>')
    return "".join(out)


def fox(c):
    dark = "#9c5232" if c["night"] else "#3a2420"
    legs = "".join(f'<path class="g{i % 2}" style="transform-origin:{x}px -13px" d="M{x - 2} -14h4.500l-1 14h-3z" fill="{dark}"/>'
                   for i, x in enumerate((-14, -9, 11, 16)))
    return (
        f'<g class="p"><g transform="translate(0 {GROUND + 17})"><g class="h">{legs}'
        f'<path class="t" d="M-17 -20C-30 -32 -46 -30 -54 -18C-44 -10 -28 -10 -16 -14z" fill="{c["fox"]}"/>'
        '<path class="t" d="M-54 -18C-51 -23 -47 -26 -43 -27C-42 -22 -43 -16 -46 -13.500C-49 -14.500 -52 -16 -54 -18z" fill="#fff"/>'
        f'<path d="M-19 -17C-18 -26 -6 -25 4 -25C12 -25 19 -26 21 -19C21 -11 12 -10 2 -10C-8 -10 -19 -9 -19 -17z" fill="{c["fox"]}"/>'
        f'<path d="M14 -22L18 -34L19 -43L25 -36L31 -42L32 -33L43 -25C36 -20 26 -18 18 -18z" fill="{c["fox"]}"/>'
        f'<path d="M43 -25C36 -20 28 -18.500 20 -18.500C26 -22 32 -25 36 -28z" fill="#fff"/><circle cx="29" cy="-30" r="1.5" fill="#23130f"/><circle cx="42.500" cy="-25" r="1.8" fill="#23130f"/></g></g></g>')


def hills(y, amp, seed, color, rnd):
    """A distant line of pines."""
    pts, x = [], -10
    while x < W + 20:
        g = y + math.sin(x / 150 + seed) * amp
        w, h = rnd.uniform(8, 14), rnd.uniform(22, 54)
        pts.append(f"L{x:.0f} {g:.0f}L{x + w:.0f} {g - h:.0f}L{x + 2 * w:.0f} {g:.0f}")
        x += w * 1.7
    return f'<path d="M-10 {H}{"".join(pts)}V{H}z" fill="{color}"/>'


def draw(login, total, counts, c):
    rnd = random.Random(4)
    days = sorted(counts.items())
    offset = (datetime.date.fromisoformat(days[0][0]).weekday() + 1) % 7
    weeks = {}
    for i, day in enumerate(days):
        weeks.setdefault((i + offset) // 7, []).append(day)
    weeks = [weeks[k] for k in sorted(weeks)]
    sums = [sum(n for _, n in w) for w in weeks]
    most, top = max(1, max(sums)), max(1, max(counts.values()))
    best = max(days, key=lambda d: (d[1], d[0]))[0] if any(counts.values()) else None
    active = sum(n > 0 for n in counts.values())
    at = lambda i: 44 + i * 1112 / (len(weeks) - 1)

    order = sorted(range(len(weeks)), key=lambda i: -sums[i])  # tall trees stand behind
    forest = "".join(
        f'<g class="s" style="transform-origin:{at(i):.0f}px {GROUND}px;animation-delay:-{i * .21 % 6.5:.2f}s">'
        f'{tree(at(i), weeks[i], math.sqrt(sums[i] / most), top, best, c, rnd)}</g>' for i in order)
    kinds = [(at(i), season(datetime.date.fromisoformat(w[len(w) // 2][0]).month)) for i, w in enumerate(weeks)]

    labels, last = "", -99
    for i, w in enumerate(weeks):
        for d, _ in w:
            if d.endswith("-01") and at(i) - last > 44:
                last = at(i)
                labels += (f'<text x="{last:.0f}" y="{GROUND + 48}" font-size="19" font-weight="600" text-anchor="middle" '
                           f'fill="{"#b3d0d0" if c["night"] else "#1f4a35"}">{datetime.date.fromisoformat(d):%b}</text>')

    if c["night"]:
        air = "".join(
            f'<circle class="w" style="animation-delay:-{rnd.random() * 5:.1f}s" cx="{rnd.uniform(0, W):.0f}" cy="{rnd.uniform(0, 300):.0f}" '
            f'r="{rnd.uniform(.6, 1.7):.1f}" fill="#fff" opacity="{rnd.uniform(.35, .95):.2f}"/>' for _ in range(100))
        air += (f'<circle cx="690" cy="236" r="150" fill="url(#moon)"/><circle cx="690" cy="236" r="46" fill="{c["disc"]}"/>'
                '<path class="m" d="M0 0L-90 -34" stroke="#fff" stroke-width="2" stroke-linecap="round"/>')
        flies = "".join(
            f'<circle class="y" style="animation-duration:{rnd.uniform(5, 10):.1f}s;animation-delay:-{rnd.random() * 10:.1f}s" '
            f'cx="{rnd.uniform(20, 1180):.0f}" cy="{rnd.uniform(400, 545):.0f}" r="2.3" fill="#ffe98a"/>' for _ in range(34))
    else:
        cloud = lambda x, y, k: (f'<g class="k"><path transform="translate({x} {y}) scale({k})" fill="#fff" opacity=".8" '
                                 'd="M0 30a17 17 0 0 1 12-29a30 30 0 0 1 56-9a24 24 0 0 1 39 12a14 14 0 0 1 3 26z"/></g>')
        air = (f'<circle cx="690" cy="236" r="150" fill="url(#moon)"/><circle cx="690" cy="236" r="46" fill="{c["disc"]}"/>'
               + cloud(500, 190, .8) + cloud(790, 66, 1.1) + cloud(120, 215, .9))
        flies = ""
    birds = "".join(
        f'<path class="q" style="transform-origin:{x}px {y}px;animation-delay:-{i * .3:.1f}s" d="M{x - 11} {y - 5}Q{x - 4} {y - 8} {x} {y}Q{x + 4} {y - 8} {x + 11} {y - 5}" '
        f'fill="none" stroke="{c["bird"]}" stroke-width="2.4" stroke-linecap="round"/>'
        for i, (x, y) in enumerate(((0, 190), (30, 176), (34, 204), (62, 164), (68, 214))))
    land = lambda dy: "".join(f"L{x} {ground_at(x) + dy:.1f}" for x in range(0, W + 1, 20))

    day = datetime.date.fromisoformat(best) if best else None
    stats = ((f"{total:,}", "contributions in the last year"), (f"{active:,}", "active days"),
             (f"{counts[best] if best else 0:,}", f"on the best day, {day.day} {day:%b}" if day else "on the best day"))
    dim = c["soft"] if c["night"] else "#27503c"
    foot = "".join(
        f'<text x="{x}" y="648" font-size="54" font-weight="750" letter-spacing="-1.5" fill="{c["hot"] if i == 2 else c["ink"]}">{a}</text>'
        f'<text x="{x + 2}" y="678" font-size="22" fill="{dim}">{b}</text>' for i, (x, (a, b)) in enumerate(zip((50, 530, 830), stats)))
    name, sky = escape(login), c["sky"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">{name}: a year of GitHub activity as a forest, one tree per week. {total:,} contributions, {active} active days.</title>
<defs>
<linearGradient id="sky" x2="0" y2="1"><stop stop-color="{sky[0]}"/><stop offset=".5" stop-color="{sky[1]}"/><stop offset="1" stop-color="{sky[2]}"/></linearGradient>
<linearGradient id="soil" x2="0" y2="1"><stop stop-color="{c['soil'][0]}"/><stop offset=".5" stop-color="{c['soil'][1]}"/></linearGradient>
<radialGradient id="moon"><stop stop-color="{c['disc']}" stop-opacity=".55"/><stop offset="1" stop-color="{c['disc']}" stop-opacity="0"/></radialGradient>
<radialGradient id="glow"><stop stop-color="#ffe27a" stop-opacity=".95"/><stop offset="1" stop-color="#ffe27a" stop-opacity="0"/></radialGradient>
<clipPath id="clip"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>
<style>
text{{font-family:{FONT}}}
.s{{animation:s 6.5s ease-in-out infinite}}@keyframes s{{0%,100%{{transform:skewX(-2.6deg)}}50%{{transform:skewX(2.6deg)}}}}
.l{{animation:l 4s ease-in-out infinite}}@keyframes l{{50%{{transform:translate(2px,-2.5px)}}}}
.w{{animation:w 5s ease-in-out infinite}}@keyframes w{{50%{{opacity:.2}}}}
.a{{animation:a 4s ease-in-out infinite}}@keyframes a{{50%{{opacity:.45}}}}
.n{{animation:n 10s linear infinite}}@keyframes n{{0%{{opacity:0;transform:none}}12%{{opacity:.95}}50%{{transform:translate(20px,85px)}}85%{{opacity:.9}}100%{{opacity:0;transform:translate(-6px,190px)}}}}
.y{{animation:y 8s ease-in-out infinite}}@keyframes y{{0%,100%{{opacity:.1;transform:none}}30%{{opacity:1}}50%{{opacity:.3;transform:translate(22px,-26px)}}75%{{opacity:1}}}}
.k{{animation:k 70s ease-in-out infinite alternate}}@keyframes k{{to{{transform:translateX(130px)}}}}
.v{{transform:translateX(900px);animation:v 48s linear -32s infinite}}@keyframes v{{from{{transform:translateX(-120px)}}to{{transform:translateX(1320px)}}}}
.q{{animation:q 1s ease-in-out infinite}}@keyframes q{{50%{{transform:scaleY(.2)}}}}
.p{{transform:translateX(600px);animation:p 34s linear -16s infinite}}@keyframes p{{from{{transform:translateX(-80px)}}to{{transform:translateX(1280px)}}}}
.h{{animation:h .5s ease-in-out infinite}}@keyframes h{{50%{{transform:translateY(-2.5px)}}}}
.g0{{animation:g .5s ease-in-out infinite alternate}}.g1{{animation:g .5s ease-in-out infinite alternate-reverse}}@keyframes g{{from{{transform:rotate(-24deg)}}to{{transform:rotate(24deg)}}}}
.t{{transform-origin:-17px -16px;animation:t 1.4s ease-in-out infinite}}@keyframes t{{50%{{transform:rotate(9deg)}}}}
.m{{opacity:0;animation:m 13s linear infinite}}@keyframes m{{0%,88%{{opacity:0;transform:translate(740px,20px)}}90%{{opacity:.9}}95%,100%{{opacity:0;transform:translate(1160px,180px)}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<g clip-path="url(#clip)"><rect width="{W}" height="{H}" fill="url(#sky)"/>{air}
{hills(405, 26, 1, c['far'][0], rnd)}{hills(455, 20, 3, c['far'][1], rnd)}{hills(505, 12, 5, c['far'][2], rnd)}<g class="v">{birds}</g>
{forest}<path d="M0 {H}{land(0)}V{H}z" fill="url(#soil)"/>{falling(kinds * 2, c, rnd)}{flies}{fox(c)}{labels}
<text x="48" y="100" font-size="80" font-weight="750" letter-spacing="-2.5" fill="{c['ink']}">{name}</text>
<text x="52" y="142" font-size="27" fill="{c['soft']}">One tree per week. Busier weeks grow taller.</text>{foot}
</g></svg>
"""


if __name__ == "__main__":
    login, out = sys.argv[1], pathlib.Path(sys.argv[2])
    if len(sys.argv) > 3:
        saved = json.loads(pathlib.Path(sys.argv[3]).read_text())
        total, counts = saved["total"], saved["days"]
    else:
        total, counts = fetch(login)
    out.mkdir(parents=True, exist_ok=True)
    for name, colors in THEMES.items():
        (out / f"forest-{name}.svg").write_text(draw(login, total, counts, colors), encoding="utf-8")
