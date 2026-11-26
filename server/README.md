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

Serve un account Google con una carta collegata, la chiave di Anthropic e, per
l'audio, quella di OpenAI. I comandi qui sotto sono su una riga di proposito,
così si copiano anche in PowerShell.

### 1. gcloud

Si scarica da <https://cloud.google.com/sdk/docs/install> (su Windows è un
installatore), poi:

```
gcloud init
```

Fa il login nel browser e chiede quale progetto usare.

### 2. Il progetto

```
gcloud projects create stick-note-TUONOME --name="Stick Note"
gcloud config set project stick-note-TUONOME
gcloud config set run/region europe-west1
```

L'id del progetto è unico al mondo, quindi mettici qualcosa di tuo. Poi
**collega la fatturazione** da <https://console.cloud.google.com/billing>: senza
carta Cloud Run non parte, anche se per un uso come questo resta dentro il piano
gratuito.

### 3. Accendi le API

```
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com
```

`run` è il servizio, `cloudbuild` e `artifactregistry` costruiscono e tengono
l'immagine, `secretmanager` custodisce le chiavi.

### 4. Le chiavi nei segreti

Mai in `--set-env-vars`, mai nel repo. Il modo meno scomodo è dalla console,
<https://console.cloud.google.com/security/secret-manager>: due segreti,
`anthropic-key` e `openai-key`, col valore incollato nel campo. Da riga di
comando, dove `printf` c'è:

```
printf %s "LA-TUA-CHIAVE" | gcloud secrets create anthropic-key --data-file=-
```

`printf` e non `echo`, perché `echo` aggiunge un fine riga e il fine riga
finirebbe dentro la chiave.

La chiave di OpenAI serve solo per le registrazioni: senza, i file audio vengono
rifiutati con un 503 e tutto il resto funziona.

### 5. Un'identità solo per questo servizio

```
gcloud iam service-accounts create stick-note --display-name="Stick Note"
gcloud secrets add-iam-policy-binding anthropic-key --member="serviceAccount:stick-note@TUOPROGETTO.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding openai-key --member="serviceAccount:stick-note@TUOPROGETTO.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
```

Si potrebbe usare l'identità predefinita del progetto e risparmiare tre
comandi, ma allora qualunque altra cosa finisca in quel progetto potrebbe
leggere le chiavi. Visto che questo backend esiste proprio per custodirle, tanto
vale dargli un'identità sua.

### 6. Il deploy

Dalla radice del repo, non da `server/`:

```
gcloud run deploy stick-note --source . --service-account stick-note@TUOPROGETTO.iam.gserviceaccount.com --set-secrets ANTHROPIC_API_KEY=anthropic-key:latest,OPENAI_API_KEY=openai-key:latest --set-env-vars DAILY_BUDGET_EUR=10,ALLOWED_ORIGINS=http://localhost:8000 --min-instances 0 --max-instances 1 --memory 1Gi --timeout 900 --allow-unauthenticated
```

La prima volta ci mette qualche minuto: costruisce l'immagine su Cloud Build.
Alla fine stampa l'indirizzo, tipo
`https://stick-note-xxxxxxx.europe-west1.run.app`.

Perché quei numeri:

| | |
|---|---|
| `--max-instances 1` | la quota sta in memoria: con due istanze ognuna avrebbe la sua e le prove gratis si raddoppierebbero. Per scalare servirebbe un archivio condiviso: il resto del codice parla solo con la classe `Quota`, quindi si cambia lì |
| `--min-instances 0` | a riposo non costa niente; in cambio la prima chiamata dopo una pausa aspetta l'avvio |
| `--memory 1Gi` | i file arrivano in memoria e diventano base64 prima di partire. Con `MAX_BYTE` a 20 MB, 512 MB basterebbero quasi sempre, e quel "quasi" si pagherebbe con un errore a caricamento iniziato |
| `--timeout 900` | un caricamento con una registrazione lunga e dieci file può superare i 5 minuti del valore predefinito, e Cloud Run chiuderebbe la connessione a metà |
| `--allow-unauthenticated` | è un servizio pubblico: a proteggerlo ci sono la quota e il tetto di spesa |

### 7. Vedi se è vivo

```
curl https://IL-TUO-INDIRIZZO/api/salute
```

Deve rispondere `{"ok": true, ..., "chiave": true, "spesa_oggi": 0.0, "tetto": 10.0}`.
`chiave: true` dice che il segreto è arrivato; il valore non viene mai stampato.

### 8. Provalo con l'app, senza pubblicare niente

`ALLOWED_ORIGINS` al passo 6 dice `http://localhost:8000`, quindi l'app servita
da lì parla già col servizio appena messo su:

```
$env:API = "https://IL-TUO-INDIRIZZO"; python tools/pubblica.py sito; python -m http.server 8000 --directory sito
```

Apri <http://localhost:8000>: alla prima apertura esce l'onboarding, e nel menu
`⋯` c'è «Carica e riassumi». Questa è anche la prima volta che qualcuno chiama
l'API davvero, quindi è il momento in cui si scopre se la forma delle richieste
è giusta. Se qualcosa non va, i log stanno qui:

```
gcloud run services logs read stick-note --limit 50
```

### 9. Collegalo al sito pubblicato

Questo passo ha bisogno del repo su GitHub, che ancora non c'è: finché non
c'è, il passo 8 basta e avanza. Quando ci sarà, le due parti si rincorrono —
l'app vuole l'indirizzo del servizio, il servizio vuole il dominio dell'app —
quindi in ordine:

1. su GitHub, **Settings -> Secrets and variables -> Actions -> Variables**:
   crea `API_URL` con l'indirizzo di Cloud Run. Al push successivo il sito
   pubblicato nasce con `data-api` dentro;
2. poi aggiorna il servizio col dominio vero, al posto di localhost:

```
gcloud run services update stick-note --update-env-vars ALLOWED_ORIGINS=https://TUONOME.github.io
```

Senza il secondo passo il browser blocca le chiamate dell'app pubblicata per
CORS, e l'errore si vede solo nella console del browser.

### 10. La seconda rete

Metti un **avviso di budget** sul progetto,
<https://console.cloud.google.com/billing/budgets>. Serve a sapere, non a
fermare: il tetto di Google avvisa e basta. Quello che ferma la spesa davvero è
`DAILY_BUDGET_EUR` qui dentro, che conta token e minuti prima di spenderli.

### Spegnerlo

```
gcloud run services delete stick-note
```

I segreti restano, e si cancellano a parte (`gcloud secrets delete
anthropic-key`). Se togli anche `API_URL` da GitHub, l'app pubblicata torna
quella di prima: funziona da sola, senza le funzioni con l'agente.
