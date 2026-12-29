#!/usr/bin/env python3
"""Confini delle regioni italiane per My weather Pro (senza chiavi).

Scarica i confini ufficiali dal repository pubblico openpolis/geojson-italy, li semplifica (circa 100 m) e scrive
montagna/dati/regioni.json. L'app lo usa per scrivere la regione giusta su ogni luogo, anche quelli trovati con la ricerca.
Si lancia a mano, di rado: i confini non cambiano.   python tools/montagna_regioni.py
Importabile: regioni_di(lat, lon, dati) restituisce i nomi delle regioni (la prima è quella del punto; se il punto è
a meno di circa 1 km da un confine, aggiunge anche la regione vicina)."""
import json, os, sys, urllib.request

URL = 'https://raw.githubusercontent.com/openpolis/geojson-italy/master/geojson/limits_IT_regions.geojson'
USCITA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'montagna', 'dati', 'regioni.json')
TOL = 0.0012
NOMI = {"Valle d'Aosta/Vallée d'Aoste": "Valle d'Aosta", 'Trentino-Alto Adige/Südtirol': 'Trentino-Alto Adige',
        'Friuli-Venezia Giulia': 'Friuli Venezia Giulia'}


def semplifica(pts):
    if len(pts) < 5:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]; bx, by = pts[b]
        dx, dy = bx - ax, by - ay
        n2 = dx * dx + dy * dy
        best, idx = 0.0, -1
        for i in range(a + 1, b):
            px, py = pts[i]
            if n2 == 0:
                d = (px - ax) ** 2 + (py - ay) ** 2
            else:
                t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / n2))
                d = (px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2
            if d > best:
                best, idx = d, i
        if best > TOL * TOL and idx > 0:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def piatto(ring):
    r = semplifica([(x, y) for x, y in ring])
    if len(r) < 4:
        return None
    out = []
    for x, y in r:
        out += [round(x * 1000), round(y * 1000)]
    return out


def costruisci():
    with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'my-weather-pro'}), timeout=120) as r:
        g = json.loads(r.read().decode('utf-8'))
    nomi, poli = [], []
    for f in g['features']:
        n = f['properties']['reg_name']; n = NOMI.get(n, n)
        if n not in nomi:
            nomi.append(n)
        i = nomi.index(n)
        geo = f['geometry']
        for poly in (geo['coordinates'] if geo['type'] == 'MultiPolygon' else [geo['coordinates']]):
            o = piatto(poly[0])
            if not o:
                continue
            xs, ys = o[0::2], o[1::2]
            poli.append({'r': i, 'b': [min(xs), min(ys), max(xs), max(ys)], 'o': o, 'h': [h for h in (piatto(x) for x in poly[1:]) if h]})
    return {'n': nomi, 'p': poli, 'u': 1000}


def dentro(x, y, a):
    c = False
    n = len(a) // 2
    j = n - 1
    for i in range(n):
        xi, yi, xj, yj = a[2 * i], a[2 * i + 1], a[2 * j], a[2 * j + 1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def una(lat, lon, d):
    x, y = lon * 1000, lat * 1000
    for p in d['p']:
        b = p['b']
        if x < b[0] or x > b[2] or y < b[1] or y > b[3]:
            continue
        if dentro(x, y, p['o']) and not any(dentro(x, y, h) for h in p['h']):
            return d['n'][p['r']]
    return None


def regioni_di(lat, lon, d, vicino=0.009):
    c = una(lat, lon, d)
    out = [c] if c else []
    for dy, dx in ((vicino, 0), (-vicino, 0), (0, vicino * 1.3), (0, -vicino * 1.3)):
        r = una(lat + dy, lon + dx, d)
        if r and r not in out:
            out.append(r)
    return out


if __name__ == '__main__':
    d = costruisci()
    os.makedirs(os.path.dirname(USCITA), exist_ok=True)
    with open(USCITA, 'w') as f:
        json.dump(d, f, separators=(',', ':'))
    print(f"{len(d['n'])} regioni, {len(d['p'])} poligoni, {os.path.getsize(USCITA) // 1024} KB")
