# Stick Note

Bacheca di post-it in un solo file HTML: viste, gruppi, categorie colorate, post-it a sezioni (testo, codice, immagini), disposizione libera, salvataggi in JSON. Niente server per l'app di base.

Prossimo passo: **onboarding** e **carica e riassumi** con un agente LLM. Vedi `docs/SPEC-agenti.md`.

## Provarla

Apri `dist/stick-note.html` nel browser (meglio in una finestra in incognito per vedere il primo avvio con l'esempio).

## Lavorarci con Claude Code

Avvia Claude Code in questa cartella: legge `CLAUDE.md` da solo. Il piano a fasi
è in `docs/PIANO.md`; la prossima è la Fase 1.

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

## Ricostruire l'esempio

`python demo/make_demo.py` riparte dai pacchetti di testo (`app/stick-note.html`, `app/giur_packs.html`, `demo/tirocinio_pack.html`), aggiunge viste, disposizioni e diagrammi, e rigenera `dist/`.
