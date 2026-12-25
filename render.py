"""Pour the last year of contributions into the woodcut.

art/*.svg holds the carved print with open slots. This script fills them: the
water he sits on, one tile per day, and the wire that runs into his mark, one
beat per day. Standard library only.

    GITHUB_TOKEN=... python3 render.py OUT_DIR
    python3 render.py OUT_DIR calendar.json
"""
import json
import math
import os
import pathlib
import re
import sys
import urllib.request
import xml.dom.minidom
from datetime import date

USER = 'kariemSeiam'
ART = pathlib.Path(__file__).parent / 'art'
W, H, R = 1536, 1024, 175                   # scene size, moon radius
INK = {
    'night': dict(bg='#0D1117', deep='#0A0E17', line='#F6F1E7', coral='#FF8062', crest='#F6F1E7'),
    'day': dict(bg='#F6F1E7', deep='#F6F1E7', line='#0F101A', coral='#E85A33', crest='#F6F1E7'),
}
ROWS = (670, 712, 755, 800, 848, 898, 950, 1004)         # Sunday to Saturday, then the bottom
CROP = {'wide': (0, W, 53), 'phone': (240, 1056, 26)}   # left edge, width, weeks shown
QUERY = '''query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
weeks{contributionDays{date contributionCount}}}}}}'''


def calendar():
    if len(sys.argv) > 2:
        data = json.load(open(sys.argv[2]))
    else:
        body = json.dumps({'query': QUERY, 'variables': {'u': USER}}).encode()
        req = urllib.request.Request('https://api.github.com/graphql', body, {
            'Authorization': 'bearer ' + os.environ['GITHUB_TOKEN'], 'User-Agent': USER})
        data = json.load(urllib.request.urlopen(req, timeout=30))
    return data['data']['user']['contributionsCollection']['contributionCalendar']['weeks'][-53:]


def surface(x):
    """the top of the water: the same wave, a swell at the sides, calm where he sits"""
    def ease(a, b):
        t = min(1, max(0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)
    lift = 25 - 22.5 * (ease(300, 490) - ease(940, 1130))
    a = 2 * math.pi * x / (math.pi * R)
    return 673.5 - lift * (1 + (1.25 * math.sin(a + 4.1) + .75 * math.sin(math.pi * a + 1.1)) / 2)


def edge(j, x, x0):
    """the upper edge of row j, and the bottom of the sea at 7: sin(x) + sin(pi x), a wave that never repeats"""
    if j == 0:
        return surface(x)
    a = 2 * math.pi * (x - x0) / (math.pi * R)      # one wave is pi times the moon's radius
    return ROWS[j] + (1.9 + 1.05 * j) * (math.sin(a + j * .75) + math.sin(math.pi * a + j * 1.7))


def water(ed, weeks, x0, vw, level):
    c = INK[ed]
    n = len(weeks)
    cw = vw / n

    def yb(j, x):
        return edge(j, x, x0)

    veil = [.93, .66, .38, .14, 0] if ed == 'night' else [.95, .70, .42, .16, 0]
    f = '{:.1f}'.format
    out = []
    for j in range(7):
        row = ''
        for i, week in enumerate(weeks):
            day = next((d for d in week['contributionDays']
                        if (date.fromisoformat(d['date']).weekday() + 1) % 7 == j), None)
            l = level(day['contributionCount']) if day else 0
            xa, xb, rr = x0 + i * cw + 1.1, x0 + (i + 1) * cw - 1.1, 4
            xm = (xa + xb) / 2

            def t(x):
                return yb(j, x) + 1.6

            def u(x):
                return yb(j + 1, x) - 1.6
            ct = 2 * t(xm) - (t(xa) + t(xb)) / 2
            cu = 2 * u(xm) - (u(xa) + u(xb)) / 2
            d = (f'M{f(xa)} {f(t(xa) + rr)}Q{f(xa)} {f(t(xa))} {f(xa + rr)} {f(t(xa + rr))}'
                 f'Q{f(xm)} {f(ct)} {f(xb - rr)} {f(t(xb - rr))}Q{f(xb)} {f(t(xb))} {f(xb)} {f(t(xb) + rr)}'
                 f'V{f(u(xb) - rr)}Q{f(xb)} {f(u(xb))} {f(xb - rr)} {f(u(xb - rr))}'
                 f'Q{f(xm)} {f(cu)} {f(xa + rr)} {f(u(xa + rr))}Q{f(xa)} {f(u(xa))} {f(xa)} {f(u(xa) - rr)}Z')
            delay = f'style="animation-delay:-{((i * .21 + j * .6) % 9):.1f}s"'
            if l:
                row += f'<path d="{d}" fill="{c["coral"]}" opacity="{[0, .10, .20, .33, .50][l] + j * .012 * l:.2f}"/>'
            if veil[l]:
                row += f'<path class="v" {delay} d="{d}" fill="{c["deep"]}" opacity="{veil[l]}"/>'
            if l == 0:
                row += f'<path d="{d}" fill="none" stroke="{c["coral"]}" stroke-opacity=".16"/>'
            if l == 4:                      # the busiest days carry a crest
                y1, y2 = t(xa + rr) + 4.5, t(xb - rr) + 4.5
                m = 2 * (t(xm) + 4.5) - (y1 + y2) / 2
                row += (f'<path class="c" {delay} d="M{f(xa + rr)} {f(y1)}Q{f(xm)} {f(m - 2.1)} {f(xb - rr)} {f(y2)}'
                        f'Q{f(xm)} {f(m + 2.3)} {f(xa + rr)} {f(y1)}Z" fill="{c["crest"]}"/>')
        out.append(row)
    gaps = ''
    for j in range(8):
        up = [(x, yb(j, x) - 1.6) for x in range(int(x0), int(x0 + vw) + 13, 12)]
        dn = [(x, yb(j, x) + 1.6) for x, _ in reversed(up)]
        gaps += 'M' + 'L'.join(f'{x} {y:.1f}' for x, y in up + dn) + 'Z'
    cols = ''.join(f'M{f(x0 + i * cw)} {f(surface(x0 + i * cw))}V{f(yb(7, x0 + i * cw))}' for i in range(1, n))
    return (f'<path d="{gaps}" fill="{c["line"] if ed == "day" else c["bg"]}" opacity="{.8 if ed == "day" else 1}"/>'
            f'<path d="{cols}" stroke="{c["bg"]}" stroke-width="2.2" fill="none"/>' + ''.join(out))


def pulse(ed, days, x, y, px, k):
    """the wire of kariem.dev: a beat for every day, as tall as that day, ending at x where the arm holds the mark"""
    beats = days[-int((x - 6 * k) // px):]
    cap, u = max(4, *beats), px / 8
    d = f'M0 {y:.1f}'
    for i, c in enumerate(beats):
        if c:
            a, b = x - 6 * k - (len(beats) - i) * px, (6 + 22 * math.sqrt(c / cap)) * k
            d += (f'H{a + 1.2 * u:.1f}L{a + 2.5 * u:.1f} {y + 2.6 * k:.1f}L{a + 4 * u:.1f} {y - b:.1f}'
                  f'L{a + 5.5 * u:.1f} {y + 2 * k + b * .22:.1f}L{a + 6.8 * u:.1f} {y:.1f}')
    ink = INK[ed]['line']
    return (f'<linearGradient id="past" gradientUnits="userSpaceOnUse" x1="0" x2="{x:.0f}"><stop stop-color="{ink}" stop-opacity=".2"/>'
            f'<stop offset="1" stop-color="{ink}" stop-opacity=".8"/></linearGradient>'
            f'<path d="{d}H{x + 2:.1f}" fill="none" stroke="url(#past)" stroke-width="{.6 + .9 * k:.2f}" stroke-linejoin="round" stroke-linecap="round"/>')


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    weeks = calendar()
    days = [d['contributionCount'] for w in weeks for d in w['contributionDays']]
    busy = sorted(filter(None, days))
    if len(weeks) < 52 or len(busy) < 4:
        sys.exit(f'calendar looks wrong ({len(weeks)} weeks, {len(busy)} active days): keeping the old plates')
    cuts = [busy[len(busy) * i // 4] for i in (1, 2, 3)]

    def level(n):
        return 0 if n == 0 else 1 + sum(n >= t for t in cuts)

    made = 0
    for art in sorted(ART.glob('*.svg')):
        ed, size = art.stem.removesuffix('-still').split('-')[-2:]
        x0, vw, count = CROP[size]
        shown = weeks[-count:]
        svg = art.read_text()
        assert '@@' in svg, f'{art.name} has no slot: it belongs in plates/'
        if '@@WATER@@' in svg:
            svg = svg.replace('@@WATER@@', water(ed, shown, x0, vw, level))
        svg = svg.replace('@@TOTAL@@', f"{sum(d['contributionCount'] for w in shown for d in w['contributionDays']):,}")
        svg = re.sub(r'@@DAYS ([^@]+)@@', lambda m: pulse(ed, days, *map(float, m.group(1).split())), svg)
        assert '@@' not in svg, art.name
        xml.dom.minidom.parseString(svg)
        (out / art.name).write_text(svg)
        made += 1
    print(f'{len(weeks)} weeks, {sum(days):,} contributions, {made} plates')


if __name__ == '__main__':
    main()
