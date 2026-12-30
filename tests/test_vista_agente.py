"""La vista che apparecchia l'agente.

Il pulsante sta sotto la linea, accanto al "+": il "+" fa una vista
vuota da riempire a mano, la scintilla la chiede all'agente. Qui non
chiamiamo nessun agente - la risposta la scriviamo noi, come per tutti
gli altri - e guardiamo quello che l'app ne fa: la vista nasce, si
apre, e se qualcosa va storto lo dice invece di restare ferma.
"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
import json, tempfile
sys.path.insert(0, os.path.join(R, "tests"))
from playwright.sync_api import sync_playwright

results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)

_src = open(os.path.join(R, "dist", "stick-note.html"), encoding="utf-8").read()
CON_API = os.path.join(tempfile.gettempdir(), "stick-note-vista-api.html")
open(CON_API, "w", encoding="utf-8").write(
    _src.replace('<html lang="it"', '<html data-api="https://backend.esempio.test" lang="it"', 1))
DOVE = "file://" + CON_API + "?lingua=it"
SENZA = "file://" + R + "/dist/stick-note.html?lingua=it"

CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Methods": "POST, GET, OPTIONS"}

MIEI = [{"id": "mA%d" % i, "grp": "gA", "cat": "cA", "k": "Stick %d" % i,
         "t": "testo dello stick numero %d" % i, "secs": []} for i in range(6)]
SEMINA = """
localStorage.setItem("postit-gruppi", '[{"id":"gA","name":"Prova"}]');
localStorage.setItem("postit-categorie", '[{"id":"cA","grp":"gA","name":"Roba","color":"#BFD8FF"}]');
localStorage.setItem("postit-miei", %s);
localStorage.setItem("postit-esempi", "4");
""" % json.dumps(json.dumps(MIEI))


def vista_finta(ids):
    """Quello che risponde il server: una vista gia' disposta."""
    pesi = ["grande", "medio"] + ["piccolo"] * 9
    size, pos, order, aperti = {}, {}, [], []
    for i, x in enumerate(ids):
        order.append(x)
        pos[x] = {"c": i % 6, "r": (i // 6) * 20}
        if pesi[i] != "piccolo":
            aperti.append(x)
            size[x] = {"w": 0.5 if pesi[i] == "grande" else 0.33, "h": 400}
    # il server nasconde gli stick del gruppo che non ha scelto: una vista
    # sceglie gruppi, e senza questo ne mostrerebbe sessanta per otto chiesti
    fuori = [m["id"] for m in MIEI if m["id"] not in ids]
    return {"id": "vdalserver", "name": "Esame giovedì", "sel": "gA",
            "lay": {"manual": True, "order": order, "size": size,
                    "open": aperti, "pos": pos, "ord": "mio"},
            "flt": {"g": [], "c": [], "s": fuori, "v": 2}}


with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)

    def apri(dove=DOVE, risposta=None, stato=200, lento=False):
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        # una bacheca gia' piena: col backend e la bacheca vuota l'app apre
        # l'onboarding, che qui coprirebbe tutto. E serve roba vera da
        # mettere nella vista, se no non c'e' niente da apparecchiare.
        ctx.add_init_script(SEMINA)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text
              and errors.append(m.text))
        viste = []

        def rispondi(route):
            if route.request.method == "OPTIONS":
                return route.fulfill(status=204, headers=CORS)
            viste.append(route.request)
            if lento:
                return                                   # resta appesa: si vede l'attesa
            route.fulfill(status=stato, headers={**CORS, "content-type": "application/json"},
                          body=json.dumps(risposta if risposta is not None else {}))
        pg.route("**/api/vista", rispondi)
        pg.route("**/api/quanto", lambda r: r.fulfill(
            status=200, headers={**CORS, "content-type": "application/json"},
            body=json.dumps({"dentro": False, "prove": {}, "spesa": {"oggi": 0, "tetto": 50, "finita": False}})))
        pg.goto(dove); pg.wait_for_timeout(700)
        return ctx, pg, viste

    def apriPannello(pg):
        pg.click("#viewBtn"); pg.wait_for_selector("#vPop.show"); pg.wait_for_timeout(150)

    def ids(pg, quanti=4):
        return pg.evaluate(
            "n => JSON.parse(localStorage.getItem('postit-miei')).slice(0, n).map(m => m.id)", quanti)

    def nomi(pg):
        return pg.evaluate("JSON.parse(localStorage.getItem('postit-viste')).map(v => v.name)")

    # ---- il pulsante c'è solo dove c'è un agente ----
    ctx, pg, _ = apri(dove=SENZA)
    apriPannello(pg)
    check("senza backend la scintilla delle viste non c'è", pg.locator("#vagBtn").count() == 0)
    check("ma il «+» sì", pg.locator("#vact #newViewBtn").count() == 1)
    ctx.close()

    QUATTRO = ["mA0", "mA1", "mA2", "mA3"]
    ctx, pg, viste = apri(risposta={"vista": vista_finta(QUATTRO), "costo": 0.0004, "rev": 1})
    apriPannello(pg)
    check("col backend la scintilla c'è, accanto al «+»",
          pg.locator("#vact #vagBtn").count() == 1 and pg.locator("#vact #newViewBtn").count() == 1)
    check(f"e dice «{pg.locator('#vagBtn').inner_text()}»",
          pg.locator("#vagBtn").inner_text() == "Chiedila all'agente")

    # ---- chiedere una vista ----
    pg.click("#vagBtn"); pg.wait_for_timeout(250)
    check("si apre la domanda, col cursore nella casella",
          pg.locator("#vag").is_visible()
          and pg.evaluate("document.activeElement.id") == "vagVal")
    check(f"la domanda è «{pg.locator('#vagTxt').inner_text()}»",
          pg.locator("#vagTxt").inner_text() == "Che vista ti serve?")
    check("e il pannello delle viste si è chiuso", not pg.locator("#vPop.show").count())

    quattro = QUATTRO
    prima = len(nomi(pg))
    pg.fill("#vagVal", "la roba per l'esame di giovedì")
    pg.click("#vagVai"); pg.wait_for_timeout(900)

    check("la domanda si chiude", not pg.locator("#vag").is_visible())
    check(f"la vista è nata: {nomi(pg)}", len(nomi(pg)) == prima + 1 and "Esame giovedì" in nomi(pg))
    check("ed è quella che stai guardando",
          pg.locator("#btitle").inner_text() == "Esame giovedì")
    check(f"una riga dice com'è andata: '{pg.locator('#toast').inner_text()}'",
          "4" in pg.locator("#toast").inner_text())
    corpo = json.loads(viste[-1].post_data) if viste else {}
    check(f"al server è arrivata la richiesta: {corpo}",
          corpo.get("richiesta") == "la roba per l'esame di giovedì")

    # ---- la vista arriva disposta ----
    quanti_aperti = pg.evaluate("document.querySelectorAll('#grid > .card.open').length")
    quanti = pg.evaluate("document.querySelectorAll('#grid > .card').length")
    check(f"mostra i suoi stick e non gli altri del gruppo ({quanti} di 6), "
          f"con i due grandi aperti ({quanti_aperti})",
          quanti == 4 and quanti_aperti == 2)
    v = pg.evaluate("JSON.parse(localStorage.getItem('postit-viste')).find(v => v.name === 'Esame giovedì')")
    check("l'ordine e le posizioni sono quelli del server",
          v["lay"]["ord"] == "mio" and len(v["lay"]["pos"]) == 4 and v["lay"]["order"] == quattro)
    check("l'id però lo rifà l'app: due viste con lo stesso id non si aprirebbero",
          v["id"] != "vdalserver" and v["id"].startswith("v"))
    check("ed è una vista come le altre: si butta",
          pg.locator("#vlist .vrow.on [data-vdel]").count() == 1)
    ctx.close()

    # ---- quando non c'è niente che c'entri ----
    ctx, pg, _ = apri(risposta={"detail": "nessuno degli stick scelti esiste"}, stato=422)
    apriPannello(pg); pg.click("#vagBtn"); pg.wait_for_timeout(200)
    quante = len(nomi(pg))
    pg.fill("#vagVal", "ricette di cucina"); pg.click("#vagVai"); pg.wait_for_timeout(700)
    check(f"lo dice invece di restare ferma: '{pg.locator('#vagStato').inner_text()}'",
          pg.locator("#vagStato").inner_text() == "Non ho trovato niente che c'entri")
    check("la domanda resta aperta, così puoi riprovare", pg.locator("#vag").is_visible())
    check("e nessuna vista è nata", len(nomi(pg)) == quante)
    ctx.close()

    # ---- quando il server sta male ----
    ctx, pg, _ = apri(risposta={"detail": "rotto"}, stato=502)
    apriPannello(pg); pg.click("#vagBtn"); pg.wait_for_timeout(200)
    pg.fill("#vagVal", "qualcosa"); pg.click("#vagVai"); pg.wait_for_timeout(700)
    check(f"una riga che non dà la colpa a te: '{pg.locator('#vagStato').inner_text()}'",
          pg.locator("#vagStato").inner_text() == "Non ce l'ho fatta, riprova")
    check("e il pulsante torna premibile", not pg.locator("#vagVai").is_disabled())
    ctx.close()

    # ---- mentre lavora ----
    ctx, pg, _ = apri(lento=True)
    apriPannello(pg); pg.click("#vagBtn"); pg.wait_for_timeout(200)
    pg.fill("#vagVal", "aspetta"); pg.click("#vagVai"); pg.wait_for_timeout(400)
    check(f"si vede che sta lavorando: '{pg.locator('#vagVai').inner_text()}'",
          pg.locator("#vagVai").inner_text() == "Guardo i tuoi stick…")
    check("e non si può chiedere due volte",
          pg.locator("#vagVai").is_disabled() and pg.locator("#vagVal").is_disabled())
    pg.click("#vagChiudi"); pg.wait_for_timeout(250)
    check("«Annulla» chiude e lascia perdere", not pg.locator("#vag").is_visible())
    ctx.close()

    # ---- la casella vuota non chiama nessuno ----
    ctx, pg, viste = apri()
    apriPannello(pg); pg.click("#vagBtn"); pg.wait_for_timeout(200)
    pg.click("#vagVai"); pg.wait_for_timeout(400)
    check("senza scrivere niente non parte nessuna richiesta", len(viste) == 0)
    pg.fill("#vagVal", "con invio si parte"); pg.press("#vagVal", "Enter"); pg.wait_for_timeout(500)
    check("e l'invio vale come il pulsante", len(viste) == 1)
    ctx.close()

    b.close()

print("\n".join(results))
print("ERRORI:", errors or "nessuno")
print(f"test_vista_agente: {sum(1 for r in results if r.startswith('OK'))} ok, "
      f"{sum(1 for r in results if r.startswith('FAIL'))} fail")
