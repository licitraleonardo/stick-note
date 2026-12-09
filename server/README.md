# server — il backend di Stick Note

FastAPI + LangGraph. Tiene la chiave dell'API di Claude, che non deve mai finire
nell'HTML pubblicato, e offre la prova gratuita con una quota e un tetto di spesa.
Le decisioni che lo riguardano stanno in `docs/SPEC-agenti.md` §8.

Fa l'onboarding e il "carica e riassumi". Manca il pannello di caricamento nell'app.

## Provarlo in locale

Tutto gira sulla tua macchina, backend compreso: non serve il deploy.

```
pip install -r server/requirements-dev.txt
cp server/.env.example server/.env        # e riempi ANTHROPIC_API_KEY (e OPENAI_API_KEY per l'audio)
uvicorn server.app.main:app --reload --port 8080 --env-file server/.env
```

Dalla radice del repo, non da `server/`: il codice legge `schema/`, `tools/` e
`prompts/`, che stanno un livello sopra.

Poi l'app, in un altro terminale, che deve stare su un'origine http (da
`file://` il browser la blocca sul CORS):

```
API=http://localhost:8080 python tools/pubblica.py sito
python -m http.server 5173 --directory sito
```

e si apre `http://localhost:5173`. Con `ALLOWED_ORIGINS` vuoto il server
accetta gia' `localhost:5173`, `localhost:8000` e `127.0.0.1:8000`, quindi non
c'e' altro da impostare. La 5173 e non la 8000 perche' sulla 8000 capita di
trovarci un server di prova lasciato acceso: due server sulla stessa porta
servono file diversi, e si finisce a provare una copia vecchia senza capire
perche'.

Senza chiave il server parte lo stesso: `/api/quota` e `/api/salute` rispondono,
`/api/onboarding` e `/api/nota` danno 503, `/api/dettatura` si chiude dicendo `senza-chiave`. Comodo per lavorare sull'app senza spendere.

## Endpoint

| | |
|---|---|
| `POST /api/onboarding` | `{ambiti, descrizione, esistenti?}` → SSE: fasi con gli stick scritti, poi `{bozza, rimaste}` |
| `POST /api/ingest` | multipart (`file` ripetuto, `testo`, `contesto`, `vista`) → SSE |
| `POST /api/nota` | multipart (`testo` **oppure** `audio`) → `{note: [{titolo, descrizione}], rimaste}`, da 1 a 5 (`schemi.MAX_NOTE`): un appunto che parla di cose separate diventa più stick. Una risposta sola: è una chiamata a `MODEL_FAST`, non c'è niente da raccontare |
| `WS /api/dettatura?cliente=…` | dettatura dal vivo: un ponte verso la trascrizione in tempo reale di OpenAI. Il browser manda `{t:"a", b:"<pcm16 24 kHz base64>"}`, chiude il turno in corso con `{t:"taglia"}` e la sessione con `{t:"stop"}`; tornano `{t:"p"\|"f", id, testo}`. Il taglio serve perché con `turn_detection` a null l'item è uno solo per tutta la dettatura: il browser lo chiede in pausa e quando correggi la casella a mano, così il pezzo detto fin lì diventa definitivo e le parole dopo nascono su un item nuovo. Un taglio senza audio nuovo non arriva a OpenAI, che risponderebbe con un errore. L'`Origin` è controllato a mano: il CORS non vale per i WebSocket |
| `GET /api/quota?tipo=onboarding\|ingest\|nota\|dettatura` | `{tipo, rimaste, totale}` |
| `GET /api/salute` | `{ok, modello, chiave, spesa_oggi, tetto}` — `chiave` è un sì o un no, mai il valore |

L'app manda il suo id anonimo (`postit-cliente`) nell'intestazione
`X-Stick-Note-Cliente`; la quota è su quell'id più l'IP.

Errori: `429` con `{rimaste: 0}` se le prove sono finite o se il tetto di spesa
del giorno è pieno, `413` se la descrizione è troppo lunga, `503` se manca la
chiave, `502` se il modello non ha prodotto una bozza valida. **Quando qualcosa
va storto la prova non si consuma**: chi sta provando non ci può fare niente, e
contro gli abusi c'è il tetto di spesa.

## I due grafi

### onboarding

```
profilo ─▶ genera ─▶ valida ─┐
             ▲               │ errori (al massimo GIRI_VALIDA giri)
             └───────────────┘
```

- **profilo** tiene solo gli ambiti che esistono, taglia la descrizione e monta i
  due messaggi dal prompt in `prompts/onboarding.md`.
- **genera** chiama `MODEL_FAST` con l'output strutturato di
  `schema/bozza.schema.json`. Al secondo giro gli rimanda la bozza di prima con
  l'elenco preciso degli errori.
- **valida** usa `tools/valida.py`, le stesse regole dei test e dell'app. Dopo
  l'ultimo giro, invece di fallire, **pota** la bozza e tiene solo le parti
  valide: meglio una bacheca più piccola che un errore in faccia.

Un rifiuto del modello, o una risposta troncata, fermano il grafo subito: non
cambiano riprovando e riprovare costerebbe un'altra volta.

### carica e riassumi

```
prepara ─▶ trascrivi ─▶ estrai (un file alla volta, in parallelo) ─▶ raggruppa ─▶ componi ─▶ valida ─┐
                                                                                   ▲                  │ errori
                                                                                   └──────────────────┘
```

I file sono numerati 0, 1, 2… nell'ordine in cui arrivano: sono gli stessi
indici che la bozza usa in `fonti` e `immagine`, e che l'app ritrova nella sua
lista di file. Il testo incollato, se c'è, prende il numero **dopo** l'ultimo
file, così non ruba un indice a nessuno.

- **trascrivi** manda le registrazioni a Whisper di OpenAI, perché l'API di
  Claude non accetta audio. La trascrizione **tiene il numero del file da cui
  viene**, così `fonti` continua a puntare alla registrazione giusta. Senza
  `OPENAI_API_KEY` i file audio sono rifiutati subito con un 503, invece di
  essere scartati in silenzio. I minuti si pagano al minuto e finiscono nello
  stesso tetto di spesa dei token.
- **estrai** legge un file alla volta, in parallelo, con `MODEL_VISION` per PDF
  e immagini (vuoto = `MODEL_FAST`). Un file che il modello rifiuta non ferma
  gli altri. Se da nessun file esce niente, si chiude lì senza pagare
  `raggruppa` e `componi`.
- **raggruppa** e **componi** usano `MODEL_MAIN`.

`/api/ingest` risponde in SSE: eventi `fase` con `{nome, fatto, totale}`, poi un
evento `bozza` oppure `errore`. Se chi ha caricato se ne va o annulla, il grafo
si ferma al nodo successivo: la chiamata già partita finisce (e si paga), le
altre no.

Chi parla con l'API è una funzione sola (`claude.chiedi`): i test le passano al
posto suo una risposta registrata, quindi **la suite non chiama mai l'API vera e
non costa niente**.

## Test

```
python -m pytest server/tests -q
```

Li lancia anche `python tests/run_all.py` insieme al resto, se le dipendenze
sono installate.

## Variabili d'ambiente

Tutte in `server/.env.example`. Quelle che cambiano i soldi: `QUOTA_ONBOARDING` e
`QUOTA_INGEST` (prove gratis a testa), `DAILY_BUDGET_EUR` (tetto al giorno, per
tutti) e `MODEL_VISION`. Limiti in ingresso: `MAX_FILE`, `MAX_BYTE`,
`MAX_TESTO`, `MAX_PAGINE`; oltre, l'endpoint risponde 413 con il motivo.
Il costo è una stima fatta sui token spesi e sui prezzi in `app/costi.py`:
serve a non spendere troppo, non a tenere la contabilità. Se cambiano i
prezzi, si aggiorna quella tabella.

## Metterlo online (Fly.io)

Serve un account su fly.io con una carta collegata, la chiave di Anthropic e,
per l'audio, quella di OpenAI. La configurazione sta in `fly.toml`.

### 1. Il nome dell'app

È unico su tutto Fly, quindi mettici qualcosa di tuo:

```
flyctl apps create stick-note-demo
```

Poi scrivi quel nome in `fly.toml`, alla voce `app`. Qui è già fatto: l'app
`stick-note-demo` esiste dall'8 dicembre 2026, e finché non ci sale una macchina
non costa niente.

Non `flyctl launch`: quello si riscriverebbe `fly.toml` a modo suo, e con esso
la memoria e l'auto-stop che ci servono.

### 2. Le chiavi nei segreti

```
flyctl secrets import
```

Incolli le righe e chiudi con Ctrl+Z e Invio (su Windows; altrove Ctrl+D):

```
ANTHROPIC_API_KEY=la-tua-chiave
OPENAI_API_KEY=la-tua-chiave
```

`import` e non `flyctl secrets set K=valore`, perché quello lascerebbe la chiave
nella cronologia di PowerShell, che è un file sul disco
(`$env:APPDATA\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt`).
Chi preferisce il mouse: le stesse due voci si inseriscono dalla dashboard di
Fly, in Secrets.

La chiave di OpenAI serve solo per le registrazioni: senza, i file audio vengono
rifiutati con un 503 e tutto il resto funziona.

### 3. Il primo deploy

Dalla radice del repo, non da `server/`:

```
flyctl deploy --ha=false
```

**`--ha=false` non è un dettaglio.** Un'app con un servizio HTTP, per Fly, vuole
due macchine; ma la quota sta in memoria, quindi ognuna avrebbe la sua e le
prove gratis si raddoppierebbero. Se ti scappa, `flyctl scale count 1` rimedia.

### 4. Vedi se è vivo

```
flyctl status
curl https://stick-note-demo.fly.dev/api/salute
```

Deve rispondere `{"ok": true, ..., "chiave": true, "spesa_oggi": 0.0, "tetto": 10.0}`.
`chiave: true` dice che il segreto è arrivato; il valore non viene mai stampato.

### 5. Provalo con l'app, senza pubblicare niente

`ALLOWED_ORIGINS` in `fly.toml` elenca `localhost` sulla 5173 e sulla 8000,
quindi l'app servita da lì parla già col servizio appena messo su:

```
$env:API = "https://stick-note-demo.fly.dev"; python tools/pubblica.py sito; python -m http.server 5173 --directory sito
```

Apri <http://localhost:5173>: alla prima apertura esce l'onboarding, e nel menu
`⋯` c'è «Carica e riassumi». Questa è anche la prima volta che qualcuno chiama
l'API davvero, quindi è il momento in cui si scopre se la forma delle richieste
è giusta. I log stanno qui:

```
flyctl logs
```

### 6. Collegalo al sito pubblicato

Questo passo ha bisogno del repo su GitHub, che ancora non c'è: finché non c'è,
il passo 5 basta e avanza. Quando ci sarà, le due parti si rincorrono — l'app
vuole l'indirizzo del servizio, il servizio vuole il dominio dell'app — quindi
in ordine:

1. su GitHub, **Settings -> Secrets and variables -> Actions -> Variables**:
   crea `API_URL` con `https://stick-note-demo.fly.dev`. Al push successivo
   il sito pubblicato nasce con `data-api` dentro;
2. poi in `fly.toml` metti `ALLOWED_ORIGINS = "https://TUONOME.github.io"` e
   rimanda su con `flyctl deploy`.

Senza il secondo passo il browser blocca le chiamate dell'app pubblicata per
CORS, e l'errore si vede solo nella console del browser.

### Quanto costa

La macchina più piccola sta intorno a 2,19 $ al mese, più circa 6 $ al GB per la
RAM in più: il nostro giga fa sui 7 $ al mese **se sta sempre accesa**. Ferma o
sospesa si paga solo il disco, circa 0,15 $ al GB al mese, quindi con
l'auto-stop un'app usata a tratti costa centesimi. I prezzi cambiano: la pagina
di riferimento è <https://fly.io/docs/pricing/>.

Quello che costa davvero sono le chiamate al modello, e lì il freno è
`DAILY_BUDGET_EUR`. Che però va capito bene:

### Il tetto di spesa è in memoria

Quota e spesa del giorno vivono nella memoria del processo (`app/quota.py`). Si
azzerano a mezzanotte UTC, come è giusto, ma anche **ogni volta che la macchina
riparte**: un `flyctl deploy`, un `flyctl secrets set`, una manutenzione di Fly.
`auto_stop_machines = "suspend"` aiuta — Fly fotografa la RAM e riprende dove
era, senza riavviare il processo — ma la documentazione di Fly dice chiaro che
l'istantanea non è garantita.

Quindi il tetto di 10 € al giorno è un freno, non un muro: toglie la voglia a
chi gioca, non ferma chi ci si mette d'impegno. **Il muro vero si mette fuori da
qui**, e conviene metterlo prima di dare il link a qualcuno: un credito piccolo
e senza ricarica automatica sulla console di Anthropic, e lo stesso su quella di
OpenAI. È l'unico limite che un riavvio non può azzerare.

Lo stesso valeva su Cloud Run con `--min-instances 0`: non è un difetto di Fly,
è il prezzo di tenere la quota in memoria invece che in un archivio. Il resto
del codice parla solo con la classe `Quota`, quindi il giorno che servisse
davvero si cambia lì dentro.

### Spegnerlo

```
flyctl apps destroy stick-note-demo
```

Se togli anche `API_URL` da GitHub, l'app pubblicata torna quella di prima:
funziona da sola, senza le funzioni con l'agente.

### Se un giorno servisse Cloud Run

Questa sezione era scritta per Google Cloud Run, con le chiavi su Secret
Manager. Non è stata buttata: `git show e5b340d:server/README.md`.
