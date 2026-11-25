"""Valida un file Stick Note: un salvataggio v7 o una bozza dell'agente.

Uso: python tools/valida.py FILE.json [FILE2.json ...]
Controlla lo schema (schema/*.schema.json) e le regole che lo schema non esprime.
Esce con 1 se trova errori. Serve sia nei test sia nel backend, dopo la risposta dell'LLM.
"""
import json, os, sys
import jsonschema

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PALETTE = ["#FFF1A8", "#CFF0D8", "#FFD6E0", "#CFE4FF", "#FFDDB8", "#B8EBE3", "#F3D1FF", "#FFC4C4"]


def schema(name):
    return json.load(open(os.path.join(R, "schema", name), encoding="utf-8"))


def regole_bozza(b):
    err, nomi = [], [g["nome"] for g in b["gruppi"]]
    if not 1 <= len(b["gruppi"]) <= 6: err.append(f"gruppi: {len(b['gruppi'])}, servono da 1 a 6")
    if len(set(n.lower() for n in nomi)) != len(nomi): err.append("nomi dei gruppi ripetuti")
    for g in b["gruppi"]:
        if len(g["nome"]) > 30: err.append(f"gruppo '{g['nome']}': nome oltre 30 caratteri")
        cats = [c["nome"] for c in g["categorie"]]
        if len({c["colore"] for c in g["categorie"]}) != len(cats): err.append(f"gruppo '{g['nome']}': colori ripetuti")
        if any(c.lower() == "nota" for c in cats): err.append(f"gruppo '{g['nome']}': 'Nota' è già la categoria predefinita")
        titoli = [p["titolo"] for p in g["postit"]]
        if len(set(t.lower() for t in titoli)) != len(titoli): err.append(f"gruppo '{g['nome']}': titoli ripetuti")
        for p in g["postit"]:
            if len(p["titolo"]) > 40: err.append(f"'{p['titolo']}': titolo oltre 40 caratteri")
            if p["categoria"] and p["categoria"] not in cats: err.append(f"'{p['titolo']}': categoria '{p['categoria']}' non esiste nel gruppo")
            if not 1 <= len(p["sezioni"]) <= 5: err.append(f"'{p['titolo']}': {len(p['sezioni'])} sezioni, servono da 1 a 5")
            for s in p["sezioni"]:
                if s["tipo"] == "immagine" and s["immagine"] < 0: err.append(f"'{p['titolo']}': sezione immagine senza indice")
                if s["tipo"] != "immagine" and not s["testo"].strip(): err.append(f"'{p['titolo']}': sezione vuota")
    in_viste = set()
    if not 1 <= len(b["viste"]) <= 4: err.append(f"viste: {len(b['viste'])}, servono da 1 a 4")
    for v in b["viste"]:
        for n in v["gruppi"]:
            if n not in nomi: err.append(f"vista '{v['nome']}': gruppo '{n}' non esiste")
            in_viste.add(n)
        if len(v["aperti"]) > 2: err.append(f"vista '{v['nome']}': più di 2 post-it aperti")
    for n in nomi:
        if n not in in_viste: err.append(f"gruppo '{n}' non sta in nessuna vista")
    return err


def regole_v7(o):
    err, gid = [], {g["id"] for g in o["gruppi"]}
    cid = {c["id"]: c["grp"] for c in o["categorie"]}
    for m in o["miei"]:
        if m["grp"] not in gid: err.append(f"post-it '{m['k']}': gruppo inesistente")
        if m["cat"] != "mio" and cid.get(m["cat"]) != m["grp"]: err.append(f"post-it '{m['k']}': categoria di un altro gruppo")
        for s in m["secs"]:
            for i in s.get("imgs", []):
                if i["id"] not in o.get("immagini", {}): err.append(f"post-it '{m['k']}': immagine {i['id']} mancante")
    usati = set()
    for v in o["viste"]:
        usati.update(x for x in v["sel"].split(",") if x)
    for g in o["gruppi"]:
        if g["id"] not in usati: err.append(f"gruppo '{g['name']}' non sta in nessuna vista")
    return err


def valida(path):
    o = json.load(open(path, encoding="utf-8"))
    tipo = "v7" if o.get("app") in ("stick-note", "postilla") else "bozza"
    try:
        jsonschema.validate(o, schema("stick-note-v7.schema.json" if tipo == "v7" else "bozza.schema.json"))
    except jsonschema.ValidationError as e:
        return tipo, [f"schema: {e.message} in {'/'.join(map(str, e.absolute_path))}"]
    return tipo, (regole_v7(o) if tipo == "v7" else regole_bozza(o))


if __name__ == "__main__":
    bad = 0
    for p in sys.argv[1:]:
        tipo, err = valida(p)
        print(f"{os.path.basename(p)} ({tipo}): " + ("ok" if not err else f"{len(err)} problemi"))
        for e in err: print("  -", e)
        bad += len(err)
    sys.exit(1 if bad else 0)
