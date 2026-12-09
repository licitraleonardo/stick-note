# Piano a fasi

Una fase alla volta. Alla fine di ognuna: `python tests/run_all.py` a 0 fail, nuovi test per quello che hai aggiunto, breve riepilogo a Leonardo.

## Fase 0 — Messa in strada
- [x] `git init`, primo commit con tutto il contenuto del pacchetto.
- [x] Lanciare `python tests/run_all.py` e verificare 0 fail sulla macchina di Leonardo.
- [x] GitHub Pages con un workflow (`.github/workflows/pages.yml`): `dist/stick-note.html` diventa `index.html`. La cartella `docs/` era l'altra strada ma è occupata dalle specifiche. Il workflow si ferma se `dist/` è vecchio (`tools/dist_fresco.py`) e mette `data-api` dalla variabile `API_URL`. Restano due clic su github.com, scritti nel README.

## Fase 1 — Convertitore e anteprima (niente AI)
- [x] `bozzaToBackup(bozza, files)` dentro `app/stick-note.html`, secondo `docs/CONTRATTO-DATI.md` §3.
- [x] Finestra di anteprima (gruppi → post-it con interruttore) con Annulla / Aggiungi / Sostituisci tutto.
- [x] Modalità di prova senza server: "Carica" riconosce una bozza dalla forma del JSON e passa dall'anteprima.
- [x] Test: `tests/test_bozza.py`, con `fixtures/bozza-esempio.json` e `fixtures/bozza-rotta.json`.

## Fase 2 — Backend minimo + onboarding
Decisioni prese in `docs/SPEC-agenti.md` §8: backend B su Fly.io, quota 3 ingest e 2 onboarding, tetto €10 al giorno, onboarding al primo avvio, pulsante a scintilla «Carica e riassumi».
- [x] `server/`: FastAPI, `POST /api/onboarding`, `GET /api/quota`, `GET /api/salute`, CORS, quota, tetto di spesa, variabili d'ambiente (più `USD_EUR`, perché i prezzi sono in dollari).
- [x] Grafo LangGraph `profilo → genera → valida` con output strutturato (`schema/bozza.schema.json`) e prompt da `prompts/onboarding.md`.
- [x] Schermata di onboarding al primo avvio con "Guarda un esempio".
- [x] pytest sul grafo e sugli endpoint con risposte registrate (`server/tests`, 21 controlli): la suite non chiama mai l'API vera.
- [x] Playwright con `/api/onboarding` intercettato (`tests/test_onboarding.py`, 26 controlli).
- [x] URL del backend configurabile: `data-api` sull'`<html>`, letto dalla costante `API` in cima allo script.
- [x] Deploy del backend su Fly.io: `stick-note-demo.fly.dev`, una macchina sola (`--ha=false`, perché la quota sta in memoria), sospesa quando nessuno la usa. Passo per passo in `server/README.md`. Provato l'8 dicembre 2026 con una chiamata vera, non intercettata: 200 in 19 s, 0,0019 €, bozza valida al primo giro.
- [x] L'attesa dell'onboarding si vede: prompt da 15–30 a 8–12 post-it (costo da ~0,0025 a ~0,0016 €, tempo da 19–28 s a 16–20 s) e `/api/onboarding` passato a SSE, col numero di post-it che sale mentre il modello scrive.
- [ ] Collegare l'app pubblicata al server: la variabile `API_URL` del repository (a `data-api` ci pensa il workflow) e `ALLOWED_ORIGINS` col dominio di Pages. Prima serve il repo su GitHub, che ancora non c'è.
- [ ] Provare l'audio contro Whisper: è l'unica cosa che usa la chiave di OpenAI, e non è ancora stata chiamata nemmeno una volta.

## Fase 3 — Carica e riassumi
- [x] `POST /api/ingest` (multipart, SSE), grafo `prepara → estrai → raggruppa → componi → valida`, prompt da `prompts/ingest.md`.
- [x] Pannello di caricamento: trascina / scegli / incolla, elenco file, casella di consenso, "Metti in", prove rimaste, fasi in diretta, Annulla.
- [x] Immagini: il pannello passa a `bozzaToBackup` gli stessi file che ha mandato, nello stesso ordine, e il convertitore li comprime come un upload qualsiasi.
- [x] Contesto: il pannello manda nomi dei gruppi, categorie e titoli; il backend li passa a `raggruppa`.
- [x] pytest sui nodi e sull'endpoint (`server/tests/test_ingest.py`).
- [x] Playwright con SSE vero da un server di prova (`tests/test_riassumi.py`): successo, quota finita, errore a metà, Annulla.

## Fase 4 — Rifiniture per LinkedIn
- [x] Stati d'errore brevi e chiari; nessun testo d'aiuto grigio. Un server che risponde male non dice più «Il server non risponde»: dice che non è riuscito e che si può riprovare, visto che la prova non si consuma.
- [x] I post-it appena importati si accendono brevemente (`docs/SPEC-agenti.md` §5.3), solo quelli nuovi; fermo con `prefers-reduced-motion`.
- [x] Telefono: onboarding, anteprima e pannello senza scroll orizzontale, con un controllo a 375 px in ognuno dei tre test.
- [x] Log di costi e tempi lato server (accesi a mano: sotto uvicorn la radice sta a WARNING e sparivano); tetto di spesa provato su onboarding e ingest.
- [x] README pubblico: cos'è, com'è fatta, come si prova. Nessun nome di cliente, azienda o progetto.

## Fase 5 — Dopo
- [x] Audio: nodo `trascrivi` con Whisper di OpenAI prima di `estrai`; la registrazione tiene il suo numero e prosegue come un file di testo. I minuti entrano nel tetto di spesa.
- [x] Modalità "chiave tua" per l'onboarding: la chiave si mette dal menu "⋯", e l'app chiama l'API da sola con l'intestazione `anthropic-dangerous-direct-browser-access`. Prompt e schema li incorpora `demo/make_demo.py`, così restano scritti in un posto solo.
- [x] Dettatura dal vivo: `WS /api/dettatura` fa da ponte verso la trascrizione in tempo reale di OpenAI, il testo compare nella casella mentre parli e c'è un tasto di pausa. Se il ponte non si apre si ricade sulla registrazione intera di `/api/nota`. Si paga a minuti e quasi il triplo di whisper: la quota conta i secondi.
- [x] I tasti della dettatura dentro la casella (microfono a riposo, quadrato e invio mentre detti), e il microfono in tutte e tre le caselle: appunto, onboarding, carica e riassumi.
- [ ] "Chiave tua" anche per il "carica e riassumi": vuole il grafo a tre stadi riscritto in JavaScript (§8, decisione 7).
