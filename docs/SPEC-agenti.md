# Specifica: onboarding e "carica e riassumi"

## 1. Cosa vogliamo

1. **Onboarding** — al primo avvio l'utente dice per cosa userà Stick Note (casa, lavoro, studio, sport, vita quotidiana, altro) e un agente genera la prima bacheca: viste, gruppi, categorie colorate, 8–12 post-it utili.
2. **Carica e riassumi** — l'utente carica testo, file di testo, PDF, immagini, screenshot, trascrizioni; un agente li legge, li riassume e crea post-it per argomento, nei gruppi giusti. È "in prova": poche volte gratis.

## 2. Principio di progetto

L'app sa già importare un salvataggio completo (gruppi, categorie, post-it, viste, disposizione) con **Carica → Aggiungi / Sostituisci**. Quindi:

```
utente → [agente] → BOZZA (JSON, schema/bozza.schema.json)
                    → bozzaToBackup() nell'app → SALVATAGGIO v7 → anteprima → importJSON()
```

- L'LLM produce solo la **bozza**: nomi, titoli, testi, colori dalla palette, quali post-it aprire. Niente id, niente misure, niente formato interno.
- Il **convertitore** (`bozzaToBackup`, JS dentro l'app) è deterministico: crea gli id, mette le immagini caricate nelle sezioni, costruisce viste e disposizione. È testabile senza AI.
- Il convertitore sta **nel browser** perché le immagini caricate restano lì: il server non le conserva.
- Prima di importare, l'utente vede un'**anteprima** e può togliere post-it.

Dettagli del formato: `docs/CONTRATTO-DATI.md`.

## 3. Architettura: la scelta da fare

| | A. Chiave dell'utente nel browser | B. Piccolo backend (consigliata) |
|---|---|---|
| Come | L'utente incolla la sua chiave API; l'app chiama l'API direttamente | L'app chiama `server/` (FastAPI + LangGraph), che tiene la chiave |
| Server | Nessuno, resta tutto su GitHub Pages | Uno, sempre acceso o serverless |
| Chi può provarla da LinkedIn | Solo chi ha una chiave | Tutti, con la quota di prova |
| "In prova per le prime volte" | Non serve | Sì, quota per utente anonimo + tetto di spesa giornaliero |
| Costi | Pagati dall'utente | Pagati da te: servono quota e tetto |
| Verificato | Sì: serve l'intestazione `anthropic-dangerous-direct-browser-access: true`. Le organizzazioni con zero data retention ricevono 401 lo stesso. La chiave resta in localStorage | Hosting, CORS solo per il dominio di GitHub Pages |

**Scelta: B**, con LangGraph in Python (§8). È lo stack che già conosci, e il grafo si racconta bene su LinkedIn. A resta per la Fase 5.

### Framework

- **LangGraph (Python)** — consigliato: nodi espliciti, retry per nodo, avanzamento in streaming, stato tipizzato. Per l'onboarding basta un solo nodo; il valore vero è nel "carica e riassumi" (map-reduce).
- **SDK Anthropic puro + Pydantic** — il più semplice: per l'onboarding basta una chiamata con output strutturato. Va bene se il grafo sembra troppo.
- **LangGraph.js** — solo se vuoi un backend JavaScript, per esempio su funzioni edge.

### Modelli (configurabili da variabili d'ambiente)

- `MODEL_FAST=claude-haiku-5-5` — estrazione per singolo file, onboarding.
- `MODEL_MAIN=claude-sonnet-5-5` — raggruppamento e stesura finale.
- `MODEL_VISION` — chi legge PDF e immagini in `estrai`; vuoto significa `MODEL_FAST`. Scelto così perché costa un quarto (circa 24 centesimi a riassunto invece di 62) e quello che esce passa comunque da `MODEL_MAIN` in `raggruppa` e `componi`. Se su una scansione fitta delude, qui si mette `MODEL_MAIN`.
- Prezzi a novembre 2026: Haiku 5.5 $0,10 / $0,50 per milione di token (oltre i 100.000 token di richiesta: $0,50 / $2,50), Sonnet 5.5 $2 / $10. Controllare qui: https://platform.claude.com/docs/en/models/overview

### Cosa accetta l'API (verificato sulla documentazione)

- **Immagini:** JPEG, PNG, GIF, WebP. Oltre 20 immagini in una richiesta vale un limite di dimensione più severo: tenere i lati entro 3000 px (l'app già comprime a WebP sotto i 2000 px). https://platform.claude.com/docs/en/build-with-claude/vision
- **PDF:** legge testo, tabelle e grafici. Massimo 600 pagine per richiesta (100 sotto 1M di contesto), richiesta fino a 128 MB. https://platform.claude.com/docs/en/build-with-claude/pdf-support
- **Output strutturato:** `output_config.format` con `type: "json_schema"`; in Python `client.messages.parse()` con un modello Pydantic. Niente `minLength`/`maximum`/`oneOf`/ricorsione: per questo i limiti sono nelle description e li controlla `tools/valida.py`. https://platform.claude.com/docs/en/build-with-claude/structured-outputs
- **Audio:** non è tra gli input dell'API, quindi passa prima da Whisper di OpenAI (§8, decisione 6) nel nodo `trascrivi`, e poi prosegue come un file di testo. Le trascrizioni già pronte (.txt, .vtt, .srt) entrano direttamente.

## 4. Backend (`server/`)

```
POST /api/onboarding   { ambiti: ["casa","lavoro",...], descrizione: "testo libero", esistenti: Contesto? }
                       → 200 text/event-stream: eventi "fase" {nome, postit?} … ultimo evento "bozza" {bozza, rimaste}
                       (la bozza sta in schema/bozza.schema.json)
POST /api/ingest       multipart: file[] (max 10), testo, contesto (JSON)
                       → 200 text/event-stream: eventi "fase" {nome, fatto, totale} … ultimo evento "bozza" {bozza}
POST /api/nota         multipart: testo *oppure* audio (uno dei due)
                       → 200 { note: [{titolo, descrizione}], rimaste }  (da 1 a 5; nessun SSE: una chiamata sola)
WS   /api/dettatura    ?cliente=…  (l'id va nell'indirizzo: un WebSocket del browser non porta intestazioni)
                       ← {t:"a", b:"<pcm16 24 kHz in base64>"} i pezzi, {t:"stop"} alla fine
                       → {t:"p"|"f", id, testo} parziale e definitiva, {t:"err", codice}, {t:"fine", motivo}
GET  /api/quota        → { rimaste, totale }
```

- `Contesto` = gruppi esistenti `[{nome, categorie:[nome], titoli:[...] }]`, solo nomi e titoli: serve per non duplicare e per usare i gruppi che ci sono già.
- Identità per la quota: id anonimo generato dall'app (`postit-cliente` in localStorage) + IP. Quota di prova: 3 ingest, 2 onboarding e 10 note per id (una nota costa un centesimo di centesimo di token, mezzo centesimo al minuto di trascrizione: se ne possono fare di più); tetto di spesa globale di €10 al giorno. Superata: 429 con `{rimaste: 0}`.
- CORS solo verso il dominio GitHub Pages e `localhost`. **Il CORS non copre i WebSocket** (non c'è preflight): `/api/dettatura` guarda l'`Origin` a mano e, se non è fra quelli ammessi, chiude con 1008 senza nemmeno aprire il ponte verso OpenAI. Senza, chiunque aprirebbe il ponte dalla propria pagina a spese della nostra chiave.
- **La dettatura è un ponte, non una connessione diretta**: la chiave non arriva mai al browser. Il server gira i pezzi di audio a OpenAI e rimanda indietro solo il testo; non tiene niente, come tutto il resto. Si paga a minuti (`gpt-live-transcribe`, $0,017 al minuto: quasi il triplo di `whisper-1`), quindi la quota conta i secondi di audio, non le chiamate, e la sessione si chiude da sola a `MAX_DETTATURA_SEC` (120). Se il ponte non si apre, l'app ricade sulla registrazione di `/api/nota`.
- Non salvare i file né i testi: elaborazione in memoria, log solo con metadati (tipo, dimensione, durata, token).
- Limiti in ingresso: 10 file, 20 MB totali, PDF fino a 100 pagine, testo incollato fino a 50.000 caratteri. Oltre: 413 con messaggio chiaro. Per l'audio non c'è un limite di durata a parte: lo tiene il limite di peso, e la spesa la ferma `DAILY_BUDGET_EUR`.

### Grafo "carica e riassumi" (LangGraph)

```
prepara ─▶ trascrivi ─▶ estrai (per ogni file, in parallelo) ─▶ raggruppa ─▶ componi ─▶ valida ─┐
                                                                ▲                    │ errori (max 2 giri)
                                                                └────────────────────┘
```

1. **prepara** — riconosce il tipo di ogni file (immagine, PDF, testo, trascrizione, audio), costruisce i blocchi di contenuto, numera i file (0, 1, …): sono gli indici di `fonti` e `immagine` nella bozza.
1-bis. **trascrivi** — le registrazioni vanno a Whisper e tornano testo, **tenendo il loro numero**, così `fonti` continua a puntare alla registrazione. Una che non si trascrive sparisce e le altre proseguono. Senza chiave OpenAI i file audio sono rifiutati in partenza (503). I minuti entrano nel tetto di spesa come i token.
2. **estrai** (`MODEL_FAST`, uno per file) — appunti candidati: `{titolo, descrizione, punti, citazione?, argomento, fonte, immagine_utile: bool}`. `citazione` è una riga copiata esatta dal file (comando, formula, modello).
3. **raggruppa** (`MODEL_MAIN`) — mette insieme i doppioni, decide gruppi e categorie, riusa i gruppi del `Contesto` quando l'argomento combacia.
4. **componi** (`MODEL_MAIN`, output strutturato con `bozza.schema.json`) — scrive la bozza finale. La vista proposta si chiama "Importati – GG/MM" se l'utente non sceglie altro.
5. **valida** — `tools/valida.py` (schema + regole). Con errori torna a **componi** passando l'elenco degli errori; dopo 2 tentativi restituisce la bozza filtrata delle parti non valide.

Eventi di avanzamento per l'interfaccia: `prepara`, `estrai n/N`, `raggruppa`, `componi`, `valida`.

### L'appunto rapido (`/api/nota`)

Nessun grafo: un grafo da un nodo non aggiungerebbe niente.

1. Se arriva una registrazione, va a Whisper (`server/app/audio.py`) e i minuti entrano nel tetto di spesa. Senza chiave OpenAI l'audio è rifiutato in partenza (503).
2. Il testo (scritto o trascritto) va a `MODEL_FAST` con `schemi.NOTA`, `prompts/nota.md` e `max_tokens=1200`: torna `{note: [{titolo, descrizione}]}`. Quasi sempre una sola, ma se nell'appunto ci sono infilate cose davvero separate il modello le divide, fino a cinque (`schemi.MAX_NOTE`): il server butta quelle senza titolo e taglia le altre. Nascono tutte in «Bozze», il gruppo lo scegli tu.
3. Il prompt dice di **non aggiungere niente**: il titolo lo inventa, la descrizione è lo stesso appunto ripulito dagli inciampi del parlato. Se non si capisce di cosa parla, il testo resta com'è e il titolo è generico.
4. Limiti: 2000 caratteri scritti (`MAX_NOTA`), 5 MB di registrazione (`MAX_NOTA_BYTE`, circa cinque minuti di webm). L'app smette comunque di registrare a due minuti.

Lo stick lo costruisce l'app, non il server: titolo, descrizione, nessuna sezione, gruppo e vista "Bozze".

### Grafo onboarding

`profilo` (normalizza ambiti e descrizione) ▶ `genera` (output strutturato) ▶ `valida` (retry come sopra).

## 5. Nell'app

### Onboarding (primo avvio, se non ci sono dati)
- Schermata a tutto schermo, nello stile dell'app: domanda "Per cosa la userai?", interruttori **Casa · Lavoro · Studio · Sport · Vita quotidiana · Altro** (più di uno), campo libero "Raccontami in due righe", pulsante **Crea la mia bacheca**, pulsante secondario **Inizia da zero** (chiude l'onboarding e lascia la bacheca vuota: è la via d'uscita se il server è giù o le prove sono finite).
- Durante la generazione: il pulsante Annulla e un messaggio di stato che dice quanti stick sono già scritti — «Scrivo gli stick (7)». Il numero è vero, non finto: `/api/onboarding` risponde in streaming come `/api/ingest`, e mentre il JSON arriva si contano le chiavi `fonti`, una per stick. Con una chiave propria il flusso non c'è (la chiamata va diritta all'API) e resta «Sto preparando la tua bacheca…».
- Risultato: anteprima (sezione 5.3) → **Sostituisci tutto**.
- Server non raggiungibile o quota finita: messaggio breve, e **Inizia da zero** resta lì per entrare comunque nell'app.

### Carica e riassumi
- Nuovo pulsante in barra: icona a scintilla, etichetta «Carica e riassumi»; sul telefono nel "⋯".
- Pannello: zona di trascinamento + scegli file + incolla testo; elenco dei file con dimensione e ×; casella **I dati forniti vengono letti da modelli di intelligenza artificiale di Anthropic e OpenAI** da spuntare prima di inviare; scelta "Metti in: nuova vista / vista attuale".
- Quota visibile solo come numero: "Prove rimaste: 2".
- Durante: fasi in diretta (eventi SSE), Annulla.
- Risultato: anteprima → **Aggiungi** (non sostituisce mai).

### Anteprima (comune)
- Finestra in sovrimpressione: gruppi con i loro post-it (titolo + descrizione), un interruttore per post-it (tutti accesi), numero totale. Pulsanti: Annulla / Aggiungi (o Sostituisci tutto nell'onboarding).
- Dopo l'import: la vista nuova è attiva e i post-it nuovi si accendono brevemente.

### Convertitore `bozzaToBackup(bozza, files)`
Regole complete in `docs/CONTRATTO-DATI.md` §3. Test con `tests/fixtures/bozza-esempio.json`.

## 6. Privacy e riservatezza
- I file vanno all'API di Claude e le registrazioni a OpenAI: la casella da spuntare li nomina tutti e due, sempre, anche quando non c'è audio. Dirlo solo quando serve avrebbe tenuto la frase più corta, ma fa scoprire a chi carica un audio una cosa che poteva sapere prima.
- **L'appunto rapido fa eccezione alla casella**, perché a ogni giro sarebbe un ostacolo per dieci secondi di scrittura. Al suo posto, due messaggi che si dicono una volta e si zittiscono: **prima** di aprire il microfono, che la registrazione va a OpenAI e il testo a Claude — con Annulla e Detta, quindi il consenso è un gesto esplicito e non implicito; e a appunto fatto, che il testo è passato da Claude. Il pannello resta nudo: solo la casella in cui si scrive. Il resto non cambia: niente contenuti conservati, niente log dei testi.
- Il server non conserva contenuti. Niente analytics sui contenuti.
- Prompt: non inventare persone, aziende o dati personali; niente nomi reali di clienti o progetti negli esempi.
- Da tenere a mente per l'uso personale: niente documenti di lavoro riservati nella versione pubblica.

## 7. Test
- **Convertitore e regole:** test con le bozze in `tests/fixtures/` (valide e volutamente rotte).
- **Interfaccia:** Playwright con `page.route("**/api/**")` che risponde con bozze ed eventi finti: onboarding, ingest, quota finita, errore di rete, Annulla.
- **Backend:** pytest sui nodi con risposte LLM registrate; un solo test "dal vivo" opzionale, fuori dalla suite di default.
- La suite esistente (`python tests/run_all.py`) resta verde.

## 8. Decisioni prese (25/11/2026)

1. **Architettura: B, il backend.** L'app chiama `server/`, che tiene la chiave. A ("chiave tua") resta per la Fase 5.
2. **Hosting: Fly.io.** Scelto perché l'account c'era già. La macchina scende a zero quando nessuno la usa e riparte da sola; con `auto_stop_machines = "suspend"` Fly fotografa la RAM e riprende senza riavviare il processo, quindi quota e spesa del giorno di solito sopravvivono a una pausa — ma l'istantanea non è garantita, e a ogni riavvio quei contatori tornano a zero (vedi `server/README.md`). Si paga a consumo: circa 2,19 $ al mese la macchina più piccola, più circa 6 $ al GB di RAM in più; ferma o sospesa si paga solo il disco, circa 0,15 $ al GB al mese. Di un tetto alla durata di una singola richiesta Fly non parla: se l'SSE di un caricamento lungo venisse tagliato, si vedrebbe nei log. Prima qui c'era Google Cloud Run, scelto quando non sapevamo di avere Fly: la sua guida resta nella storia di git (`git show e5b340d`). Scartato Render: da piano gratuito si spegne dopo 15 minuti di inattività e ci mette circa un minuto a ripartire, troppo per un link pubblico.
3. **Prova: `QUOTA_INGEST=3`, `QUOTA_ONBOARDING=2`, `DAILY_BUDGET_EUR=10`.** Conti sui prezzi di novembre 2026 (Haiku 5.5 $0,10 / $0,50 per milione di token, Sonnet 5.5 $2 / $10): un onboarding sta sotto il centesimo, un "carica e riassumi" con qualche file sta fra 5 e 25 centesimi. Nel caso peggiore una persona costa circa 80 centesimi, quindi €10 coprono una giornata normale. Superato il tetto: 429, l'app lo dice e offre **Inizia da zero**.
4. **Primo avvio: la schermata di onboarding**, con "Inizia da zero" come pulsante secondario (§5). La schermata di per sé non costa niente: si spende solo premendo "Crea la mia bacheca". `docs/DECISIONI-UX.md` aggiornato di conseguenza.
5. **Pulsante: icona a scintilla, etichetta «Carica e riassumi»** (in `TXT`, applicata con `data-ta`). La scintilla si legge come "ci pensa l'AI" e non si confonde con la freccia di Carica, che sta lì accanto.
6. **Audio (Fase 5): Whisper di OpenAI**, circa $0,006 al minuto, il più collaudato sulle lingue diverse dall'inglese. Mezz'ora di registrazione costa quanto un "carica e riassumi". Significa un secondo fornitore e una seconda chiave nel backend: da mettere in conto quando ci si arriva.
7. **"Chiave tua" (Fase 5): solo per l'onboarding.** È una chiamata sola, quindi l'app se la fa da sé senza riscrivere niente. Il "carica e riassumi" resta sul backend: rifare in JavaScript `estrai → raggruppa → componi` vorrebbe dire due strade da tenere allineate, una in Python e una in JS, per una modalità che usano in pochi.
