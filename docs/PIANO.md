# Piano a fasi

Una fase alla volta. Alla fine di ognuna: `python tests/run_all.py` a 0 fail, nuovi test per quello che hai aggiunto, breve riepilogo a Leonardo.

## Fase 0 — Messa in strada
- [ ] `git init`, primo commit con tutto il contenuto del pacchetto.
- [ ] Lanciare `python tests/run_all.py` e verificare 0 fail sulla macchina di Leonardo.
- [ ] GitHub Pages: pubblicare `dist/stick-note.html` come `index.html` (workflow che copia il file, oppure cartella `docs/` dedicata: proporre la soluzione più semplice).

## Fase 1 — Convertitore e anteprima (niente AI)
- [ ] `bozzaToBackup(bozza, files)` dentro `app/stick-note.html`, secondo `docs/CONTRATTO-DATI.md` §3.
- [ ] Finestra di anteprima (gruppi → post-it con interruttore) con Annulla / Aggiungi / Sostituisci tutto.
- [ ] Modalità di prova senza server: caricare un file `.bozza.json` da "Carica" passa dall'anteprima.
- [ ] Test: `tests/fixtures/bozza-esempio.json` → anteprima → import → controlli su viste, gruppi, aperti, ordine; più bozze rotte (categoria inesistente, gruppo fuori dalle viste, immagine con indice sbagliato).

## Fase 2 — Backend minimo + onboarding
Prima chiedere a Leonardo le decisioni aperte di `docs/SPEC-agenti.md` §8.
- [ ] `server/`: FastAPI, `POST /api/onboarding`, `GET /api/quota`, CORS, quota, tetto di spesa, variabili d'ambiente (`ANTHROPIC_API_KEY`, `MODEL_FAST`, `MODEL_MAIN`, `ALLOWED_ORIGINS`, `QUOTA_INGEST`, `QUOTA_ONBOARDING`, `DAILY_BUDGET_EUR`).
- [ ] Grafo LangGraph `profilo → genera → valida` con output strutturato (`schema/bozza.schema.json`) e prompt da `prompts/onboarding.md`.
- [ ] Schermata di onboarding al primo avvio (o da pulsante, secondo la decisione) con "Guarda un esempio".
- [ ] Test: pytest sul grafo con risposta registrata; Playwright con `/api/onboarding` intercettato.
- [ ] Deploy del backend e URL configurabile nell'app (costante in cima allo script).

## Fase 3 — Carica e riassumi
- [ ] `POST /api/ingest` (multipart, SSE), grafo `prepara → estrai → raggruppa → componi → valida`, prompt da `prompts/ingest.md`.
- [ ] Pannello di caricamento: trascina / scegli / incolla, elenco file, casella di consenso, "Metti in", prove rimaste, fasi in diretta, Annulla.
- [ ] Immagini: allegare alle sezioni `immagine` i file giusti (indici), compressione come per gli upload attuali.
- [ ] Contesto: inviare nomi dei gruppi, categorie e titoli esistenti per evitare doppioni.
- [ ] Test: Playwright con SSE finto (successo, quota finita, errore a metà, Annulla); pytest sui nodi.

## Fase 4 — Rifiniture per LinkedIn
- [ ] Stati d'errore brevi e chiari; nessun testo d'aiuto grigio.
- [ ] Telefono: onboarding e pannello senza scroll orizzontale.
- [ ] Log di costi e tempi lato server; tetto di spesa verificato.
- [ ] Breve README pubblico (senza nomi di clienti o progetti).

## Fase 5 — Dopo
- [ ] Audio: trascrizione con un servizio esterno, poi lo stesso grafo (l'API di Claude non accetta audio).
- [ ] Modalità "chiave tua" (A) per chi vuole usarla senza limiti.
