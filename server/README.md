# server — il backend di Stick Note

FastAPI + LangGraph. Tiene la chiave dell'API di Claude, che non deve mai finire
nell'HTML pubblicato, e offre la prova gratuita con una quota e un tetto di spesa.
Le decisioni che lo riguardano stanno in `docs/SPEC-agenti.md` §8.

Fa l'onboarding e il "carica e riassumi". Manca il pannello di caricamento nell'app.

## Provarlo in locale

```
pip install -r server/requirements-dev.txt
cp server/.env.example server/.env        # e riempi ANTHROPIC_API_KEY
uvicorn server.app.main:app --reload --port 8080
```

Dalla radice del repo, non da `server/`: il codice legge `schema/`, `tools/` e
`prompts/`, che stanno un livello sopra.

Senza chiave il server parte lo stesso: `/api/quota` e `/api/salute` rispondono,
`/api/onboarding` dà 503. Comodo per lavorare sull'app senza spendere.

## Endpoint

| | |
|---|---|
| `POST /api/onboarding` | `{ambiti, descrizione, esistenti?}` → `{bozza, rimaste}` |
| `POST /api/ingest` | multipart (`file` ripetuto, `testo`, `contesto`, `vista`) → SSE |
| `GET /api/quota?tipo=onboarding\|ingest` | `{tipo, rimaste, totale}` |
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

## Metterlo online (Cloud Run)

L'immagine si costruisce dalla **radice del repo**, perché le servono anche
`schema/`, `tools/` e `prompts/`:

```
gcloud run deploy stick-note \
  --source . --region europe-west1 \
  --set-env-vars MODEL_FAST=claude-haiku-5-5,ALLOWED_ORIGINS=https://TUONOME.github.io,DAILY_BUDGET_EUR=10 \
  --set-secrets ANTHROPIC_API_KEY=anthropic-key:latest \
  --min-instances 0 --max-instances 1 --allow-unauthenticated
```

Due cose da sapere:

- **`--max-instances 1` non è un dettaglio.** La quota sta in memoria: con più
  istanze ognuna avrebbe la sua, e le prove gratis si moltiplicherebbero. Se un
  giorno servisse scalare, va messo un archivio condiviso — il resto del codice
  parla solo con la classe `Quota`, quindi si cambia lì.
- **Il tetto di spesa di Google non ferma la spesa**, avvisa e basta. Quello che
  la ferma davvero è `DAILY_BUDGET_EUR` qui dentro. Mettere comunque un avviso
  di budget sul progetto, come seconda rete.

La chiave va in Secret Manager, mai in `--set-env-vars` e mai nel repo.
