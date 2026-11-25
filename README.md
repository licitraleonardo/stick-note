# Postilla

Bacheca di post-it in un solo file HTML: viste, gruppi, categorie colorate, post-it a sezioni (testo, codice, immagini), disposizione libera, salvataggi in JSON. Niente server per l'app di base.

Prossimo passo: **onboarding** e **carica e riassumi** con un agente LLM. Vedi `docs/SPEC-agenti.md`.

## Provarla

Apri `dist/postilla.html` nel browser (meglio in una finestra in incognito per vedere il primo avvio con l'esempio).

## Lavorarci con Claude Code

1. Scompatta il pacchetto in una cartella, per esempio `postilla/`.
2. Dalla cartella: `git init && git add . && git commit -m "Postilla v24 + specifiche agenti"`.
3. Avvia Claude Code nella cartella e incolla come primo messaggio:

```
Leggi CLAUDE.md, docs/DECISIONI-UX.md, docs/SPEC-agenti.md, docs/CONTRATTO-DATI.md e docs/PIANO.md.
Poi lancia python tests/run_all.py e dimmi il risultato.
Partiamo dalla Fase 0 e poi dalla Fase 1: prima mostrami il piano in poche righe.
```

## Test

```
pip install -r requirements-dev.txt
playwright install chromium
python tests/run_all.py
```

## Ricostruire l'esempio

`python demo/make_demo.py` riparte dai pacchetti di testo (`app/postilla.html`, `app/giur_packs.html`, `demo/tirocinio_pack.html`), aggiunge viste, disposizioni e diagrammi, e rigenera `dist/`.
