"""The record on the arm: one sucker for every line octopus has written about itself. Standard library only."""
import json
import math
import urllib.request

URL = 'https://octopus.kariem.dev/record.json'
KEEP = 260                                       # the newest lines, as many as two rings hold at a size the eye can rest on


def fetch(snapshot):
    """the public record as [day, wrong] pairs, or the copy kept beside the art when the site is away"""
    try:
        req = urllib.request.Request(URL, headers={'User-Agent': 'kariemSeiam-profile'})
        raw = json.load(urllib.request.urlopen(req, timeout=20))['lines']
        rows = [(str(r['day']), bool(r['wrong'])) for r in raw]
        if len(rows) >= 400:
            return rows[-KEEP:]
        print('record looks short, using the copy')
    except Exception as e:
        print('record not reached, using the copy:', e)
    return [tuple(r) for r in json.loads(snapshot.read_text())][-KEEP:]


def carve(line, rows, ivory, key, coral):
    """line: samples [s, x, y, nx, ny, h, t]; t goes 0 to 1 as one row of suckers opens into two"""
    S = [p[0] for p in line]

    def at(s):
        lo, hi = 0, len(S) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if S[m] <= s else (lo, m)
        f = min(1, max(0, (s - S[lo]) / (S[hi] - S[lo])))
        return [a + (b - a) * f for a, b in zip(line[lo], line[hi])]

    def lay(sp):
        s, out = line[0][0] + .5 * line[0][5], []
        for _ in rows:
            p = at(s)
            out.append(p)
            s += (.95 + (sp - .95) * p[6]) * p[5]
        return out, s
    top = max(p[5] for p in line[len(line) // 2:])
    end = next(p[0] for p in reversed(line) if p[5] > .42 * top)          # the bare tip is left for tomorrow
    lo, hi = .08, 1.2
    for _ in range(40):                          # the spacing that ends today just short of the tip
        sp = (lo + hi) / 2
        lo, hi = (sp, hi) if lay(sp)[1] < end else (lo, sp)
    f = '{:.1f}'.format

    def oval(x, y, a, b, deg):
        r = math.radians(deg)
        dx, dy = a * math.cos(r), a * math.sin(r)
        e = f'{a:.2f} {b:.2f} {deg:.0f} 1 '
        return f'M{f(x - dx)} {f(y - dy)}A{e}0 {f(x + dx)} {f(y + dy)}A{e}0 {f(x - dx)} {f(y - dy)}Z'
    last, cups, now, holes = rows[-1][0], '', '', ''
    for i, ((day, wrong), (_, x, y, nx, ny, h, t)) in enumerate(zip(rows, lay(lo)[0])):
        u = .693 + (.575 - .693) * t + (.205 if i % 2 else -.205) * t
        a = (.41 + (min(.30, .80 * lo) - .41) * t) * h
        b = (.205 + (min(.205, .74 * lo) - .205) * t) * h
        w = 1 + .05 * math.sin(i * 2.4) + .03 * math.sin(i * 5.1)          # cut by hand, not stamped
        a, b = a * w, b * (2 - w)
        deg = math.degrees(math.atan2(nx, -ny)) + 4 * math.sin(i * 3.7)
        x, y = x + nx * u * h, y + ny * u * h
        o = oval(x, y, a, b, deg)
        if day == last:
            now += o
        else:
            cups += o
        ia, ib = (.74, .74) if wrong else (.43 + .0 * t, .19 + .24 * t)
        holes += oval(x, y, max(.3, a * ia), max(.25, b * ib), deg + 5)
    return (f'<path fill="{ivory}" d="{cups}"/><path class="now" fill="{coral}" d="{now}"/>'
            f'<path fill="{key}" d="{holes}"/>')
