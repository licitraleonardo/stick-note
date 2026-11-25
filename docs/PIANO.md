# Piano a fasi

Una fase alla volta. Alla fine di ognuna: `python tests/run_all.py` a 0 fail, nuovi test per quello che hai aggiunto, breve riepilogo a Leonardo.

## Fase 0 — Messa in strada
- [x] `git init`, primo commit con tutto il contenuto del pacchetto.
- [x] Lanciare `python tests/run_all.py` e verificare 0 fail sulla macchina di Leonardo.
- [ ] GitHub Pages: pubblicare `dist/stick-note.html` come `index.html` (workflow che copia il file, oppure cartella `docs/` dedicata: proporre la soluzione più semplice).

## Fase 1 — Convertitore e anteprima (niente AI)
- [x] `bozzaToBackup(bozza, files)` dentro `app/stick-note.html`, secondo `docs/CONTRATTO-DATI.md` §3.
- [x] Finestra di anteprima (gruppi → post-it con interruttore) con Annulla / Aggiungi / Sostituisci tutto.
- [x] Modalità di prova senza server: "Carica" riconosce una bozza dalla forma del JSON e passa dall'anteprima.
- [x] Test: `tests/test_bozza.py`, con `fixtures/bozza-esempio.json` e `fixtures/bozza-rotta.json`.

## Fase 2 — Backend minimo + onboarding
Decisioni prese in `docs/SPEC-agenti.md` §8: backend B su Cloud Run, quota 3 ingest e 2 onboarding, tetto €10 al giorno, onboarding al primo avvio, pulsante a scintilla «Carica e riassumi».
- [x] `server/`: FastAPI, `POST /api/onboarding`, `GET /api/quota`, `GET /api/salute`, CORS, quota, tetto di spesa, variabili d'ambiente (più `USD_EUR`, perché i prezzi sono in dollari).
- [x] Grafo LangGraph `profilo → genera → valida` con output strutturato (`schema/bozza.schema.json`) e prompt da `prompts/onboarding.md`.
- [x] Schermata di onboarding al primo avvio con "Guarda un esempio".
- [x] pytest sul grafo e sugli endpoint con risposte registrate (`server/tests`, 21 controlli): la suite non chiama mai l'API vera.
- [x] Playwright con `/api/onboarding` intercettato (`tests/test_onboarding.py`, 23 controlli).
- [x] URL del backend configurabile: `data-api` sull'`<html>`, letto dalla costante `API` in cima allo script.
- [ ] Deploy del backend su Cloud Run, e `data-api` messo nella build pubblicata.

## Fase 3 — Carica e riassumi
- [x] `POST /api/ingest` (multipart, SSE), grafo `prepara → estrai → raggruppa → componi → valida`, prompt da `prompts/ingest.md`.
- [ ] Pannello di caricamento: trascina / scegli / incolla, elenco file, casella di consenso, "Metti in", prove rimaste, fasi in diretta, Annulla.
- [ ] Immagini: il backend mette gli indici giusti e `bozzaToBackup` li trasforma già in immagini compresse (Fase 1); manca che il pannello gli passi i file veri.
- [ ] Contesto: il backend lo riceve e lo passa a `raggruppa`; manca che il pannello lo mandi.
- [x] pytest sui nodi e sull'endpoint (`server/tests/test_ingest.py`).
- [ ] Playwright con SSE finto (successo, quota finita, errore a metà, Annulla): viene col pannello.

## Fase 4 — Rifiniture per LinkedIn
- [ ] Stati d'errore brevi e chiari; nessun testo d'aiuto grigio.
- [ ] Telefono: onboarding e pannello senza scroll orizzontale.
- [ ] Log di costi e tempi lato server; tetto di spesa verificato.
- [ ] Breve README pubblico (senza nomi di clienti o progetti).

## Fase 5 — Dopo
- [ ] Audio: trascrizione con un servizio esterno, poi lo stesso grafo (l'API di Claude non accetta audio).
- [ ] Modalità "chiave tua" (A) per chi vuole usarla senza limiti.
