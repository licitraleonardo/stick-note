import json, re, copy, sys
from playwright.sync_api import sync_playwright
import os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
SRC = open(H + "app/stick-note.html", encoding="utf-8").read()
PACKRX = r'<script type="text/plain" class="pack"[\s\S]*?</script>\n*'
IMGS = json.load(open(H + "demo/imgs.json", encoding="utf-8"))
sys.path.insert(0, H + "tools")
import prompts as PR
sys.path.insert(0, H + "tools")
import salvataggio as SV

def agente():
    """Prompt e schema per la modalita' "chiave tua".

    Il browser non puo' leggere prompts/ e schema/, quindi la build glieli porta
    dietro: restano scritti in un posto solo e non si sfasano.
    """
    schema = json.load(open(H + "schema/bozza.schema.json", encoding="utf-8"))
    return {"onboarding": PR.sezioni(H + "prompts/onboarding.md"),
            "bozza": {k: v for k, v in schema.items() if k not in ("$schema", "$id", "title")}}

def with_packs(packs):
    blocks = list(re.finditer(PACKRX, SRC)); assert len(blocks) == 3
    return SRC[:blocks[0].start()] + packs + "\n\n" + SRC[blocks[-1].end():]

def export(html_path):
    """Apre la pagina e si riprende i dati che i pacchetti hanno creato.
    Li legge da localStorage: «Salva su file» non c'è più."""
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
        ctx = b.new_context(); pg = ctx.new_page()
        pg.goto("file://" + html_path); pg.wait_for_timeout(600)
        data = SV.leggi(pg); b.close(); return data

def build(base, spec):
    o = copy.deepcopy(base)
    gid = {g["name"]: g["id"] for g in o["gruppi"]}
    keep = set(gid[n] for v in spec["views"] for n in v["groups"])
    o["gruppi"] = [g for g in o["gruppi"] if g["id"] in keep]
    o["categorie"] = [c for c in o["categorie"] if c["grp"] in keep]
    o["miei"] = [m for m in o["miei"] if m["grp"] in keep]
    def mid(k):
        hit = [m for m in o["miei"] if m["k"] == k]; assert len(hit) == 1, (k, len(hit)); return hit[0]
    o["immagini"] = {}
    for k, title, key in spec["images"]:
        iid = "img-" + key
        mid(k)["secs"].append({"type": "text", "title": title, "body": "", "imgs": [{"id": iid, "s": "m"}]})
        o["immagini"][iid] = IMGS[key]
    o["viste"] = []
    for v in spec["views"]:
        lay = {"manual": bool(v.get("order")), "order": [mid(k)["id"] for k in v.get("order", [])],
               "size": {mid(k)["id"]: z for k, z in v.get("size", {}).items()}, "open": [mid(k)["id"] for k in v.get("open", [])]}
        o["viste"].append({"id": v["id"], "name": v.get("name", ""), "sel": ",".join(gid[n] for n in v["groups"]), "lay": lay})
    o["vista"] = spec["views"][0]["id"]
    return o

EX = {"views": [
    {"id": "vprivato", "name": "Università – Privato", "groups": ["Diritto privato", "Latino giuridico"],
     "order": ["Contratto", "Requisiti del contratto", "Pacta sunt servanda", "Fatto illecito"], "open": ["Requisiti del contratto", "Fatto illecito"]},
    {"id": "vcost", "name": "Università – Costituzionale", "groups": ["Diritto costituzionale", "Sigle e citazioni"],
     "order": ["Gerarchia delle fonti"], "open": ["Gerarchia delle fonti"]},
    {"id": "vtirocinio", "name": "Tirocinio", "groups": ["Tirocinio", "Diritto penale", "Casa"],
     "order": ["Pene sostitutive", "Lavoro di pubblica utilità", "Messa alla prova", "Registro ore"], "open": ["Pene sostitutive", "Registro ore"],
     "size": {"Pene sostitutive": {"w": 0.6}}},
    {"id": "vcasa", "name": "Casa", "groups": ["Casa"], "open": ["Carbonara"]}],
  "images": [("Gerarchia delle fonti", "Schema", "piramide"), ("Termini per impugnare", "Schema", "termini")]}

def embed(src, demo, spazio=None):
    blocks = list(re.finditer(PACKRX, src)); assert len(blocks) == 3
    j = json.dumps(demo, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    a = json.dumps(agente(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    out = (src[:blocks[0].start()]
           + '<script type="application/json" id="demo">' + j + '</script>\n'
           + '<script type="application/json" id="agente">' + a + '</script>\n\n'
           + src[blocks[-1].end():])
    if spazio: out = out.replace('<html lang="it" data-theme="light">', '<html lang="it" data-theme="light" data-spazio="' + spazio + '">', 1)
    return out

# 1. esportazione fresca dai pacchetti: giurisprudenza + tirocinio + casa
casa = re.search(r'<script type="text/plain" class="pack" data-name="Casa"[\s\S]*?</script>', SRC).group(0)
packs = open(H + "app/giur_packs.html", encoding="utf-8").read().strip() + "\n\n" + open(H + "demo/tirocinio_pack.html", encoding="utf-8").read().strip() + "\n\n" + casa
open(H + "demo/src_ex.html", "w", encoding="utf-8").write(with_packs(packs))
ex = build(export(H + "demo/src_ex.html"), EX)
# 2. file finali: la tua app e la copia per lei, con lo stesso esempio
open(H + "dist/stick-note.html", "w", encoding="utf-8").write(embed(SRC, ex))
open(H + "dist/stick-note-giurisprudenza.html", "w", encoding="utf-8").write(embed(SRC, ex, "giurisprudenza:"))
json.dump(ex, open(H + "dist/Stick Note esempio.json", "w", encoding="utf-8"), ensure_ascii=False)
print("gruppi", [g["name"] for g in ex["gruppi"]], "post-it", len(ex["miei"]), "viste", [v["name"] for v in ex["viste"]])
