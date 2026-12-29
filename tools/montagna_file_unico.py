"""Crea My-Weather-Pro-locale.html: tutta l'app in un solo file, da aprire col doppio clic sul computer."""
import json, base64, os, sys
B = os.path.join(os.path.dirname(__file__), '..', 'montagna')
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(B, '..', 'My-Weather-Pro-locale.html')
s = open(os.path.join(B, 'index.html'), encoding='utf-8').read()
rd = lambda f: open(os.path.join(B, f), encoding='utf-8').read()
js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
emb = {k: json.loads(rd(k)) for k in ['punti.json', 'dati/allerte.json', 'dati/stato.json', 'dati/regioni.json']}
ico = 'data:image/png;base64,' + base64.b64encode(open(os.path.join(B, 'icons/icon-192.png'), 'rb').read()).decode()
rep = [('<link rel="manifest" href="manifest.webmanifest">\n', ''),
       ('<link rel="stylesheet" href="lib/leaflet.css">', '<style>' + rd('lib/leaflet.css') + '</style>'),
       ('<link rel="icon" href="icons/icon-192.png">', f'<link rel="icon" href="{ico}">'),
       ('<link rel="apple-touch-icon" href="icons/icon-192.png">', ''),
       ('<script src="lib/leaflet.js"></script>', '<script>' + rd('lib/leaflet.js').replace('</script', '<\\/script') + '</script>\n<script>window.EMBED=' + js(emb) + ';</script>')]
for a, b in rep:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
open(out, 'w', encoding='utf-8').write(s)
print('%s: %d KB' % (os.path.basename(out), len(s.encode()) // 1024))
