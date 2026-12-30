"""La schermata di onboarding, con /api/onboarding intercettato: l'API vera non si tocca.

L'onboarding compare solo dove c'è un backend configurato (data-api sull'<html>).
Senza, l'app resta com'era: l'ultimo test lo verifica.
"""
import json, os, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def voceMenu(pg, m):
    """I comandi della bacheca stanno nel menu ⋯, non più uno per uno nella barra."""
    pg.click("#menuBtn"); pg.wait_for_timeout(200); pg.click("#menu [data-m=" + m + "]")

def check(n, c): results.append(("OK " if c else "FAIL ") + n)

def aspetta_pezzi(pg, detto, ms=4000):
    """Chrome manda l'audio finto a pacchetti e il primo a volte tarda: aspetto
    che arrivi invece di fidarmi di una pausa fissa, se no il test fallisce una
    volta su dieci senza che niente sia rotto."""
    for _ in range(int(ms / 100)):
        if detto["pezzi"] > 0: break
        pg.wait_for_timeout(100)
    return detto["pezzi"]

BOZZA = json.load(open(os.path.join(R, "tests", "fixtures", "bozza-esempio.json"), encoding="utf-8"))
DIST = "file://" + R + "/dist/stick-note.html?lingua=it"

# una copia della build con il backend configurato: è l'unica differenza
_src = open(os.path.join(R, "dist", "stick-note.html"), encoding="utf-8").read()
CON_API = os.path.join(tempfile.gettempdir(), "stick-note-con-api.html")
open(CON_API, "w", encoding="utf-8").write(
    _src.replace('<html lang="it"', '<html data-api="https://api.esempio.test" lang="it"', 1))

def sse(*eventi):
    """Il corpo che manda il backend vero: eventi "fase" e poi "bozza"."""
    return "".join("event: %s\ndata: %s\n\n" % (n, json.dumps(d, ensure_ascii=False)) for n, d in eventi)

def rows(pg): return pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => (r.classList.contains('on') ? '*' : '') + r.querySelector('#grpName, .vbtn').textContent)")
def carte(pg): return pg.locator("#grid > .card").count()
def pulsanti(pg): return pg.evaluate("[...document.querySelectorAll('#pBtns button')].map(e => e.textContent)")

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)

    def apri(risposta=None, stato=200, rompi=False, tieni=None, ponte=False):
        """Apre l'app col backend finto. risposta=None e tieni: la richiesta resta appesa.
        ponte: finge anche il WebSocket della dettatura dal vivo."""
        ctx = b.new_context(viewport={"width":1280,"height":900},
                            permissions=["microphone"] if ponte else [])
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        # il 429 e il server giù li provochiamo noi: il browser li segnala in console,
        # ma non sono errori dell'app. Qui l'unica rete che c'è è l'API finta.
        pg.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text
              and errors.append(m.text))
        viste = []
        if ponte:
            def al_ponte(ws):
                detto["ws"] = ws
                def dal_browser(m):
                    d = json.loads(m)
                    if d["t"] == "a": detto["pezzi"] += 1
                    elif d["t"] == "stop":
                        ws.send(json.dumps({"t": "f", "id": "it1", "testo": "tirocinio in tribunale"},
                                           ensure_ascii=False))
                        ws.close()
                ws.on_message(dal_browser)
            pg.route_web_socket("**/api/dettatura*", al_ponte)
        def gestisci(route):
            viste.append(route.request)
            if tieni is not None: tieni.append(route); return
            if rompi: route.abort(); return
            if stato == 200 and risposta and "bozza" in risposta:
                route.fulfill(status=200, content_type="text/event-stream",
                              headers={"Access-Control-Allow-Origin": "*"},
                              body=sse(("fase", {"nome": "genera"}),
                                       ("fase", {"nome": "genera", "postit": 7}),
                                       ("bozza", risposta)))
                return
            route.fulfill(status=stato, content_type="application/json",
                          headers={"Access-Control-Allow-Origin": "*"},
                          body=json.dumps(risposta if risposta is not None else {}))
        pg.route("**/api/onboarding", gestisci)
        pg.goto("file://" + CON_API + "?lingua=it"); pg.wait_for_timeout(800)
        return ctx, pg, viste

    detto = {"pezzi": 0, "ws": None}

    def scegli_e_crea(pg, ambito="Studio", testo="tirocinio in tribunale"):
        pg.locator("#obAmbiti .chip", has_text=ambito).click()
        pg.fill("#obTesto", testo)
        pg.click("#obCrea"); pg.wait_for_timeout(1100)

    # ---- primo avvio ----
    ctx, pg, _ = apri({"bozza": BOZZA, "rimaste": 1})
    check(f"al primo avvio si apre l'onboarding: '{pg.locator('#obQ').inner_text()}'",
          pg.locator("#ob").is_visible() and pg.locator("#obQ").inner_text() == "Per cosa la userai?")
    ambiti = pg.evaluate("[...document.querySelectorAll('#obAmbiti .chip')].map(e => e.textContent)")
    check(f"i sei ambiti: {ambiti}", ambiti == ["Casa", "Lavoro", "Studio", "Sport", "Vita quotidiana", "Altro"])
    check(f"dietro la bacheca è vuota, niente esempio addosso ({carte(pg)} stick)", carte(pg) == 0)
    check("«Crea la mia bacheca» è spento finché non scegli niente", pg.locator("#obCrea").is_disabled())
    pg.locator("#obAmbiti .chip", has_text="Casa").click()
    check("scelto un ambito, si accende", not pg.locator("#obCrea").is_disabled())
    pg.locator("#obAmbiti .chip", has_text="Casa").click()
    pg.fill("#obTesto", "due righe")
    check("si accende anche solo scrivendo", not pg.locator("#obCrea").is_disabled())
    pg.set_viewport_size({"width": 375, "height": 740}); pg.wait_for_timeout(250)
    sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    check(f"telefono: niente scroll orizzontale ({sw} su {cw})", sw <= cw)
    ctx.close()

    # ---- la strada buona ----
    ctx, pg, viste = apri({"bozza": BOZZA, "rimaste": 1})
    # tengo tutti i messaggi di stato: quello coi post-it passa e se ne va
    pg.evaluate("""() => { window.__stati = []; window.__punti = [];
      new MutationObserver(() => { var e = document.getElementById('obStato');
        window.__stati.push(e.textContent); window.__punti.push(e.querySelectorAll('.pts i').length); })
        .observe(document.getElementById('obStato'), {childList: true, characterData: true, subtree: true}); }""")
    scegli_e_crea(pg)
    stati = pg.evaluate("window.__stati")
    check(f"mentre scrive dice quanti stick: {stati}", "Scrivo gli stick (7)" in stati)
    check("e intanto i tre puntini pulsano accanto al messaggio", 3 in pg.evaluate("window.__punti"))
    check(f"anteprima: {pg.locator('#pTxt').inner_text()}", pg.locator("#prev").is_visible())
    check(f"a bacheca vuota non c'è niente da sostituire: un pulsante solo, {pulsanti(pg)}",
          pulsanti(pg) == ["Annulla", "Crea la bacheca"])
    corpo = json.loads(viste[0].post_data)
    check(f"manda ambiti e descrizione: {corpo['ambiti']}, '{corpo['descrizione']}'",
          corpo["ambiti"] == ["studio"] and corpo["descrizione"] == "tirocinio in tribunale")
    check("manda l'id anonimo del cliente", bool(viste[0].headers.get("x-stick-note-cliente")))
    pg.locator("#pBtns button", has_text="Crea la bacheca").click(); pg.wait_for_timeout(1100)
    check(f"importata: viste {rows(pg)}, {carte(pg)} post-it",
          rows(pg) == ["*Tirocinio", "Casa"] and carte(pg) == 20 and not pg.locator("#ob").is_visible())
    pg.reload(); pg.wait_for_timeout(900)
    check("dopo un ricaricamento l'onboarding non torna", not pg.locator("#ob").is_visible() and carte(pg) == 20)
    ctx.close()

    # ---- annullare l'anteprima non ti lascia con la bacheca vuota ----
    ctx, pg, _ = apri({"bozza": BOZZA, "rimaste": 1})
    scegli_e_crea(pg)
    pg.locator("#pBtns button", has_text="Annulla").click(); pg.wait_for_timeout(500)
    check("Annulla sull'anteprima riporta all'onboarding",
          pg.locator("#ob").is_visible() and not pg.locator("#prev").is_visible() and carte(pg) == 0)
    check("e i puntini se ne sono andati col messaggio",
          pg.locator("#obStato .pts").count() == 0 and pg.locator("#obStato").is_hidden())
    pg.reload(); pg.wait_for_timeout(900)
    check("annullata l'anteprima, al ricaricamento l'onboarding torna: la prova non è bruciata",
          pg.locator("#ob").is_visible() and carte(pg) == 0)
    ctx.close()

    # ---- la seconda bacheca non cancella la prima ----
    ctx, pg, _ = apri({"bozza": BOZZA, "rimaste": 1})
    scegli_e_crea(pg)
    pg.locator("#pBtns button", has_text="Crea la bacheca").click(); pg.wait_for_timeout(1100)
    ids_prima = pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.id)")
    voceMenu(pg, "onboarding"); pg.wait_for_timeout(300)
    check("«Riempi questa bacheca» riapre l'onboarding", pg.locator("#ob").is_visible())
    # con degli stick da qualche parte la via d'uscita è tornarci, non «iniziare da
    # zero»: con due pulsanti che vanno avanti sembrava di aver perso la bacheca
    check(f"e la via d'uscita dice «{pg.locator('#obEsempio').inner_text()}»",
          pg.locator("#obEsempio").inner_text() == "Torna alla bacheca")
    pg.click("#obEsempio"); pg.wait_for_timeout(400)
    check(f"che riporta alla bacheca di prima, intatta ({carte(pg)} stick)",
          not pg.locator("#ob").is_visible() and carte(pg) > 0)
    check("senza spiegare niente: il comando l'hai appena usato",
          not pg.locator("#modal").is_visible()
          and "in alto a destra" not in pg.locator("#toast").inner_text()
          and pg.locator("#menuBtn.indica").count() == 0)
    voceMenu(pg, "onboarding"); pg.wait_for_timeout(300)
    scegli_e_crea(pg, ambito="Casa", testo="la spesa e le bollette")
    check(f"con la bacheca piena compaiono tutte e tre le scelte: {pulsanti(pg)}",
          pulsanti(pg) == ["Annulla", "Aggiungi a quelli che ho", "Sostituisci tutto"])
    forte = pg.evaluate("[...document.querySelectorAll('#pBtns button')].find(e => e.className === 'strong').textContent")
    check(f"e la scelta forte è quella che non cancella: «{forte}»", forte == "Aggiungi a quelli che ho")
    pg.locator("#pBtns button", has_text="Aggiungi a quelli che ho").click(); pg.wait_for_timeout(1100)
    ids_dopo = pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.id)")
    check(f"«Aggiungi» conserva i {len(ids_prima)} stick di prima ({len(ids_dopo)} in tutto)",
          all(i in ids_dopo for i in ids_prima) and len(ids_dopo) > len(ids_prima))
    ctx.close()

    # ---- «Sostituisci tutto» dice cosa cancella, e vuole un secondo clic ----
    ctx, pg, _ = apri({"bozza": BOZZA, "rimaste": 1})
    scegli_e_crea(pg)
    pg.locator("#pBtns button", has_text="Crea la bacheca").click(); pg.wait_for_timeout(1100)
    prima = carte(pg)
    voceMenu(pg, "onboarding"); pg.wait_for_timeout(300)
    scegli_e_crea(pg, ambito="Casa", testo="la spesa e le bollette")
    pg.locator("#pBtns button", has_text="Sostituisci tutto").click(); pg.wait_for_timeout(200)
    avviso = pg.locator("#pTxt").inner_text()
    check(f"il primo clic avverte invece di cancellare: '{avviso}'",
          "Cancella quello che hai adesso" in avviso and str(prima) in avviso
          and pg.locator("#prev").is_visible())
    check("e il pulsante chiede conferma",
          pg.evaluate("[...document.querySelectorAll('#pBtns button')].map(e => e.textContent)")[-1] == "Conferma")
    pg.locator("#pBtns button", has_text="Conferma").click(); pg.wait_for_timeout(1100)
    check(f"il secondo clic sostituisce davvero ({carte(pg)} stick)",
          carte(pg) > 0 and pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).length") == carte(pg))
    ctx.close()

    # ---- «Inizia da zero»: la via d'uscita ----
    ctx, pg, viste = apri({"bozza": BOZZA, "rimaste": 1})
    check(f"il pulsante dice «{pg.locator('#obEsempio').inner_text()}»",
          pg.locator("#obEsempio").inner_text() == "Inizia da zero")
    pg.click("#obEsempio"); pg.wait_for_timeout(400)
    check("niente finestra da chiudere", not pg.locator("#modal").is_visible())
    riga = pg.locator("#toast").inner_text()
    check(f"una riga sola dice dov'è il comando: '{riga}'",
          pg.locator("#toast.show").count() == 1 and "in alto a destra" in riga)
    check("e il menu lampeggia, così la riga indica una cosa che vedi",
          "indica" in (pg.locator("#menuBtn").get_attribute("class") or ""))
    check(f"porta a una bacheca vuota ({carte(pg)} stick, viste {rows(pg)})",
          not pg.locator("#ob").is_visible() and carte(pg) == 0)
    check("con la carta «+ Stick» per il primo",
          pg.locator("#grid .start button .k").inner_text() == "+ Stick")
    check("e non chiama il server", len(viste) == 0)
    pg.reload(); pg.wait_for_timeout(900)
    check("e l'onboarding non torna", not pg.locator("#ob").is_visible() and carte(pg) == 0)
    ctx.close()

    # ---- sul telefono è uguale: il comando sta nel menu anche lì ----
    ctx, pg, _ = apri({"bozza": BOZZA, "rimaste": 1})
    pg.set_viewport_size({"width": 375, "height": 740}); pg.wait_for_timeout(250)
    pg.click("#obEsempio"); pg.wait_for_timeout(400)
    check("sul telefono nessun pulsante della barra", not pg.locator("#creaBtn").is_visible())
    check("e lampeggia il menu ⋯",
          "indica" in (pg.locator("#menuBtn").get_attribute("class") or ""))
    check(f"e la riga è la stessa: '{pg.locator('#toast').inner_text()}'",
          pg.locator("#toast.show").count() == 1)
    pg.wait_for_timeout(2900)
    check("passato un attimo, il pulsante torna normale",
          "indica" not in (pg.locator("#menuBtn").get_attribute("class") or ""))
    ctx.close()

    # ---- quota finita ----
    ctx, pg, _ = apri({"rimaste": 0, "motivo": "prove finite"}, stato=429)
    scegli_e_crea(pg)
    check(f"quota finita: '{pg.locator('#obStato').inner_text()}'",
          pg.locator("#obStato").inner_text() == "Le prove gratuite sono finite")
    check("e «Inizia da zero» resta la via d'uscita", pg.locator("#obEsempio").is_visible() and pg.locator("#ob").is_visible())
    ctx.close()

    # ---- il server risponde, ma male ----
    ctx, pg, _ = apri({"detail": "generazione non riuscita"}, stato=502)
    scegli_e_crea(pg)
    check(f"502: '{pg.locator('#obStato').inner_text()}'",
          pg.locator("#obStato").inner_text() == "Non è riuscito, puoi riprovare")
    ctx.close()

    # ---- il flusso parte e poi va storto ----
    ctx, pg, _ = apri()
    pg.unroute("**/api/onboarding")
    pg.route("**/api/onboarding", lambda r: r.fulfill(
        status=200, content_type="text/event-stream", headers={"Access-Control-Allow-Origin": "*"},
        body=sse(("fase", {"nome": "genera"}), ("errore", {"codice": "rifiuto"}))))
    scegli_e_crea(pg)
    check(f"evento errore: '{pg.locator('#obStato').inner_text()}'",
          pg.locator("#obStato").inner_text() == "Non è riuscito, puoi riprovare"
          and pg.locator("#ob").is_visible())
    ctx.close()

    # ---- server irraggiungibile ----
    ctx, pg, _ = apri(rompi=True)
    scegli_e_crea(pg)
    check(f"server giù: '{pg.locator('#obStato').inner_text()}'",
          pg.locator("#obStato").inner_text() == "Il server non risponde" and pg.locator("#obEsempio").is_visible())
    ctx.close()

    # ---- Annulla mentre sta generando ----
    appese = []
    ctx, pg, _ = apri(tieni=appese)
    pg.locator("#obAmbiti .chip", has_text="Sport").click()
    pg.click("#obCrea"); pg.wait_for_timeout(400)
    check(f"mentre genera mostra lo stato e Annulla: '{pg.locator('#obStato').inner_text()}'",
          pg.locator("#obStato").inner_text() == "Sto preparando la tua bacheca…"
          and pg.locator("#obAnnulla").is_visible() and not pg.locator("#obCrea").is_visible())
    pg.click("#obAnnulla"); pg.wait_for_timeout(300)
    check("Annulla riporta al modulo", pg.locator("#obCrea").is_visible() and pg.locator("#obStato").is_hidden())
    for r in appese:
        try: r.abort()
        except Exception: pass
    ctx.close()

    # ---- la dettatura nella casella dell'onboarding ----
    detto["pezzi"], detto["ws"] = 0, None
    ctx, pg, viste = apri({"bozza": BOZZA, "rimaste": 1}, ponte=True)
    tasti = pg.evaluate("[...document.querySelectorAll('#ob .tctl button')].filter(e => e.offsetParent)"
                        ".map(e => e.className.replace('tb ', ''))")
    check(f"anche qui la casella ha il suo microfono: {tasti}", tasti == ["mic"])
    pg.click("#ob .tctl .mic"); pg.wait_for_timeout(250)
    av = pg.locator("#mTxt").inner_text()
    check(f"e dice una volta dove va la registrazione: '{av[:40]}…'", "OpenAI" in av)
    pg.locator("#mBtns button", has_text="Detta").click(); pg.wait_for_timeout(1200)
    tasti = pg.evaluate("[...document.querySelectorAll('#ob .tctl button')].filter(e => e.offsetParent)"
                        ".map(e => e.className.replace('tb ', ''))")
    check(f"dettando compaiono pausa e invio: {tasti}", tasti == ["pau", "go"])
    check(f"i pezzi di audio partono ({aspetta_pezzi(pg, detto)})", detto["pezzi"] > 0)
    detto["ws"].send(json.dumps({"t": "p", "id": "it1", "testo": "tirocinio in"}))
    pg.wait_for_timeout(400)
    check(f"il testo compare nella casella: '{pg.input_value('#obTesto')}'",
          "tirocinio in" in pg.input_value("#obTesto"))
    check(f"e l'invio si chiama come il pulsante principale: «{pg.locator('#ob .tb.go').get_attribute('aria-label')}»",
          pg.locator("#ob .tb.go").get_attribute("aria-label") == "Crea la mia bacheca")
    pg.click("#ob .tb.go"); pg.wait_for_timeout(2500)
    check(f"premuto, chiude il microfono e genera ({len(viste)} chiamate)", len(viste) == 1)
    if viste:
        corpo = json.loads(viste[0].post_data or "{}")
        check(f"col testo trascritto: '{corpo.get('descrizione', '')}'",
              "tirocinio in tribunale" in corpo.get("descrizione", ""))
    check(f"e arriva all'anteprima: {pulsanti(pg)}", pg.locator("#prev").is_visible())
    pg.locator("#pBtns button", has_text="Crea la bacheca").click(); pg.wait_for_timeout(1100)
    check(f"la bacheca dettata nasce: {carte(pg)} stick", carte(pg) > 0)
    ctx.close()

    # ---- senza backend configurato non cambia niente ----
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("senza api: " + str(e)))
    pg.goto(DIST); pg.wait_for_timeout(900)
    check(f"senza data-api niente onboarding, l'esempio parte come prima: {rows(pg)}",
          not pg.locator("#ob").is_visible() and rows(pg)[0] == "*Università – Privato")
    ctx.close()
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")
