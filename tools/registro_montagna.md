# Registro del Taccuino di Montagna

- **2026-12-05 (1.9)** – Di sera i luoghi non mostrano più "Senza dati" ma "Luce finita", con temperature e tempo del giorno e il pulsante "Guarda domani"; anche il riepilogo della zona e le schede delle zone lo dicono. Controllo settimanale più gentile con Open-Meteo: al massimo 300 punti al minuto, attesa e nuovo tentativo se risponde 429, vette ricontrollate ogni 90 giorni, un punto che non risponde non blocca più tutto.
- **2026-12-05 (1.8)** – Sempre aggiornata: l'APK con la rete non usa più la copia del browser e scarica sempre la pagina nuova; tornando all'app dopo più di 3 ore in sottofondo la pagina si ricarica (versione nuova e dati freschi), dopo meno tempo si aggiornano le previsioni se hanno più di 15 minuti; a ogni ritorno l'app controlla se c'è una versione nuova.
- **2026-12-05 (1.7)** – Più dettaglio meteo. Nuova vista "Meteogramma" (livelli Medio ed Esperto) su 3 giorni: nubi alte, medie e basse; temperatura e punto di rugiada; pioggia e neve con probabilità; vento e raffiche in cresta con direzione; zero termico e quota neve rispetto alla quota del punto; per gli esperti anche pressione e instabilità (CAPE, potenziale di fulmini). In "Adesso": previsione ogni 15 minuti per le prossime 2 ore, tendenza della pressione nelle ultime 3 ore, nubi per strato, ore di sole, quota neve del modello, lifted index. Nei 7 giorni: ore di sole, ore di pioggia, vento dominante, quota neve. Il potenziale di fulmini conta come temporale nel semaforo.
- **2026-12-05 (1.6)** – Nuova sezione "Escursione" nella scheda di ogni luogo: tempi con la norma DIN 33466 dei club alpini (adattati al livello, soste comprese), rientro previsto confrontato con tramonto e finestra meteo, partenza consigliata, avviso se un temporale cade durante il giro con l'ora entro cui partire, acqua da portare. Messaggio "lascia detto a qualcuno" pronto con posizione e ora oltre cui chiamare il 112 (Invia, WhatsApp, Copia). Coordinate del punto in gradi decimali e sessagesimali. Pulsante "Le mie coordinate per il 112" con GPS, precisione e chiamata. Fase della luna. Le impostazioni del giro restano salvate per ogni luogo.
- **2026-12-05 (1.5)** – Corretto: i risultati della ricerca venivano tagliati dove finisce la testata scura; ora si aprono interi sopra zone e mappa e scorrono se sono molti. Nuova versione in un solo file (tools/montagna_file_unico.py) per provare l'app sul computer col doppio clic.
- **2026-12-05 (1.4)** – Marchio originale: simbolo con cresta innevata e linee di quota/vento su fondo blu ghiaccio, nome "Taccuino di Montagna" in Barlow Condensed maiuscolo in testata. Stesso simbolo per le icone dell'app, dell'APK e del televisore.
- **2026-12-05 (1.3)** – Aspetto più sobrio: ardesia e grigio roccia, un solo colore di richiamo (blu ghiaccio), testata con cielo d'alta quota senza tramonto arancione, schede delle zone chiare con un pallino di colore tenue, giudizio della giornata in un riquadro con bordo colorato invece del blocco pieno, segnalazioni e allerte con colori tenui, caratteri Archivo meno pesanti. Nuove icone dell'app. Il semaforo verde/ambra/rosso resta solo per le condizioni.
- **2026-12-05 (1.2)** – Webcam: 22 luoghi hanno i link alle pagine delle webcam (SkylineWebcams, siti ufficiali di Cortina, Tre Cime e Val di Fassa, Skiresort.info, Windfinder, Windy), con il pulsante "Webcam" nell'elenco e la sezione Webcam nella scheda. Ogni punto, anche cercato o toccato sulla mappa, ha "Webcam vicine su Windy". Le pagine si aprono nel browser: nessuna chiave e nessuna immagine copiata. Il controllo del lunedì verifica che le pagine delle webcam rispondano. Elenco senza doppioni della neve al suolo; confronto modelli senza valori di pioggia negativi.
- **2026-12-05 (1.1)** – Livelli della mappa in un pannello con la ✕: sentieri segnati (Waymarked Trails), fasce di quota e pendenza dei versanti calcolate dal modello del terreno (Terrain Tiles, AWS), vento a frecce su tutta la zona, radar animato delle ultime 2 ore, allerte. Segnaposti che mostrano meteo, raffiche, neve, pioggia o zero termico. Segnalazioni dei pericoli su ogni luogo (vento forte con km/h, temporali, ghiaccio, nebbia, neve al suolo, freddo, caldo). Affidabilità della previsione confrontando 5 modelli (ICON-2I, ICON, ECMWF, GFS, Météo-France) e tabella di confronto. Grafico delle 48 ore. Elenco di 6 luoghi con "Mostra tutti", scheda chiudibile trascinandola giù, legenda richiudibile. Il controllo settimanale verifica anche modelli, sentieri e rilievo.
- **2026-12-05 (1.0)** – Prima versione. Meteo d'Italia per escursionisti con i Sibillini in primo piano: 6 zone (Sibillini, Appennino, Alpi e Dolomiti, Sud e isole, città, I miei punti), semaforo e finestra migliore per principiante/medio/esperto, ora per ora, 7 giorni, profilo in quota, consigli e zaino; ricerca di ogni luogo d'Italia, tocco sulla mappa, posizione GPS; carta topografica, radar pioggia, allerte della Protezione Civile; funziona senza rete con le ultime previsioni; barra in basso sul telefono come nell'Atlante del Cinema. Automazioni: allerte ogni 2 ore, controllo punti e servizi ogni lunedì, APK.

## 2.0 — Probabilità dalle previsioni d'insieme
- Nella scheda di ogni luogo arrivano le previsioni d'insieme di Open-Meteo (senza chiave): ICON-EPS del DWD ed ECMWF IFS, circa 90 scenari.
- Riquadro del giorno: "Su N scenari: pioggia nelle ore di luce X% · neve Y% · raffiche oltre la soglia Z%".
- Scheda 7 giorni: tabella con probabilità di pioggia ≥1 mm, neve ≥1 cm, raffiche oltre le due soglie del livello e intervallo della massima nell'80% dei casi.
- Se il servizio non risponde, le probabilità spariscono e il resto della scheda funziona come prima.
- Il controllo del lunedì trova i nomi dei modelli accettati e li salva in dati/stato.json (campo "ensemble").
- Service worker montagna-2.0: le probabilità restano disponibili anche offline (ultima copia).

## 2.0.1 — Controllo più furbo
- Il controllo settimanale si ferma dopo circa 12 minuti, salva e riprende al giro dopo (workflow fino a 45 minuti).
- Prima del controllo sul terreno, ogni luogo viene cercato per nome su OpenStreetMap (Nominatim, con Overpass di riserva) entro 8 km (senza chiave): se lo trova come vetta, passo, lago o rifugio, ne prende la posizione. Poi il modello del terreno affina la cima.
- Se OpenStreetMap non risponde il luogo viene ricercato al giro dopo; il test della ricerca usa "Norcia".

## 2.1 — Vista semplice per città e paesi
- Ogni luogo ha una vista: **Semplice** (solo meteo) o **Montagna** (come prima). La scelta è automatica e si cambia a mano con il selettore "Vista" in cima alla scheda; resta salvata per quel luogo.
- In automatico sono in vista Semplice le 21 città della scheda Italia e ogni paese trovato con la ricerca o col GPS sotto gli 800 m (per esempio Ancona). Vette, rifugi, valichi, laghi, i luoghi dei gruppi di montagna e i paesi sopra gli 800 m restano in vista Montagna.
- Vista Semplice: niente semaforo né finestra migliore, ma una frase di meteo normale ("Coperto, 4–14°, pioggia dalle 17"); niente schede In quota ed Escursione; consigli da città (ombrello, giacca, crema solare); nell'elenco temperatura, simbolo, probabilità di pioggia e raffiche.
- Scheda Italia: riepilogo con la città più calda, la più fredda e quante hanno pioggia; nascosti il livello di esperienza e il riquadro rosso del 112, che restano nelle zone di montagna.
- Service worker montagna-2.1.

## 2.2 — L'app parte in modalità Meteo
- All'apertura c'è sempre la home **Meteo**: ricerca, "Vicino a me", le città principali, i luoghi salvati e la mappa con le temperature. Niente semaforo, livello di esperienza, riquadro 112 né livelli da montagna.
- L'interruttore **Meteo / Montagna** è nell'intestazione e, sul telefono, è l'ultimo tasto della barra in basso. In Montagna c'è l'interfaccia completa di prima (zone, sentieri, quote, pendenze, semaforo, livello, 112).
- Cercando una cima, un rifugio o un paese sopra gli 800 m da Meteo, l'app passa da sola a Montagna e apre la scheda. Una città o un paese restano in Meteo.
- Toccando la mappa in Meteo si apre un luogo semplice; in Montagna come prima.
- I luoghi salvati compaiono nella modalità giusta: città e paesi in "I miei luoghi" (Meteo), cime e rifugi in "I miei punti" (Montagna).
- Sentieri, fasce di quota, pendenze e segnaposti zero termico/neve vengono messi da parte in Meteo e rimessi come erano al ritorno in Montagna.
- Service worker montagna-2.2.

## 2.3 — Niente scelta della vista nella scheda
- Tolto il selettore "Vista: Semplice / Montagna" dalla scheda dei luoghi: una città o un paese mostrano sempre il meteo semplice, e la parte da montagna si apre solo dalla modalità Montagna in alto.
- In Meteo spariscono anche i filtri "Tutti i luoghi" e "Prima i migliori" e l'ordine per semaforo: l'elenco resta com'è.
- Service worker montagna-2.3.

## 2.4 — Nuovo nome: My weather Pro
- L'app si chiama **My weather Pro**: titolo della pagina, intestazione, nome sull'icona del telefono (My Weather), nome dell'app Android e file dell'APK (My-Weather-Pro.apk).
- Il pacchetto Android mantiene lo stesso identificativo interno, quindi la nuova APK si installa sopra la vecchia senza perdere i luoghi salvati.
- I nomi dei workflow su GitHub restano quelli di prima.
- Service worker montagna-2.4.

## 2.5 — Ricerca più ampia e regione su ogni luogo
- La ricerca ora cerca in tre fonti insieme, senza chiavi: i luoghi del Taccuino, Open-Meteo (località e rilievi) e OpenStreetMap tramite Photon. Trova anche passi, forcelle e selle, sorgenti e fonti, rifugi, bivacchi e ripari, laghi, valli, ghiacciai, grotte, cascate e belvedere, oltre a cime e paesi.
- I risultati dicono di che cosa si tratta ("passo", "forcella / sella", "fonte", "rifugio"…), la zona e la regione. Per i luoghi di montagna trovati con la ricerca la quota si legge da Open-Meteo (modello del terreno).
- Se OpenStreetMap non risponde, la ricerca funziona comunque con il Taccuino e Open-Meteo e lo dice.
- **Regione su ogni luogo**, calcolata dai confini ufficiali (montagna/dati/regioni.json), non dal servizio di ricerca: Monte Sibilla è in Marche. Vicino a un confine (circa 1 km) scrive entrambe le regioni, per esempio "Marche / Umbria" per il Vettore.
- tools/montagna_regioni.py costruisce il file dei confini (si lancia a mano, di rado). Il controllo del lunedì aggiorna la regione di ogni luogo nel punti.json.
- Service worker montagna-2.5.
