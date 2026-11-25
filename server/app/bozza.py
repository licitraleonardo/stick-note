"""Schema della bozza, validazione e potatura.

Le regole stanno in tools/valida.py: qui non si riscrivono, si richiamano, così
l'app, i test e il backend seguono per forza le stesse.
"""
import json, pathlib, sys

RADICE = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RADICE / "tools"))
import jsonschema
import valida as V                                        # noqa: E402

PALETTE = V.PALETTE
SCHEMA = json.loads((RADICE / "schema" / "bozza.schema.json").read_text(encoding="utf-8"))

def schema_per_api():
    """Lo schema come lo vuole output_config.format: senza le chiavi di testata."""
    return {k: v for k, v in SCHEMA.items() if k not in ("$schema", "$id", "title")}

def errori(b):
    """Elenco dei problemi: prima lo schema, poi le regole che lo schema non esprime."""
    try:
        jsonschema.validate(b, SCHEMA)
    except jsonschema.ValidationError as e:
        return [f"schema: {e.message} in {'/'.join(map(str, e.absolute_path))}"]
    return V.regole_bozza(b)

def _lista(x):
    return x if isinstance(x, list) else []

def _testo(x, n):
    return str(x if isinstance(x, str) else "").strip()[:n]

def _categorie(g):
    cats, colori, nomi = [], set(), set()
    for c in _lista(g.get("categorie"))[:6]:
        if not isinstance(c, dict): continue
        nome = _testo(c.get("nome"), 24)
        if not nome or nome.lower() == "nota" or nome.lower() in nomi: continue
        col = c.get("colore") if isinstance(c.get("colore"), str) else ""
        if col not in PALETTE or col in colori:            # colore fuori palette o già usato
            libero = [p for p in PALETTE if p not in colori]
            if not libero: continue
            col = libero[0]
        colori.add(col); nomi.add(nome.lower())
        cats.append({"nome": nome, "colore": col})
    return cats

def _sezioni(p):
    out = []
    for s in _lista(p.get("sezioni"))[:5]:
        if not isinstance(s, dict): continue
        tipo, titolo = s.get("tipo"), _testo(s.get("titolo"), 60)
        if tipo == "immagine":
            i = s.get("immagine")
            if isinstance(i, int) and not isinstance(i, bool) and i >= 0:
                out.append({"tipo": tipo, "titolo": titolo, "testo": "", "immagine": i})
        elif tipo in ("testo", "codice"):
            testo = s.get("testo") if isinstance(s.get("testo"), str) else ""
            if testo.strip():
                out.append({"tipo": tipo, "titolo": titolo, "testo": testo, "immagine": -1})
    return out

def pota(b):
    """Toglie le parti che non rispettano le regole, così quello che resta è valido.

    È la via d'uscita quando il modello sbaglia anche dopo i tentativi: meglio una
    bacheca più piccola che un errore in faccia a chi sta provando l'app.
    """
    if not isinstance(b, dict): return {"gruppi": [], "viste": []}
    gruppi, visti = [], set()
    for g in _lista(b.get("gruppi"))[:6]:
        if not isinstance(g, dict): continue
        nome = _testo(g.get("nome"), 30)
        if not nome or nome.lower() in visti: continue
        cats = _categorie(g)
        nomi_cat = [c["nome"] for c in cats]
        postit, titoli = [], set()
        for p in _lista(g.get("postit")):
            if not isinstance(p, dict): continue
            tit = _testo(p.get("titolo"), 40)
            if not tit or tit.lower() in titoli: continue
            sez = _sezioni(p)
            if not sez: continue
            titoli.add(tit.lower())
            cat = _testo(p.get("categoria"), 24)
            postit.append({"titolo": tit, "descrizione": _testo(p.get("descrizione"), 90),
                           "categoria": cat if cat in nomi_cat else "", "sezioni": sez,
                           "fonti": [i for i in _lista(p.get("fonti")) if isinstance(i, int) and not isinstance(i, bool)]})
        if not postit: continue                            # un gruppo vuoto non serve a nessuno
        visti.add(nome.lower())
        gruppi.append({"nome": nome, "categorie": cats, "postit": postit})

    nomi = [g["nome"] for g in gruppi]
    viste, dentro = [], set()
    for v in _lista(b.get("viste"))[:4]:
        if not isinstance(v, dict): continue
        gs = []
        for n in _lista(v.get("gruppi")):
            k = _testo(n, 30).lower()
            for vero in nomi:
                if vero.lower() == k and vero not in gs: gs.append(vero)
        if not gs: continue
        suoi = {p["titolo"].lower(): p["titolo"] for g in gruppi if g["nome"] in gs for p in g["postit"]}
        def titoli_di(lista, quanti):
            out = []
            for t in _lista(lista):
                vero = suoi.get(_testo(t, 40).lower())
                if vero and vero not in out: out.append(vero)
            return out[:quanti]
        viste.append({"nome": _testo(v.get("nome"), 30), "gruppi": gs,
                      "aperti": titoli_di(v.get("aperti"), 2), "ordine": titoli_di(v.get("ordine"), 6)})
        dentro.update(gs)

    fuori = [n for n in nomi if n not in dentro]           # ogni gruppo deve stare in almeno una vista
    if fuori and viste: viste[0]["gruppi"] = viste[0]["gruppi"] + fuori
    elif fuori: viste = [{"nome": fuori[0], "gruppi": fuori, "aperti": [], "ordine": []}]
    return {"gruppi": gruppi, "viste": viste}
