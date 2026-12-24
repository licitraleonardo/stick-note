# Stick Note

Bacheca di stick in **un solo file HTML**: niente librerie, niente build, niente
server per l'app di base. Viste, gruppi, categorie colorate, stick a sezioni
(testo, elenchi, immagini), disposizione libera. I dati stanno nel browser; un
file JSON lasciato cadere sulla bacheca ci entra dentro.

Con un backend acceso si aggiungono due cose fatte da un agente LLM:

- **Onboarding** — al primo avvio dici per cosa la userai e ti prepara la prima
  bacheca.
- **Carica e riassumi** — carichi testo, PDF, immagini, trascrizioni o
  registrazioni audio e te li trasforma in stick, raggruppati per argomento.
  L'audio passa prima da una trascrizione, perché l'API di Claude non lo legge.

In mezzo c'è sempre un'anteprima: scegli cosa tenere, e niente entra senza che
tu l'abbia visto.

## Provarla

Apri `dist/stick-note.html` nel browser (meglio in una finestra in incognito,
per vedere il primo avvio con l'esempio). Senza backend configurato l'app
funziona tutta, meno le due funzioni con l'agente.

## Com'è fatta

| | |
|---|---|
| `app/stick-note.html` | l'app: HTML, CSS e JS in un file solo |
| `dist/` | i file pubblicati, generati da `demo/make_demo.py`: non si toccano a mano |
| `schema/` | il contratto dei dati: il salvataggio e la bozza che produce l'agente |
| `tools/valida.py` | le regole, usate dall'app, dai test e dal backend |
| `server/` | il backend (FastAPI + LangGraph), con il suo [README](server/README.md) |
| `docs/` | specifiche, decisioni di interfaccia, contratto dati, piano a fasi |

L'agente non scrive mai il formato interno: produce una **bozza** secondo
`schema/bozza.schema.json`, e un convertitore dentro l'app la trasforma in un
salvataggio vero. Così la parte che decide gli identificativi, le misure e le
immagini è deterministica e si prova senza AI.

Il backend serve solo a tenere la chiave dell'API fuori dall'HTML pubblicato e
a offrire qualche prova gratuita con un tetto di spesa. L'indirizzo si mette in
`data-api` sull'`<html>`: vuoto significa nessun backend.

## Test

```
pip install -r requirements-dev.txt
playwright install chromium
python tests/run_all.py
```

Con un Chrome già installato, invece di scaricare Chromium:

```
CHROME=/percorso/chrome python tests/run_all.py
```

Su Windows, in PowerShell:

```
$env:CHROME = "C:\Program Files\Google\Chrome\Application\chrome.exe"
python tests/run_all.py
```

Lancia anche i test del backend, se le sue dipendenze sono installate
(`pip install -r server/requirements-dev.txt`). **Nessun test chiama l'API
vera**: le risposte del modello sono registrate, quindi la suite non costa
niente.

## Usarla con la tua chiave

Dal menu "⋯" → **Chiave tua** si incolla una chiave dell'API di Claude: da quel
momento "Crea una bacheca" chiama l'API direttamente, senza backend e senza
limiti di prova. La chiave resta in `localStorage` del tuo browser e va solo a
`api.anthropic.com`.

Due cose da sapere: Anthropic consiglia comunque di passare da un backend, e le
organizzazioni con zero data retention ricevono 401 anche così. Il "carica e
riassumi" resta sul backend.

## Pubblicarla

C'è un workflow (`.github/workflows/pages.yml`) che a ogni push su `main`
prende `dist/stick-note.html`, lo chiama `index.html` e lo mette su GitHub
Pages. Su github.com va fatto una volta sola:

1. **Settings → Pages → Source: GitHub Actions.**
2. Facoltativo: **Settings → Secrets and variables → Actions → Variables**,
   nuova variabile `API_URL` con l'indirizzo del backend. Senza, il sito
   funziona lo stesso e restano fuori solo onboarding e carica e riassumi.

Prima di pubblicare il workflow controlla che `dist/` non sia vecchio
(`tools/dist_fresco.py`): se qualcuno ha cambiato `app/stick-note.html` senza
rilanciare `demo/make_demo.py`, si ferma invece di mettere online l'app di
ieri. Lo stesso controllo si può lanciare a mano.

La cartella `docs/` non si può usare come sorgente di Pages: lì ci sono le
specifiche, non il sito.

## Ricostruire l'esempio

`python demo/make_demo.py` riparte dai pacchetti di testo, aggiunge viste,
disposizioni e diagrammi, e rigenera `dist/`.

## Lavorarci con Claude Code

Avvia Claude Code in questa cartella: legge `CLAUDE.md` da solo. Il piano a
fasi è in `docs/PIANO.md`.

## Licenza

MIT: vedi [LICENSE](LICENSE). Usalo, cambialo, pubblicalo; non c'è nessuna
garanzia.
