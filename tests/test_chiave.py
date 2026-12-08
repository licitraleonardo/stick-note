"""Modalità "chiave tua": l'app chiama l'API di Claude da sola, senza backend.

L'API vera non si tocca: le chiamate a api.anthropic.com sono intercettate.
"""
import json, os, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)

BOZZA = json.load(open(os.path.join(R, "tests", "fixtures", "bozza-esempio.json"), encoding="utf-8"))
DIST_PULITO = "file://" + R + "/dist/stick-note.html"
# "Chiave tua" non sta più nel menu: la riporta ?chiave nell'indirizzo
DIST = DIST_PULITO + "?chiave"
_src = open(os.path.join(R, "dist", "stick-note.html"), encoding="utf-8").read()
CON_API = os.path.join(tempfile.gettempdir(), "stick-note-chiave-api.html")
open(CON_API, "w", encoding="utf-8").write(
    _src.replace('<html lang="it"', '<html data-api="https://backend.esempio.test" lang="it"', 1))

CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Methods": "POST, GET, OPTIONS"}

def voci(pg):
    pg.click("#menuBtn")
    # solo le voci che si vedono davvero: le .m-only stanno nel DOM anche sul computer
    v = pg.evaluate("[...document.querySelectorAll('#menu .it')].filter(e => e.offsetParent).map(e => e.textContent)")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
    return v

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)

    def apri(dove=DIST, stato=200, risposta=None):
        ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        viste = {"claude": [], "backend": []}
        def a_claude(route):
            if route.request.method == "OPTIONS":
                route.fulfill(status=204, headers=CORS); return
            viste["claude"].append(route.request)
            corpo = risposta if risposta is not None else {
                "stop_reason": "end_turn",
                "content": [{"type": "text", "text": json.dumps(BOZZA, ensure_ascii=False)}]}
            route.fulfill(status=stato, content_type="application/json",
                          headers=CORS, body=json.dumps(corpo))
        def al_backend(route):
            if route.request.method == "OPTIONS":
                route.fulfill(status=204, headers=CORS); return
            viste["backend"].append(route.request)
            # il backend risponde in SSE: una fase e poi la bozza
            eventi = [("fase", {"nome": "genera"}), ("bozza", {"bozza": BOZZA, "rimaste": 1})]
            corpo = "".join("event: %s\ndata: %s\n\n" % (k, json.dumps(d, ensure_ascii=False))
                            for k, d in eventi)
            route.fulfill(status=200, content_type="text/event-stream", headers=CORS, body=corpo)
        pg.route("https://api.anthropic.com/**", a_claude)
        pg.route("https://backend.esempio.test/**", al_backend)
        pg.goto(dove); pg.wait_for_timeout(800)
        return ctx, pg, viste

    def metti_chiave(pg, k="sk-ant-finta-123"):
        pg.click("#menuBtn")
        pg.locator("#menu .it", has_text="Chiave tua").click()
        pg.fill("#chVal", k)
        pg.click("#chSalva"); pg.wait_for_timeout(250)

    def crea(pg, ambito="Studio"):
        pg.click("#creaBtn")
        pg.wait_for_timeout(300)
        pg.locator("#obAmbiti .chip", has_text=ambito).click()
        pg.click("#obCrea")

    # ---- "Chiave tua" fuori dall'interfaccia ----
    ctx, pg, _ = apri(dove=DIST_PULITO)
    check("senza backend e senza ?chiave i tre puntini non ci sono nemmeno",
          pg.locator("#menuBtn").is_hidden())
    check("e nemmeno «Crea una bacheca»", pg.locator("#creaBtn").is_hidden())
    ctx.close()

    # ---- il menu, con ?chiave ----
    ctx, pg, _ = apri()
    v = voci(pg)
    check(f"con ?chiave il menu ha «Chiave tua»: {v}", "Chiave tua" in v)
    check("e i tre puntini si vedono", not pg.locator("#menuBtn").is_hidden())
    check("senza chiave «Crea una bacheca» non c'è", pg.locator("#creaBtn").is_hidden())
    metti_chiave(pg)
    check("salvata la chiave compare il pulsante «Crea una bacheca»",
          pg.locator("#creaBtn").is_visible())
    check("e sul computer non è anche una voce di menu", "Crea una bacheca" not in voci(pg))
    pg.click("#menuBtn"); pg.locator("#menu .it", has_text="Chiave tua").click(); pg.wait_for_timeout(200)
    check("riaprendo, la chiave è lì", pg.input_value("#chVal") == "sk-ant-finta-123")
    pg.click("#chVia"); pg.wait_for_timeout(250)
    check("«Togli» la cancella", pg.evaluate('localStorage.getItem("postit-chiave")') is None
          and pg.locator("#creaBtn").is_hidden())
    # ---- sul telefono il ⋯ resta, e dentro c'è quello che la barra non mostra ----
    metti_chiave(pg)
    pg.set_viewport_size({"width": 375, "height": 720}); pg.wait_for_timeout(200)
    v = voci(pg)
    check(f"a 375 px «Crea una bacheca» torna nel menu: {v}", "Crea una bacheca" in v)
    check("e il pulsante della barra sparisce", pg.locator("#creaBtn").is_hidden())
    ctx.close()

    # ---- la chiamata diretta ----
    ctx, pg, viste = apri()
    metti_chiave(pg)
    crea(pg)
    pg.wait_for_selector("#prev:not([hidden])", timeout=15000)
    check(f"ha chiamato api.anthropic.com ({len(viste['claude'])} volte)", len(viste["claude"]) == 1)
    r = viste["claude"][0]
    h = r.headers
    check(f"intestazioni: versione {h.get('anthropic-version')}, accesso diretto {h.get('anthropic-dangerous-direct-browser-access')}",
          h.get("x-api-key") == "sk-ant-finta-123" and h.get("anthropic-version") == "2026-10-21"
          and h.get("anthropic-dangerous-direct-browser-access") == "true")
    corpo = json.loads(r.post_data)
    check(f"modello e output strutturato: {corpo['model']}, formato {corpo['output_config']['format']['type']}",
          corpo["model"] == "claude-haiku-5-5" and corpo["output_config"]["format"]["type"] == "json_schema")
    check("manda il prompt che sta in prompts/onboarding.md", "Stick Note" in corpo["system"] and "8–12 stick" in corpo["system"])
    check("manda lo schema della bozza senza la testata",
          "gruppi" in corpo["output_config"]["format"]["schema"]["properties"] and "$id" not in corpo["output_config"]["format"]["schema"])
    check(f"e gli ambiti scelti: {corpo['messages'][0]['content'][:40]}", "studio" in corpo["messages"][0]["content"])
    # la bacheca ha già gli esempi: "Sostituisci tutto" avverte e vuole un secondo clic
    pg.locator("#pBtns button", has_text="Sostituisci tutto").click(); pg.wait_for_timeout(200)
    pg.locator("#pBtns button", has_text="Conferma").click(); pg.wait_for_timeout(1200)
    check(f"la bacheca arriva: {pg.locator('#grid > .card').count()} post-it",
          pg.locator("#grid > .card").count() == 20)
    ctx.close()

    # ---- chiave rifiutata ----
    ctx, pg, _ = apri(stato=401, risposta={"type": "error", "error": {"type": "authentication_error"}})
    metti_chiave(pg, "sk-ant-sbagliata")
    crea(pg); pg.wait_for_timeout(1500)
    check(f"chiave rifiutata: '{pg.locator('#obStato').inner_text()}'",
          pg.locator("#obStato").inner_text() == "Chiave non valida")
    ctx.close()

    # ---- con backend e chiave, vince la chiave ----
    ctx, pg, viste = apri(dove="file://" + CON_API + "?chiave")
    pg.click("#obEsempio"); pg.wait_for_timeout(300)       # col backend l'onboarding si apre da solo: lo chiudo
    pg.locator("#mBtns button").click(); pg.wait_for_timeout(600)   # e l'avviso che spiega dov'e' finito il comando
    metti_chiave(pg)
    crea(pg)
    pg.wait_for_selector("#prev:not([hidden])", timeout=15000)
    check(f"con una chiave sua non passa dal backend (claude {len(viste['claude'])}, backend {len(viste['backend'])})",
          len(viste["claude"]) == 1 and len(viste["backend"]) == 0)
    ctx.close()

    # ---- senza chiave, con backend, resta tutto com'era ----
    ctx, pg, viste = apri(dove="file://" + CON_API)
    pg.click("#obEsempio"); pg.wait_for_timeout(300)
    pg.locator("#mBtns button").click(); pg.wait_for_timeout(600)
    crea(pg)
    pg.wait_for_selector("#prev:not([hidden])", timeout=15000)
    check(f"senza chiave passa dal backend (claude {len(viste['claude'])}, backend {len(viste['backend'])})",
          len(viste["backend"]) == 1 and len(viste["claude"]) == 0)
    ctx.close()
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")
