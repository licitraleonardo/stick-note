# -*- coding: utf-8 -*-
"""Gli appunti rapidi: il gruppo flottante in basso a destra.

Il "+" apre il modulo di sempre; l'appunto scritto e quello dettato passano da
/api/nota e nascono nella vista "Bozze". Il server e' finto (page.route) e la
registrazione usa il microfono finto di Chrome: l'API vera non si tocca.
"""
import json, os, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# il microfono finto di Chrome: getUserMedia risolve senza hardware e senza chiedere niente
LAUNCH = {"args": ["--no-sandbox", "--use-fake-device-for-media-capture",
                   "--use-fake-ui-for-media-stream"],
          **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)

def aspetta_pezzi(pg, detto, ms=4000):
    """Chrome manda l'audio finto a pacchetti e il primo a volte tarda: aspetto
    che arrivi invece di fidarmi di una pausa fissa, se no il test fallisce una
    volta su dieci senza che niente sia rotto."""
    return aspetta_pezzi_oltre(pg, detto, 0, ms)

def aspetta_pezzi_oltre(pg, detto, quanti, ms=4000):
    """Come sopra, ma aspetta che i pezzi passino `quanti`: serve dopo una pausa,
    quando l'audio riparte e il primo pacchetto nuovo puo' tardare."""
    for _ in range(int(ms / 100)):
        if detto["pezzi"] > quanti: break
        pg.wait_for_timeout(100)
    return detto["pezzi"]

SENZA_API = "file://" + R + "/dist/stick-note.html?lingua=it"
_src = open(os.path.join(R, "dist", "stick-note.html"), encoding="utf-8").read()
CON_API = os.path.join(tempfile.gettempdir(), "stick-note-nota-api.html")
open(CON_API, "w", encoding="utf-8").write(
    _src.replace('<html lang="it"', '<html data-api="https://backend.esempio.test" lang="it"', 1))
API = "file://" + CON_API + "?lingua=it"

CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Methods": "POST, GET, OPTIONS"}
NOTA = {"titolo": "Chiamare l'idraulico", "descrizione": "Il rubinetto della cucina perde, chiamare l'idraulico domani."}

def titoli(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(e => e.textContent)")
def viste(pg): return pg.evaluate('JSON.parse(localStorage.getItem("postit-viste") || "[]").map(v => v.name)')
def attiva(pg): return pg.locator("#grpName").inner_text()
def miei(pg): return pg.evaluate('JSON.parse(localStorage.getItem("postit-miei") || "[]")')

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)

    def apri(dove=API, stato=200, risposta=None, ponte=True, finale="chiamare l'idraulico",
             taglio="il rubinetto perde"):
        """`ponte` finge il WebSocket della dettatura dal vivo; a False l'app ci
        ricade sulla registrazione di /api/nota, come con un server vecchio.

        Il ponte finto si comporta come il server vero: su `taglia` chiude il turno
        e manda la definitiva, e l'item dopo ha un id nuovo. Un taglio senza audio
        nuovo non produce niente, come la commit a vuoto che il server non gira.
        """
        visti = []
        detto = {"pezzi": 0, "ws": None, "tagli": 0, "tagliato": 0, "item": 1}
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, permissions=["microphone"])
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text
                and "WebSocket connection to" not in m.text     # il ponte che non c'e': e' la prova del ripiego
                and errors.append(m.text))
        def al_server(route):
            if route.request.method == "OPTIONS":
                route.fulfill(status=204, headers=CORS); return
            visti.append(route.request)
            corpo = risposta if risposta is not None else {"note": [NOTA], "rimaste": 9}
            route.fulfill(status=stato, content_type="application/json",
                          headers=CORS, body=json.dumps(corpo, ensure_ascii=False))
        pg.route("https://backend.esempio.test/**", al_server)
        if ponte:
            def al_ponte(ws):
                detto["ws"] = ws
                def manda(t, testo):
                    ws.send(json.dumps({"t": t, "id": "it%d" % detto["item"], "testo": testo},
                                       ensure_ascii=False))
                detto["manda"] = manda
                def dal_browser(m):
                    d = json.loads(m)
                    if d["t"] == "a": detto["pezzi"] += 1
                    elif d["t"] == "taglia":
                        if detto["pezzi"] <= detto["tagliato"]: return   # a vuoto: niente commit
                        detto["tagliato"] = detto["pezzi"]; detto["tagli"] += 1
                        manda("f", taglio); detto["item"] += 1
                    elif d["t"] == "stop":
                        if detto["pezzi"] > detto["tagliato"]: manda("f", finale)
                        ws.close()
                ws.on_message(dal_browser)
            pg.route_web_socket("**/api/dettatura*", al_ponte)
        pg.goto(dove); pg.wait_for_timeout(800)
        pg.click("#obEsempio"); pg.wait_for_timeout(650)   # via l'onboarding del primo avvio
        return ctx, pg, visti, detto

    # ---- il gruppo flottante ----
    ctx, pg, _, detto = apri()
    dentro = pg.evaluate("[...document.querySelectorAll('#fab button')].map(e => e.id)")
    check(f"i tre pulsanti stanno nel gruppo flottante: {dentro}",
          dentro == ["notaBtn", "voceBtn", "addBtn"])
    check("e non nella barra in alto", pg.locator("header #addBtn").count() == 0)
    box = pg.evaluate("(() => { const b = document.getElementById('fab').getBoundingClientRect();"
                      "return [Math.round(innerWidth - b.right), Math.round(innerHeight - b.bottom)]; })()")
    check(f"in basso a destra ({box[0]}px dal bordo destro, {box[1]}px dal basso)",
          box[0] <= 20 and box[1] <= 20)
    sopra = pg.evaluate("(() => { const b = document.getElementById('addBtn').getBoundingClientRect();"
                        "const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);"
                        "return (e.closest('button') || e).id; })()")
    check(f"il «+» non e' coperto da niente (sotto il puntatore c'e' «{sopra}»)", sopra == "addBtn")
    pg.click("#addBtn"); pg.wait_for_timeout(200)
    check("e apre il modulo di sempre", pg.locator("#form.show").count() == 1)
    pg.click("#fCancel"); pg.wait_for_timeout(200)
    ctx.close()

    def detta(pg):
        """Preme il microfono e passa l'avviso su dove va la registrazione, se c'è."""
        pg.click("#voceBtn"); pg.wait_for_timeout(250)
        d = pg.locator("#mBtns button", has_text="Detta")
        if d.count(): d.click()
        pg.wait_for_timeout(250)

    # ---- l'appunto scritto ----
    ctx, pg, visti, detto = apri()
    pg.click("#notaBtn"); pg.wait_for_timeout(300)
    check("l'appunto apre il suo pannello", not pg.locator("#nota").is_hidden())
    dentro = pg.evaluate("[...document.querySelectorAll('#nota .mbox > *')].filter(e => e.offsetParent)"
                         ".map(e => e.tagName + (e.className ? '.' + e.className : ''))")
    check(f"dentro c'è solo la casella e i pulsanti, niente spiegazioni: {dentro}",
          dentro == ["DIV.tin", "DIV.mbtns"])
    tasti = pg.evaluate("[...document.querySelectorAll('#nota .tctl button')].filter(e => e.offsetParent)"
                        ".map(e => e.className.replace('tb ', ''))")
    check(f"a riposo nella casella c'è solo il microfono: {tasti}", tasti == ["mic"])
    ang = pg.evaluate("(() => { const a = document.getElementById('nTesto').getBoundingClientRect(),"
                      " m = document.querySelector('#nota .tctl .mic').getBoundingClientRect();"
                      " return [Math.round(a.right - m.right), Math.round(a.bottom - m.bottom)]; })()")
    check(f"dentro la casella, in basso a destra ({ang[0]}px dal bordo destro, {ang[1]}px dal basso)",
          0 <= ang[0] <= 16 and 0 <= ang[1] <= 16)
    coperto = pg.evaluate("(() => { const a = document.getElementById('nTesto').getBoundingClientRect(),"
                          " e = document.elementFromPoint(a.left + 12, a.bottom - 12);"
                          " return e && e.id; })()")
    check(f"e non copre dove si scrive (in basso a sinistra c'è «{coperto}»)", coperto == "nTesto")
    pg.fill("#nTesto", "il rubinetto della cucina perde")
    pg.click("#nVai"); pg.wait_for_timeout(900)
    check("il pannello si chiude", pg.locator("#nota").is_hidden())
    fatto = pg.locator("#mTxt").inner_text()
    check(f"e lo dice in sovrimpressione: '{fatto}'",
          pg.locator("#modal").is_visible() and "Bozze" in fatto and "Claude" in fatto
          and pg.locator("#mCk").is_visible())
    pg.check("#mCkIn"); pg.locator("#mBtns button").click(); pg.wait_for_timeout(400)
    check(f"lo stick nasce col titolo del server: {titoli(pg)}", NOTA["titolo"] in titoli(pg))
    nuovo = [m for m in miei(pg) if m["k"] == NOTA["titolo"]][0]
    check(f"con la descrizione presa dall'appunto e nessuna sezione: «{nuovo['t'][:30]}…», {nuovo['secs']}",
          nuovo["t"] == NOTA["descrizione"] and nuovo["secs"] == [])
    check(f"in una vista «Bozze», che diventa quella attiva: {viste(pg)} / «{attiva(pg)}»",
          "Bozze" in viste(pg) and attiva(pg) == "Bozze")
    check(f"la vista che c'era prima e' ancora lì: {viste(pg)}", len(viste(pg)) == 2)
    corpo = visti[0].post_data
    check(f"manda il testo a /api/nota ({visti[0].url.split('/')[-1]})",
          visti[0].url.endswith("/api/nota") and "il rubinetto della cucina perde" in corpo)
    check("e l'id anonimo del cliente", bool(visti[0].headers.get("x-stick-note-cliente")))
    # un secondo appunto non crea una seconda vista "Bozze"
    pg.click("#notaBtn"); pg.fill("#nTesto", "comprare il pane"); pg.click("#nVai"); pg.wait_for_timeout(900)
    check("zittito l'avviso, il secondo appunto non apre più nessuna finestra",
          not pg.locator("#modal").is_visible())
    check(f"il secondo appunto riusa la stessa vista: {viste(pg)}",
          len([v for v in viste(pg) if v == "Bozze"]) == 1 and len(visti) == 2)
    ctx.close()

    # ---- un appunto che parla di cose diverse diventa più stick ----
    # prima tornava sempre un solo stick, e tre cose infilate in un appunto finivano
    # schiacciate insieme. Restano tutte in Bozze: il gruppo lo scegli tu
    TRE = [{"titolo": "Idraulico", "descrizione": "chiamarlo domani"},
           {"titolo": "Spesa", "descrizione": "pane e caffè"},
           {"titolo": "Dentista", "descrizione": "spostare l'appuntamento"}]
    ctx, pg, visti, detto = apri(risposta={"note": TRE, "rimaste": 8})
    pg.click("#notaBtn"); pg.wait_for_timeout(250)
    pg.fill("#nTesto", "chiamare l'idraulico, pane e caffè, e spostare il dentista")
    pg.click("#nVai"); pg.wait_for_timeout(800)
    fatto = pg.locator("#mTxt").inner_text()
    check(f"dice quanti stick sono venuti fuori: '{fatto}'",
          pg.locator("#modal").is_visible() and "3 stick" in fatto)
    pg.locator("#mBtns button").click(); pg.wait_for_timeout(250)
    check(f"e nascono tutti e tre in Bozze: {titoli(pg)}",
          sorted(titoli(pg)) == ["Dentista", "Idraulico", "Spesa"] and attiva(pg) == "Bozze")
    check(f"accesi per un attimo, così si vede quali sono ({pg.locator('#grid > .card.nato').count()})",
          pg.locator("#grid > .card.nato").count() == 3)
    check("e nessuno si apre da solo, che coprirebbe la bacheca",
          pg.locator("#grid > .card.open").count() == 0)
    testi = {m["k"]: m["t"] for m in miei(pg)}
    check(f"ognuno con la sua descrizione: {list(testi.values())}",
          testi["Spesa"] == "pane e caffè" and testi["Dentista"] == "spostare l'appuntamento")
    ctx.close()

    # ---- Escape, e il pannello che non manda niente a vuoto ----
    ctx, pg, visti, detto = apri()
    pg.click("#notaBtn"); pg.wait_for_timeout(250)
    check("col pannello vuoto «Crea» non manda niente", pg.locator("#nVai").is_enabled())
    pg.click("#nVai"); pg.wait_for_timeout(400)
    check("davvero niente", len(visti) == 0 and not pg.locator("#nota").is_hidden())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    check("Escape chiude il pannello", pg.locator("#nota").is_hidden())
    ctx.close()

    # ---- la dettatura: prima di aprire il microfono dice dove va la registrazione ----
    ctx, pg, visti, detto = apri()
    pg.click("#voceBtn"); pg.wait_for_timeout(300)
    av = pg.locator("#mTxt").inner_text()
    check(f"prima del microfono dice dove va la registrazione: '{av}'",
          pg.locator("#modal").is_visible() and "OpenAI" in av and "Claude" in av
          and pg.locator("#mCk").is_visible())
    check("e si può rinunciare", pg.locator("#mBtns button").first.inner_text() == "Annulla")
    pg.locator("#mBtns button").first.click(); pg.wait_for_timeout(700)
    check("rinunciando, il microfono non si apre",
          "rec" not in (pg.locator("#voceBtn").get_attribute("class") or ""))
    ctx.close()

    # ---- la dettatura dal vivo ----
    ctx, pg, visti, detto = apri()
    detta(pg); pg.wait_for_timeout(1500)
    check("dettando si apre il pannello dell'appunto, con la casella in vista",
          not pg.locator("#nota").is_hidden() and pg.locator("#nTesto").is_visible())
    tasti = pg.evaluate("[...document.querySelectorAll('#nota .tctl button')].filter(e => e.offsetParent)"
                        ".map(e => e.className.replace('tb ', ''))")
    check(f"il microfono lascia il posto a pausa e invio: {tasti}", tasti == ["pau", "go"])
    check("e il pallino dice che registra", pg.locator("#nota .tctl .reco").is_visible())
    check(f"i pezzi di audio partono davvero ({aspetta_pezzi(pg, detto)})", detto["pezzi"] > 0)
    sec = pg.locator("#nota .dsec").inner_text()
    check(f"e i secondi si contano nel pannello: «{sec}»", sec.startswith("0:"))
    # il parziale compare nella casella mentre parli
    detto["ws"].send(json.dumps({"t": "p", "id": "it1", "testo": "il rubinetto"}))
    pg.wait_for_timeout(400)
    check(f"il testo compare nella casella mentre parli: '{pg.input_value('#nTesto')}'",
          "il rubinetto" in pg.input_value("#nTesto"))
    pg.screenshot(path=R + "/tests/shots/n1_dettatura.png")
    # pausa
    pg.click("#nota .tb.pau"); pg.wait_for_timeout(200)
    fermi = detto["pezzi"]
    check("in pausa il pulsante lo dice",
          pg.locator("#nota .tb.pau").get_attribute("aria-label") == "Riprendi")
    pg.wait_for_timeout(900)
    check(f"e non parte piu' audio ({fermi} -> {detto['pezzi']})", detto["pezzi"] == fermi)
    fermo = pg.locator("#nota .dsec").inner_text()
    pg.wait_for_timeout(900)
    check(f"i secondi stanno fermi ({fermo} -> {pg.locator('#nota .dsec').inner_text()})",
          pg.locator("#nota .dsec").inner_text() == fermo)
    pg.click("#nota .tb.pau"); pg.wait_for_timeout(900)
    check(f"ripresa, l'audio riparte ({fermi} -> {detto['pezzi']})", detto["pezzi"] > fermi)
    # "Crea" chiude il microfono, aspetta l'ultima trascrizione e manda
    pg.click("#nVai"); pg.wait_for_timeout(2000)
    check("il pannello si chiude", pg.locator("#nota").is_hidden())
    check("la dettatura si spegne",
          "detta" not in pg.evaluate("document.querySelector('#nota .tin').className")
          and "rec" not in (pg.locator("#voceBtn").get_attribute("class") or ""))
    check(f"all'API e' andato il testo, non l'audio ({len(visti)} chiamate)", len(visti) == 1)
    if visti:
        grezzo = (visti[0].post_data_buffer or b"").decode("utf-8", "replace")
        check(f"il testo mandato e' quello trascritto",
              'name="testo"' in grezzo and "idraulico" in grezzo and 'name="audio"' not in grezzo)
    check(f"e lo stick nasce in Bozze: {titoli(pg)}",
          NOTA["titolo"] in titoli(pg) and attiva(pg) == "Bozze")
    ctx.close()

    # ---- il microfono dentro la casella, a pannello gia' aperto ----
    ctx, pg, visti, detto = apri()
    pg.click("#notaBtn"); pg.wait_for_timeout(300)
    pg.click("#nota .tctl .mic"); pg.wait_for_timeout(250)
    av = pg.locator("#mTxt")
    check("la domanda di conferma non finisce sotto il pannello",
          av.is_visible() and pg.evaluate("(() => { const b = document.getElementById('mTxt').getBoundingClientRect();"
                                          "const e = document.elementFromPoint(b.left + 5, b.top + 5);"
                                          "return !!(e && e.closest('#modal')); })()"))
    pg.locator("#mBtns button", has_text="Detta").click(); pg.wait_for_timeout(1200)
    check("e il microfono della casella detta come quello flottante",
          "detta" in pg.evaluate("document.querySelector('#nota .tin').className") and detto["pezzi"] > 0)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
    # e non ti cancella quello che avevi gia' scritto: ci detta in coda
    pg.click("#notaBtn"); pg.wait_for_timeout(250)
    pg.fill("#nTesto", "il rubinetto perde,")
    pg.click("#nota .tctl .mic"); pg.wait_for_timeout(1400)
    check(f"col pannello gia' aperto non cancella niente: '{pg.input_value('#nTesto')}'",
          pg.input_value("#nTesto") == "il rubinetto perde,")
    detto["ws"].send(json.dumps({"t": "p", "id": "it2", "testo": "e anche lo sciacquone"}))
    pg.wait_for_timeout(400)
    check(f"e ci detta in coda: '{pg.input_value('#nTesto')}'",
          pg.input_value("#nTesto") == "il rubinetto perde, e anche lo sciacquone")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
    ctx.close()

    # ---- l'invio dentro la casella fa quello che fa «Crea» ----
    ctx, pg, visti, detto = apri()
    detta(pg); pg.wait_for_timeout(1200)
    detto["ws"].send(json.dumps({"t": "p", "id": "it1", "testo": "il rubinetto"}))
    pg.wait_for_timeout(300)
    check("l'invio dentro la casella è acceso", pg.locator("#nota .tb.go").is_enabled())
    check(f"e si chiama come il pulsante principale: «{pg.locator('#nota .tb.go').get_attribute('aria-label')}»",
          pg.locator("#nota .tb.go").get_attribute("aria-label") == "Crea")
    pg.click("#nota .tb.go"); pg.wait_for_timeout(2000)
    check("premuto, chiude il pannello", pg.locator("#nota").is_hidden())
    check(f"e manda il testo a /api/nota ({len(visti)} chiamate)", len(visti) == 1)
    if visti:
        grezzo = (visti[0].post_data_buffer or b"").decode("utf-8", "replace")
        check("il testo mandato è quello trascritto, non l'audio",
              'name="testo"' in grezzo and "idraulico" in grezzo and 'name="audio"' not in grezzo)
    check(f"lo stick nasce in Bozze: {titoli(pg)}", NOTA["titolo"] in titoli(pg))
    ctx.close()

    # ---- correggendo a mano, la dettatura non ti riscrive sopra ----
    ctx, pg, visti, detto = apri()
    detta(pg); pg.wait_for_timeout(1200)
    detto["ws"].send(json.dumps({"t": "p", "id": "it1", "testo": "il rubinettt"}))
    pg.wait_for_timeout(300)
    pg.fill("#nTesto", "il rubinetto perde")
    detto["ws"].send(json.dumps({"t": "p", "id": "it1", "testo": "o della cucina"}))
    pg.wait_for_timeout(500)
    check(f"quello che hai scritto resta: '{pg.input_value('#nTesto')}'",
          pg.input_value("#nTesto") == "il rubinetto perde")
    check(f"e il turno si taglia, se no tutto il parlato dopo sarebbe scartato ({detto['tagli']} tagli)",
          detto["tagli"] == 1)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
    ctx.close()

    # ---- il turno si chiude da solo ogni tanto, se no il testo arriva alla fine ----
    # Dietro c'e' un servizio che trascrive a turno finito. Senza tagliare,
    # chi parla due minuti non vede niente finche' non smette.
    ctx, pg, visti, detto = apri()
    detta(pg); pg.wait_for_timeout(1200)
    prima = detto["tagli"]
    pg.wait_for_timeout(7000)                 # DETTA_OGNI e' 6 s: uno deve passarci
    dopo = detto["tagli"]
    check(f"parlando, il turno si chiude da solo ({prima} -> {dopo} tagli)", dopo > prima)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
    ctx.close()

    # ---- ma a microfono fermo non si taglia a vuoto: sarebbe un errore ----
    ctx, pg, visti, detto = apri()
    detta(pg); pg.wait_for_timeout(1000)
    pg.click("#nota .tb.pau"); pg.wait_for_timeout(300)     # in pausa: non arriva audio
    fermo = detto["tagli"]
    pg.wait_for_timeout(7000)
    check(f"in pausa il turno non si tocca ({fermo} -> {detto['tagli']} tagli)",
          detto["tagli"] == fermo)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
    ctx.close()

    # ---- pausa, cancello un pezzo, riparto: la dettatura non muore ----
    # era il bug: con turn_detection a null l'item e' uno solo per tutta la sessione,
    # e la prima correzione a mano scartava per sempre tutto quello che veniva dopo
    ctx, pg, visti, detto = apri()
    detta(pg); pg.wait_for_timeout(1200)
    detto["manda"]("p", "il rubinetto perde")
    pg.wait_for_timeout(300)
    pg.click("#nota .tb.pau"); pg.wait_for_timeout(500)
    check(f"in pausa il turno si chiude e il testo diventa definitivo: '{pg.input_value('#nTesto')}'",
          detto["tagli"] == 1 and pg.input_value("#nTesto") == "il rubinetto perde")
    pg.fill("#nTesto", "il rubinetto")                   # cancello un pezzo, in pausa
    pg.wait_for_timeout(300)
    check(f"cancellare in pausa non taglia a vuoto ({detto['tagli']} tagli)", detto["tagli"] == 1)
    fermi = detto["pezzi"]
    pg.click("#nota .tb.pau"); pg.wait_for_timeout(300)
    check(f"ripreso, l'audio riparte ({fermi} -> {aspetta_pezzi_oltre(pg, detto, fermi)})",
          detto["pezzi"] > fermi)
    detto["manda"]("p", "e lo sciacquone")               # item nuovo: prima veniva scartato
    pg.wait_for_timeout(400)
    check(f"e la trascrizione continua, in coda a quello che hai lasciato: '{pg.input_value('#nTesto')}'",
          pg.input_value("#nTesto") == "il rubinetto e lo sciacquone")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
    ctx.close()

    # ---- Escape mentre detta butta via ----
    ctx, pg, visti, detto = apri()
    detta(pg); pg.wait_for_timeout(1000)
    detto["ws"].send(json.dumps({"t": "p", "id": "it1", "testo": "qualcosa"}))
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(900)
    check("Escape mentre detta non manda niente",
          len(visti) == 0 and pg.locator("#nota").is_hidden())
    check("e non crea nessuno stick", "Bozze" not in viste(pg))
    check("il microfono si spegne", "rec" not in (pg.locator("#voceBtn").get_attribute("class") or ""))
    ctx.close()

    # ---- senza ponte si ricade sulla registrazione di prima ----
    ctx, pg, visti, detto = apri(ponte=False)
    detta(pg); pg.wait_for_timeout(1800)
    check("senza ponte parte la registrazione di prima",
          "rec" in (pg.locator("#voceBtn").get_attribute("class") or ""))
    check(f"e lo dice: «{pg.locator('#toast').inner_text()}»",
          "dal vivo" in pg.locator("#toast").inner_text())
    pg.click("#voceBtn"); pg.wait_for_timeout(1800)
    check(f"fermata, la registrazione va a /api/nota ({len(visti)} chiamate)", len(visti) == 1)
    if visti:
        grezzo = (visti[0].post_data_buffer or b"").decode("utf-8", "replace")
        check('manda il file come "audio"', 'name="audio"' in grezzo and "appunto.webm" in grezzo)
    check(f"e lo stick dettato nasce lo stesso: {titoli(pg)}", NOTA["titolo"] in titoli(pg))
    ctx.close()

    # ---- prove finite ----
    ctx, pg, _, detto = apri(stato=429, risposta={"detail": {"rimaste": 0, "motivo": "prove finite"}})
    pg.click("#notaBtn"); pg.fill("#nTesto", "qualcosa"); pg.click("#nVai"); pg.wait_for_timeout(700)
    check(f"quota finita: «{pg.locator('#nStato').inner_text()}»",
          pg.locator("#nStato").inner_text() == "Le prove gratuite sono finite")
    check("e il pannello resta aperto, con quello che avevi scritto",
          not pg.locator("#nota").is_hidden() and pg.input_value("#nTesto") == "qualcosa")
    ctx.close()

    # ---- il server risponde male ----
    ctx, pg, _, detto = apri(stato=500, risposta={"detail": "bum"})
    pg.click("#notaBtn"); pg.fill("#nTesto", "qualcosa"); pg.click("#nVai"); pg.wait_for_timeout(700)
    check(f"500: «{pg.locator('#nStato').inner_text()}»",
          pg.locator("#nStato").inner_text() == "Non è riuscito, puoi riprovare")
    ctx.close()

    # ---- telefono ----
    ctx, pg, _, detto = apri()
    pg.set_viewport_size({"width": 375, "height": 740}); pg.wait_for_timeout(300)
    sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    check(f"telefono: niente scroll orizzontale ({sw} su {cw})", sw <= cw)
    check("e i tre pulsanti ci sono tutti", pg.locator("#fab button:visible").count() == 3)
    ctx.close()

    # ---- senza backend ----
    ctx, pg, _ = b.new_context(viewport={"width": 1280, "height": 900}), None, None
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(SENZA_API); pg.wait_for_timeout(800)
    check("senza backend restano il «+» e nient'altro",
          pg.locator("#fab button:visible").count() == 1 and pg.locator("#addBtn").is_visible())
    ctx.close()
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")
