"""Controllo settimanale del Taccuino di Montagna (nessuna chiave, solo Python).

1. Vette: cerca il punto più alto del terreno (modello digitale a 90 m di Open-Meteo) in un quadrato di circa
   800 m attorno alle coordinate. Se lì la quota coincide con quella della vetta (entro 80 m), sposta il segnaposto
   sulla cima vera. Se no, la segnala nel rapporto senza toccarla.
2. Rifugi, valichi e laghi con quota: segnala se la quota del terreno è molto diversa da quella scritta.
3. Servizi: controlla che Open-Meteo dia ancora tutte le variabili e i modelli usati dall'app, e che ricerca, radar,
   sentieri e rilievo rispondano.
4. Webcam: controlla che le pagine delle webcam dei luoghi rispondano ancora.
5. Previsioni d'insieme: trova i nomi dei modelli accettati e li salva in montagna/dati/stato.json per l'app.

Scrive montagna/punti.json (solo se sposta qualcosa), montagna/dati/stato.json e tools/rapporto_montagna.md.
"""
import json, os, sys, time, math, datetime, urllib.request, urllib.error, urllib.parse

BASE = os.path.join(os.path.dirname(__file__), '..')
PUNTI = os.path.join(BASE, 'montagna', 'punti.json')
STATO = os.path.join(BASE, 'montagna', 'dati', 'stato.json')
RAPP = os.path.join(BASE, 'tools', 'rapporto_montagna.md')
UA = {'User-Agent': 'TaccuinoMontagnaBot/1.0 (controllo settimanale, GitHub Actions)'}

# Le stesse variabili che usa montagna/index.html (H_FULL, D_LIST, C_LIST): se cambi quelle, aggiorna anche qui.
LEV = ['850', '800', '700', '600']
H = ['temperature_2m', 'apparent_temperature', 'precipitation', 'precipitation_probability', 'snowfall', 'weather_code', 'visibility', 'wind_speed_10m', 'wind_gusts_10m',
     'freezing_level_height', 'cape', 'is_day', 'snow_depth'] + [f'{k}_{l}hPa' for l in LEV for k in ('wind_speed', 'geopotential_height')] + \
    ['relative_humidity_2m', 'dew_point_2m', 'cloud_cover', 'cloud_cover_low', 'wind_direction_10m', 'uv_index'] + \
    [f'{k}_{l}hPa' for l in ['900'] + LEV + ['500'] for k in ('temperature', 'relative_humidity', 'wind_direction')] + \
    ['wind_speed_900hPa', 'geopotential_height_900hPa', 'wind_speed_500hPa', 'geopotential_height_500hPa'] + \
    ['wind_direction_10m', 'cloud_cover_mid', 'cloud_cover_high', 'pressure_msl', 'sunshine_duration', 'snowfall_height', 'lightning_potential', 'lifted_index']
D = ['weather_code', 'temperature_2m_max', 'temperature_2m_min', 'precipitation_sum', 'snowfall_sum', 'precipitation_probability_max', 'wind_gusts_10m_max', 'sunrise', 'sunset', 'uv_index_max',
     'sunshine_duration', 'precipitation_hours', 'wind_direction_10m_dominant', 'apparent_temperature_min']
# Date solo da alcuni modelli (per esempio solo sul nord Italia): se mancano l'app li salta, non è un problema.
FACOLTATIVE = {'snowfall_height', 'lightning_potential', 'lifted_index'}
C = ['temperature_2m', 'apparent_temperature', 'relative_humidity_2m', 'weather_code', 'wind_speed_10m', 'wind_direction_10m', 'wind_gusts_10m', 'precipitation', 'is_day', 'cloud_cover']


def get(url, tent=5):
    """Scarica un JSON. Se Open-Meteo risponde 429 (troppe richieste) aspetta quanto chiede, poi riprova."""
    err = None
    for k in range(tent):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')
            if e.code == 400:
                return {'error': True, 'reason': body}
            err = e
            if e.code == 429:
                attesa = int(e.headers.get('Retry-After') or 0) or 65 * (k + 1)
                print(f'Open-Meteo chiede di rallentare: aspetto {attesa} s')
                time.sleep(min(attesa, 120))
                continue
        except Exception as e:
            err = e
        time.sleep(5 * (k + 1))
    raise err


class Ritmo:
    """Open-Meteo conta ogni coordinata come una richiesta: ne mandiamo al massimo PUNTI_AL_MINUTO."""
    PUNTI_AL_MINUTO = 300

    def __init__(self):
        self.storia = []

    def aspetta(self, n):
        while True:
            ora = time.time()
            self.storia = [(t, k) for t, k in self.storia if ora - t < 60]
            if sum(k for _, k in self.storia) + n <= self.PUNTI_AL_MINUTO:
                self.storia.append((ora, n))
                return
            time.sleep(max(1, 60 - (ora - self.storia[0][0]) + 0.5))


RITMO = Ritmo()


def quote(coords):
    """Quote del terreno per al massimo 100 punti alla volta."""
    out = []
    for i in range(0, len(coords), 100):
        part = coords[i:i + 100]
        RITMO.aspetta(len(part))
        j = get('https://api.open-meteo.com/v1/elevation?latitude=%s&longitude=%s' % (','.join('%.5f' % c[0] for c in part), ','.join('%.5f' % c[1] for c in part)))
        out += j['elevation']
    return out


PASSI, METRI = 3, 130


def griglia(lat, lon, passi=PASSI, m=METRI):
    dlat = m / 111320.0
    dlon = m / (111320.0 * max(0.2, math.cos(math.radians(lat))))
    return [(lat + i * dlat, lon + j * dlon) for i in range(-passi, passi + 1) for j in range(-passi, passi + 1)]


def recente(p, giorni=90):
    try:
        return (datetime.date.today() - datetime.date.fromisoformat(p.get('ok', ''))).days < giorni
    except ValueError:
        return False


MINUTI_PUNTI = float(os.environ.get('MINUTI_PUNTI', '12'))


def controlla_punti(dati, righe):
    spostati, dubbi, saltati, rinviati = 0, 0, [], 0
    forza = os.environ.get('FORZA') == '1'
    fine = time.time() + MINUTI_PUNTI * 60
    for g in dati['gruppi']:
        for p in g['punti']:
            if p.get('el') is None:
                continue
            if not forza and recente(p):
                continue
            if time.time() > fine:
                # tempo finito: quello che è già controllato resta salvato, il resto al prossimo giro
                rinviati += 1
                continue
            try:
                d_sp, d_du = controlla_punto(p, righe)
                spostati += d_sp; dubbi += d_du
            except Exception as e:
                saltati.append(p['n'])
                print(f"{p['n']}: non controllato ({e})")
    if rinviati:
        righe.append(f'- {rinviati} punti rinviati al prossimo giro per non superare il tempo massimo (quelli già controllati sono salvati e non vengono rifatti per 90 giorni).')
    if saltati:
        righe.append('- Non controllati questa volta (ci riprova al prossimo giro): ' + ', '.join(saltati))
    return spostati, dubbi


OVERPASS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']
TIPI_OSM = {'v': {('natural', 'peak'), ('natural', 'volcano')},
            'p': {('natural', 'saddle'), ('mountain_pass', 'yes'), ('natural', 'water'), ('water', 'lake'), ('natural', 'peak'), ('natural', 'spring')},
            'r': {('tourism', 'alpine_hut'), ('tourism', 'wilderness_hut'), ('amenity', 'shelter')}}


OSM_GIU = 0  # errori di rete di fila: dopo 4 smette di cercare per questo giro


def osm_cerca(p):
    """Cerca il luogo per nome su OpenStreetMap entro circa 8 km (senza chiave).
    Restituisce (lat, lon, quota, id), None se non c'è, 'rete' se il servizio non risponde."""
    global OSM_GIU
    import re
    if OSM_GIU >= 4:
        return 'rete'
    nome = re.sub(r'\s*\(.*?\)', '', p['n']).strip()
    tipi = TIPI_OSM.get(p['t'], set())
    cand = []
    # 1) Nominatim: una richiesta, risposta in pochi secondi (regola d'uso: massimo 1 al secondo)
    vb = f"{p['lon'] - 0.1},{p['lat'] + 0.075},{p['lon'] + 0.1},{p['lat'] - 0.075}"
    url = ('https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(
        {'q': nome, 'format': 'jsonv2', 'viewbox': vb, 'bounded': 1, 'limit': 10, 'extratags': 1, 'accept-language': 'it'}))
    ok = False
    try:
        time.sleep(1.2)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
            for e in json.loads(r.read().decode('utf-8')):
                cand.append((float(e['lat']), float(e['lon']), {e.get('category'): e.get('type'), **(e.get('extratags') or {})},
                             f"{e.get('osm_type', '')}/{e.get('osm_id', '')}", (e.get('name') or '').lower() == nome.lower()))
        ok = True
    except Exception as e:
        print(f"Nominatim non risponde per {p['n']}: {e}")
    # 2) di riserva Overpass, con tempi brevi
    if not ok or not cand:
        esc = re.sub(r'([\\.^$|?*+()\[\]{}"])', r'\\\1', nome)
        q = f'[out:json][timeout:20];nwr["name"~"^{esc}$",i](around:8000,{p["lat"]},{p["lon"]});out center tags;'
        try:
            time.sleep(1)
            req = urllib.request.Request('https://overpass-api.de/api/interpreter', data=urllib.parse.urlencode({'data': q}).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                for e in json.loads(r.read().decode('utf-8')).get('elements', []):
                    lat, lon = e.get('lat', e.get('center', {}).get('lat')), e.get('lon', e.get('center', {}).get('lon'))
                    if lat is not None:
                        cand.append((lat, lon, e.get('tags', {}), f"{e['type']}/{e['id']}", True))
            ok = True
        except Exception as e:
            print(f"Overpass non risponde per {p['n']}: {e}")
    if not ok:
        OSM_GIU += 1
        return 'rete'
    OSM_GIU = 0
    best = None
    for lat, lon, t, oid, stesso_nome in cand:
        try:
            ele = float(str(t.get('ele', '')).replace(',', '.').replace('m', '').strip())
        except ValueError:
            ele = None
        tipo_ok = any(t.get(a) == b for a, b in tipi)
        quota_ok = ele is not None and p.get('el') and abs(ele - p['el']) <= 60
        if not (tipo_ok or quota_ok) or not stesso_nome and not quota_ok:
            continue
        dist = math.hypot((lat - p['lat']) * 111, (lon - p['lon']) * 111 * math.cos(math.radians(lat)))
        punteggio = dist - (5 if tipo_ok else 0) - (5 if quota_ok else 0)
        if best is None or punteggio < best[0]:
            best = (punteggio, round(lat, 4), round(lon, 4), ele, oid)
    return best[1:] if best else None


def controlla_punto(p, righe):
    spostati, dubbi = 0, 0
    # 1) prima la posizione dichiarata su OpenStreetMap (una volta sola per luogo), 2) poi la verifica sul terreno
    if not str(p.get('osm', '')).startswith(('node', 'way', 'relation', 'no')):  # '' = giro precedente andato a vuoto: riprova
        o = osm_cerca(p)
        if o == 'rete':
            pass  # servizio giù: riprova al prossimo giro
        elif o:
            lat, lon, ele, oid = o
            if (lat, lon) != (p['lat'], p['lon']):
                righe.append(f"- **{p['n']}**: posizione presa da OpenStreetMap ({p['lat']}, {p['lon']} → {lat}, {lon}{f'; quota OSM {ele:.0f} m' if ele else ''})")
                p['lat'], p['lon'] = lat, lon
                spostati += 1
            p['osm'] = oid
        else:
            p['osm'] = 'no'  # cercato, non trovato: resta il controllo sul terreno
    if p['t'] == 'v':
        pts = griglia(p['lat'], p['lon'])
        z = quote(pts)
        here = z[len(z) // 2]
        # Solo i punti più alti dei loro 8 vicini (cime vere), poi quello con la quota più simile e più vicino:
        # così una vetta non salta sulla cima accanto, anche se è un po' più alta.
        n = 2 * PASSI + 1
        cime = []
        for r in range(1, n - 1):
            for c in range(1, n - 1):
                i = r * n + c
                if z[i] is None:
                    continue
                vic = [z[(r + dr) * n + c + dc] for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc]
                if all(x is None or z[i] >= x for x in vic):
                    dist = METRI * ((r - PASSI) ** 2 + (c - PASSI) ** 2) ** 0.5
                    cime.append((abs(z[i] - p['el']) + dist * 0.05, i))
        k = min(cime)[1] if cime else max(range(len(z)), key=lambda i: z[i] if z[i] is not None else -1e9)
        if z[k] is not None and abs(z[k] - p['el']) <= 80:
            nlat, nlon = round(pts[k][0], 4), round(pts[k][1], 4)
            if (nlat, nlon) != (p['lat'], p['lon']):
                righe.append(f"- **{p['n']}**: spostata sulla cima del terreno ({p['lat']}, {p['lon']} → {nlat}, {nlon}; terreno {z[k]:.0f} m, quota scritta {p['el']} m)")
                p['lat'], p['lon'] = nlat, nlon
                spostati += 1
            p['ok'] = datetime.date.today().isoformat()
        else:
            dubbi += 1
            righe.append(f"- ⚠️ **{p['n']}**: nel raggio di {PASSI * METRI} m il terreno arriva a {z[k]:.0f} m (qui {here:.0f} m), la quota scritta è {p['el']} m. Coordinate da ricontrollare a mano.")
    else:
        z = quote([(p['lat'], p['lon'])])[0]
        if z is not None and abs(z - p['el']) > 150:
            dubbi += 1
            righe.append(f"- ⚠️ **{p['n']}**: terreno a {z:.0f} m, quota scritta {p['el']} m.")
        else:
            p['ok'] = datetime.date.today().isoformat()
    return spostati, dubbi


def controlla_servizi(righe):
    mancanti, problemi = [], []
    q = {'latitude': 42.8208, 'longitude': 13.2675, 'elevation': 2476, 'hourly': ','.join(H), 'daily': ','.join(D), 'current': ','.join(C), 'timezone': 'Europe/Rome', 'forecast_days': 2}
    try:
        j = get('https://api.open-meteo.com/v1/forecast?' + urllib.parse.urlencode(q, safe=','))
    except Exception as e:
        j = {'error': True, 'reason': f'non raggiungibile ({e})'}
    tolte = []
    while j.get('error') and 'invalid String value' in j.get('reason', '') and len(tolte) < 10:
        bad = j['reason'].split('invalid String value')[1].split()[0]
        tolte.append(bad)
        for k in ('hourly', 'daily', 'current'):
            q[k] = ','.join(x for x in q[k].split(',') if x != bad)
        try:
            j = get('https://api.open-meteo.com/v1/forecast?' + urllib.parse.urlencode(q, safe=','))
        except Exception as e:
            j = {'error': True, 'reason': f'non raggiungibile ({e})'}
    if j.get('error'):
        problemi.append('Open-Meteo risponde con un errore: ' + j.get('reason', '')[:200])
    else:
        mancanti += tolte
        for sez, lista in (('hourly', H), ('daily', D)):
            for x in lista:
                if x in tolte:
                    continue
                a = j.get(sez, {}).get(x)
                if (not a or all(v is None for v in a)) and x not in FACOLTATIVE:
                    mancanti.append(x)
        for x in C:
            if x not in tolte and j.get('current', {}).get(x) is None:
                mancanti.append('current.' + x)
    # confronto tra modelli (affidabilità): stessi modelli di montagna/index.html
    modelli = ['italia_meteo_arpae_icon_2i', 'icon_seamless', 'ecmwf_ifs025', 'gfs_seamless', 'meteofrance_seamless']
    try:
        m = get('https://api.open-meteo.com/v1/forecast?latitude=42.82&longitude=13.27&daily=temperature_2m_max,precipitation_sum,wind_gusts_10m_max&timezone=Europe%2FRome&forecast_days=3&models=' + ','.join(modelli))
        if m.get('error'):
            problemi.append('Confronto tra modelli: ' + m.get('reason', '')[:160])
        else:
            assenti = [x for x in modelli if not m.get('daily', {}).get('temperature_2m_max_' + x)]
            if assenti:
                problemi.append('Modelli senza dati nel confronto (l\'app li salta): ' + ', '.join(assenti))
    except Exception as e:
        problemi.append('Confronto tra modelli non raggiungibile: %s' % e)
    # carte sopra la mappa: sentieri e rilievo
    for nome, url in [('Sentieri segnati (Waymarked Trails)', 'https://tile.waymarkedtrails.org/hiking/10/544/373.png'),
                      ('Rilievo per quote e pendenze (Terrain Tiles)', 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/10/549/377.png')]:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                if r.status != 200:
                    problemi.append(f'{nome}: risposta {r.status}')
        except Exception as e:
            problemi.append(f'{nome} non raggiungibile: {e}')
    try:
        g = get('https://geocoding-api.open-meteo.com/v1/search?name=Norcia&count=3&language=it&format=json&countryCode=IT')
        if not g.get('results'):
            problemi.append('La ricerca dei luoghi non trova "Norcia"')
    except Exception as e:
        problemi.append('Ricerca dei luoghi non raggiungibile: %s' % e)
    try:
        r = get('https://api.rainviewer.com/public/weather-maps.json')
        if not r.get('radar', {}).get('past'):
            problemi.append('RainViewer non dà fotogrammi radar')
    except Exception as e:
        problemi.append('Radar RainViewer non raggiungibile: %s' % e)
    if mancanti:
        righe.append('- ⚠️ Variabili che Open-Meteo non dà più (l\'app le salta da sola): ' + ', '.join(sorted(set(mancanti))))
    for p in problemi:
        righe.append('- ⚠️ ' + p)
    return mancanti, problemi


ENS_SETS = [['dwd_icon_seamless_eps', 'ecmwf_ifs025_ensemble'], ['icon_seamless', 'ecmwf_ifs025'], ['dwd_icon_seamless_eps'], ['icon_seamless']]


def controlla_insieme(righe):
    """Trova i nomi dei modelli d'insieme (probabilità) che il servizio accetta e li salva per l'app."""
    for set0 in ENS_SETS:
        sel = list(set0)
        for _ in range(4):
            if not sel:
                break
            url = ('https://ensemble-api.open-meteo.com/v1/ensemble?latitude=42.82&longitude=13.27&hourly=temperature_2m'
                   '&forecast_days=2&timezone=Europe%2FRome&models=' + ','.join(sel))
            try:
                RITMO.aspetta(40)
                j = get(url)
            except Exception as e:
                righe.append(f'- ⚠️ Previsioni d\'insieme non raggiungibili: {e}')
                return []
            if j.get('error'):
                r = j.get('reason', '')
                bad = r.split('invalid String value')[1].split()[0] if 'invalid String value' in r else None
                if bad in sel:
                    sel.remove(bad)
                    continue
                break
            h = j.get('hourly', {})
            if any(k.startswith('temperature_2m') for k in h if k != 'time'):
                return sel
            break
    righe.append('- ⚠️ Previsioni d\'insieme: nessun modello risponde (l\'app nasconde le probabilità)')
    return []


def controlla_webcam(dati, righe):
    """Ogni pagina di webcam deve ancora rispondere; quelle che non rispondono finiscono nel rapporto (non vengono tolte)."""
    viste, rotte = {}, []
    for g in dati['gruppi']:
        for p in g['punti']:
            for c in p.get('cam', []):
                u = c['u']
                if u not in viste:
                    try:
                        req = urllib.request.Request(u, headers={**UA, 'Accept': 'text/html'})
                        with urllib.request.urlopen(req, timeout=30) as r:
                            viste[u] = r.status
                    except urllib.error.HTTPError as e:
                        viste[u] = e.code
                    except Exception:
                        viste[u] = 0
                    time.sleep(0.5)
                st = viste[u]
                if st in (401, 403, 429):
                    continue          # il sito non risponde ai robot ma la pagina c'è: non è un errore
                if st != 200:
                    rotte.append(f"{p['n']}: {c['n']} ({u}) risponde {st or 'niente'}")
    for r in sorted(set(rotte)):
        righe.append('- ⚠️ Webcam da ricontrollare: ' + r)
    return sorted(set(rotte))


def main():
    dati = json.load(open(PUNTI, encoding='utf-8'))
    prima = json.dumps(dati, ensure_ascii=False, sort_keys=True)
    righe_p, righe_s = [], []
    sp, du = controlla_punti(dati, righe_p)
    try:  # regione di ogni luogo, dai confini ufficiali (montagna/dati/regioni.json): se il luogo si sposta, si aggiorna
        from montagna_regioni import regioni_di
        R = json.load(open(os.path.join(BASE, 'montagna', 'dati', 'regioni.json'), encoding='utf-8'))
        for g in dati['gruppi']:
            for pt in g['punti']:
                r = ' / '.join(regioni_di(pt['lat'], pt['lon'], R))
                if r and pt.get('r') != r:
                    pt['r'] = r
    except Exception as e:
        righe_p.append(f'- ⚠️ Regioni non aggiornate: {e}')
    if json.dumps(dati, ensure_ascii=False, sort_keys=True) != prima:
        open(PUNTI, 'w', encoding='utf-8').write(json.dumps(dati, ensure_ascii=False, indent=1) + '\n')
    man, prob = controlla_servizi(righe_s)
    cam = controlla_webcam(dati, righe_s)
    ens = controlla_insieme(righe_s)
    if json.dumps(dati, ensure_ascii=False, sort_keys=True) != prima:
        open(PUNTI, 'w', encoding='utf-8').write(json.dumps(dati, ensure_ascii=False, indent=1) + '\n')
    oggi = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    esito = 'tutto a posto' if not (du or man or prob or cam) else 'qualcosa da guardare nel rapporto (tools/rapporto_montagna.md)'
    json.dump({'controllo': oggi, 'esito': esito, 'vette_spostate': sp, 'punti_dubbi': du, 'variabili_mancanti': sorted(set(man)), 'problemi': prob, 'webcam_da_ricontrollare': cam, 'ensemble': ens},
              open(STATO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    rap = [f'# Rapporto di My weather Pro', '', f'Controllo del {oggi}: **{esito}**.', '', '## Punti', ''] + (righe_p or ['- Tutti i punti tornano con il terreno.']) + \
          ['', '## Servizi', ''] + (righe_s or ['- Open-Meteo, ricerca dei luoghi, radar, sentieri, rilievo e webcam rispondono.'])
    open(RAPP, 'w', encoding='utf-8').write('\n'.join(rap) + '\n')
    print('\n'.join(rap))


if __name__ == '__main__':
    main()
