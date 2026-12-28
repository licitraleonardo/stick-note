# Stick Note: istruzioni per Claude Code

Stick Note è una bacheca di post-it in **un solo file HTML** (niente librerie, niente build), da pubblicare su GitHub Pages e da raccontare su LinkedIn. Ora le aggiungiamo due funzioni con un agente LLM: **onboarding** e **carica e riassumi**. La specifica è in `docs/SPEC-agenti.md`, il piano in `docs/PIANO.md`.

Rispondi e scrivi i testi dell'interfaccia in **italiano**. Parla in modo informale e conciso, mostra i compromessi prima di scegliere.

## Struttura

```
app/stick-note.html        sorgente dell'app (contiene i pacchetti di esempio che usano i test)
app/giur_packs.html      pacchetti di giurisprudenza per l'esempio
demo/                    costruzione dell'esempio: make_demo.py, diagrammi (svgs.py, render.py), pacchetto Tirocinio
dist/                    file finali generati da demo/make_demo.py: NON modificarli a mano
  stick-note.html          app con l'esempio incorporato (diventa index.html su GitHub Pages)
  stick-note-giurisprudenza.html   stessa app, spazio dati separato (data-spazio)
  Stick Note esempio.json  l'esempio come salvataggio da caricare
schema/                  stick-note-v7.schema.json (salvataggio), bozza.schema.json (output dell'agente)
tools/valida.py          valida salvataggi e bozze (schema + regole)
server/                  il backend: FastAPI + LangGraph, onboarding e quota. Ha il suo README
tests/                   test Playwright + run_all.py; fixtures/ con le bozze di prova e una versione vecchia
docs/                    SPEC-agenti, CONTRATTO-DATI, DECISIONI-UX, PIANO
prompts/                 bozze dei prompt per l'agente
```

## Comandi

```
pip install -r requirements-dev.txt && playwright install chromium
python tests/run_all.py              # ricostruisce dist/ e lancia tutti i test (circa 530 controlli, backend compreso)
python tests/run_all.py --no-build   # solo i test
python demo/make_demo.py             # solo la ricostruzione di dist/
python tools/valida.py FILE.json     # valida un salvataggio o una bozza
python tools/dist_fresco.py          # dist/ è stato rifatto dopo l'ultima modifica ad app/?
python -m pytest server/tests -q     # solo i test del backend
```
Con un Chrome già installato: `CHROME=/percorso/chrome python tests/run_all.py`.
Su Windows, in PowerShell: `$env:CHROME = "C:\Program Files\Google\Chrome\Application\chrome.exe"`.

**Prima di dire che hai finito: `python tests/run_all.py` deve dare 0 fail.** Se cambi un comportamento voluto, aggiorna il test e spiega perché.
Alcuni test scrivono in localStorage e subito dopo ricaricano la pagina, con una pausa di 600 ms: Chrome salva in modo asincrono. Se un test si ferma una volta sola su un post-it "non trovato" dopo un ricaricamento, rilancialo prima di cercare il bug.

## Regole del codice dell'app

- Tutto dentro `app/stick-note.html`: HTML, CSS, JS. Nessuna dipendenza esterna, nessun CDN, nessun bundler. JS in stile ES5 dentro un'unica IIFE.
- Testi dell'interfaccia solo nei dizionari `ITA` e `ENG`, applicati con `data-t` / `data-tp` / `data-ta` e `applyTexts()`. **Le due liste devono avere le stesse voci**: una tradotta a metà non dà errore, dà una scritta vuota. `TXT` punta a quella attiva.
- **L'inglese è la lingua di partenza**, l'italiano si sceglie dalle bandierine nel menu e resta in `postit-lingua`. I test aprono la pagina con `?lingua=it` nell'indirizzo, così dicono in che lingua leggono invece di dipendere dal valore di partenza.
- `data-api` sull'`<html>` dice dov'è il backend: vuoto = nessun backend e l'app si comporta come prima, esempio incorporato compreso.
- Il blocco `<script type="application/json" id="agente">` lo scrive `demo/make_demo.py` dai file di `prompts/` e `schema/`: serve alla modalità "chiave tua", perché il browser non può leggerli. Non scriverlo a mano in `app/`.
- Dati in `localStorage` (chiavi `postit-*`) passando sempre da `getS/setS/delS/keysS`; immagini in IndexedDB (`IMG`). `data-spazio` sull'`<html>` prefissa le chiavi e cambia il database: non scavalcarlo.
- Funziona anche dove il browser non salva niente (anteprima sandbox): c'è il fallback in memoria; niente `<form>` con submit (bloccato nella sandbox).
- Tema chiaro e scuro: ogni colore nuovo deve funzionare in entrambi.
- Telefono: niente scroll orizzontale a 375 px.
- Il codice per l'agente (chiamate HTTP, convertitore bozza → salvataggio) sta nello stesso file. Il backend sta in una cartella separata (`server/`), con il suo README.

## Regole di prodotto (non negoziabili)

- **Niente testi d'aiuto in grigio chiaro** che descrivono o spiegano la schermata. Etichette, pulsanti, messaggi di stato e domande di conferma vanno bene.
- **Riservatezza:** nessun nome di clienti, aziende o progetti reali, né nell'app né negli esempi né nei prompt. Nei prompt dell'agente: non inventare nomi di persone o aziende reali.
- Le decisioni di interfaccia già prese sono in `docs/DECISIONI-UX.md`: non disfarle senza chiedere.
- Ogni gruppo vive in almeno una vista. Le viste ricordano gruppi, filtri e disposizione.

## Come lavorare

- Prima di una modifica grande proponi il piano in poche righe e aspetta l'ok.
- Una fase di `docs/PIANO.md` alla volta, con i suoi test.
- Nei test non chiamare mai l'API vera: intercetta le richieste (Playwright `page.route`) e rispondi con le bozze in `tests/fixtures/`.
- Le chiavi API non entrano mai nel repo né nell'HTML pubblicato.
