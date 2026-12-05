"""Allerte meteo della Protezione Civile per il Taccuino di Montagna (nessuna chiave, solo Python).

Legge l'ultimo Bollettino di criticità nazionale/allerta pubblicato come dati aperti (CC BY 4.0) su
https://github.com/pcm-dpc/DPC-Bollettini-Criticita-Idrogeologica-Idraulica e scrive montagna/dati/allerte.json:
le 150 e più zone di allerta con i confini semplificati (per stare leggeri sul telefono) e i livelli per oggi e domani.

Uso:
  python tools/montagna_allerte.py                 # scarica da GitHub l'ultimo bollettino
  python tools/montagna_allerte.py OGGI.json DOMANI.json   # usa due file già scaricati (prove)
"""
import json, os, re, subprocess, sys, tempfile, datetime

REPO = 'https://github.com/pcm-dpc/DPC-Bollettini-Criticita-Idrogeologica-Idraulica'
OUT = os.path.join(os.path.dirname(__file__), '..', 'montagna', 'dati', 'allerte.json')
TOL = 0.004          # gradi: circa 400 m, basta per capire in che zona sei
LIV = {'GIALLA': 1, 'ARANCIONE': 2, 'ROSSA': 3}
CAMPI = ['Rappresentata nella mappa', 'Per rischio idrogeologico', 'Per rischio idraulico', 'Per rischio temporali']


def livello(testo):
    m = re.search(r'ALLERTA\s+(GIALLA|ARANCIONE|ROSSA)', (testo or '').upper())
    return LIV[m.group(1)] if m else 0


def semplifica(pts):
    """Douglas-Peucker iterativo su un anello [[lon, lat], ...]."""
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
    out = [p for p, k in zip(pts, keep) if k]
    return out if len(out) >= 4 else pts[:1] + pts[len(pts) // 3:len(pts) // 3 + 1] + pts[2 * len(pts) // 3:2 * len(pts) // 3 + 1] + pts[-1:]


def anelli(geom):
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    out = []
    for poly in polys:
        for ring in poly:
            r = semplifica(ring)
            # [lat, lon] arrotondati: è l'ordine che usa la mappa dell'app
            out.append([[round(p[1], 3), round(p[0], 3)] for p in r])
    return out


def scarica():
    tmp = tempfile.mkdtemp()
    d = os.path.join(tmp, 'dpc')
    subprocess.run(['git', 'clone', '-q', '--depth', '1', '--filter=blob:none', '--sparse', REPO, d], check=True)
    nomi = subprocess.run(['git', '-C', d, 'ls-tree', '--name-only', 'HEAD:files/geojson'], check=True, capture_output=True, text=True).stdout.split()
    oggi = sorted(n for n in nomi if re.match(r'^\d{8}_\d{4}_today\.json$', n))[-1]
    domani = oggi.replace('_today', '_tomorrow')
    subprocess.run(['git', '-C', d, 'sparse-checkout', 'set', '--no-cone', '/files/geojson/' + oggi, '/files/geojson/' + domani], check=True)
    base = os.path.join(d, 'files', 'geojson')
    return os.path.join(base, oggi), os.path.join(base, domani)


def main():
    if len(sys.argv) == 3:
        f_oggi, f_domani = sys.argv[1], sys.argv[2]
    else:
        f_oggi, f_domani = scarica()
    m = re.search(r'(\d{8})_(\d{4})_today', os.path.basename(f_oggi))
    giorno = datetime.datetime.strptime(m.group(1), '%Y%m%d').date()
    emesso = '%sT%s:%s' % (giorno.isoformat(), m.group(2)[:2], m.group(2)[2:])
    a = json.load(open(f_oggi, encoding='utf-8'))['features']
    b = {f['properties']['Nome zona']: f['properties'] for f in json.load(open(f_domani, encoding='utf-8'))['features']} if os.path.exists(f_domani) else {}
    zone = []
    for f in a:
        p = f['properties']
        q = b.get(p['Nome zona'], {})
        zone.append({'n': p['Nome zona'], 'a': [livello(p.get(c)) for c in CAMPI], 'b': [livello(q.get(c)) for c in CAMPI] if q else None,
                     'g': anelli(f['geometry'])})
    out = {'fonte': 'Dipartimento della Protezione Civile, Bollettino di criticità nazionale/allerta (CC BY 4.0)',
           'emesso': emesso, 'oggi': giorno.isoformat(), 'domani': (giorno + datetime.timedelta(days=1)).isoformat(),
           'campi': ['mappa', 'idrogeologico', 'idraulico', 'temporali'], 'zone': zone}
    txt = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    vecchio = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    if txt != vecchio:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        open(OUT, 'w', encoding='utf-8').write(txt)
    vert = sum(len(r) for z in zone for r in z['g'])
    attive = sum(1 for z in zone if max(z['a']) or (z['b'] and max(z['b'])))
    print('Bollettino del %s: %d zone, %d con allerta, %d vertici, %d KB' % (emesso, len(zone), attive, vert, len(txt) // 1024))


if __name__ == '__main__':
    main()
