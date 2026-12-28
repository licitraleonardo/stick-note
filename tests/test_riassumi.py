"""Il pannello "carica e riassumi", con un backend finto che trasmette davvero in SSE.

Il server di prova serve anche la pagina, così è tutto sulla stessa origine e non
c'è CORS di mezzo: quello che si prova qui è il pannello, non il browser.
"""
import json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
sys.path.insert(0, os.path.join(R, "tests"))
import aiuti as A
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
ESEMPIO = os.path.join(R, "dist", "Stick Note esempio.json")
MODO = {"come": "bene", "rimaste": 3, "ricevuto": None}
FASI = [("prepara", {}), ("estrai", {"fatto": 1, "totale": 2}), ("estrai", {"fatto": 2, "totale": 2}),
        ("raggruppa", {}), ("componi", {}), ("valida", {})]
# con una registrazione in mezzo il server manda anche la fase della trascrizione
FASI_AUDIO = [FASI[0], ("trascrivi", {"fatto": 1, "totale": 1})] + FASI[1:]


class Finto(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _testa(self, codice, tipo):
        self.send_response(codice)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

    def do_GET(self):
        if self.path.startswith("/api/quota"):
            self._testa(200, "application/json")
            self.wfile.write(json.dumps({"tipo": "ingest", "rimaste": MODO["rimaste"], "totale": 3}).encode())
            return
        with open(os.path.join(R, "dist", "stick-note.html"), encoding="utf-8") as f:
            pagina = f.read().replace('<html lang="it"',
                                      '<html data-api="http://127.0.0.1:%d" lang="it"' % self.server.server_address[1], 1)
        self._testa(200, "text/html; charset=utf-8")
        self.wfile.write(pagina.encode("utf-8"))

    def do_POST(self):
        lungo = int(self.headers.get("Content-Length") or 0)
        corpo = self.rfile.read(lungo)
        MODO["ricevuto"] = corpo
        if MODO["come"] == "quota":
            self._testa(429, "application/json")
            self.wfile.write(json.dumps({"detail": {"rimaste": 0, "motivo": "prove finite"}}).encode())
            return
        self._testa(200, "text/event-stream")
        fasi = FASI_AUDIO if MODO["come"] == "audio" else FASI
        quante = len(fasi) if MODO["come"] not in ("meta", "rotto") else 3
        for nome, extra in fasi[:quante]:
            self._evento("fase", dict(extra, nome=nome))
            time.sleep(0.12)                               # a pezzi, come il server vero
        if MODO["come"] == "meta":
            self._evento("errore", {"codice": "vuoto"})
        elif MODO["come"] == "rotto":
            self._evento("errore", {"codice": "rifiuto"})
        elif MODO["come"] == "lento":
            time.sleep(6)                                  # resta appeso: serve per provare Annulla
        else:
            self._evento("bozza", {"bozza": BOZZA, "rimaste": MODO["rimaste"] - 1})

    def _evento(self, nome, dati):
        try:
            self.wfile.write(("event: %s\ndata: %s\n\n" % (nome, json.dumps(dati, ensure_ascii=False))).encode("utf-8"))
            self.wfile.flush()
        except Exception:
            pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), Finto)
PORTA = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/?lingua=it" % PORTA   # i test leggono in italiano, e lo dicono

def rows(pg): return pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => (r.classList.contains('on') ? '*' : '') + r.querySelector('#grpName, .vbtn').textContent)")
def carte(pg): return pg.locator("#grid > .card").count()
def viste(pg): return pg.evaluate('JSON.parse(localStorage.getItem("postit-viste") || "[]").map(v => v.name)')
def attiva(pg): return ([r for r in rows(pg) if r.startswith("*")] or [""])[0].lstrip("*")
def pulsanti(pg): return pg.evaluate("[...document.querySelectorAll('#pBtns button')].map(e => e.textContent)")

def carica_esempio(pg):
    """L'esempio incorporato non lo carica più l'onboarding: qui serve una bacheca
    con dei gruppi dentro, e il salvataggio d'esempio è la strada vera per averla."""
    A.lascia_file(pg, ESEMPIO); pg.wait_for_timeout(700)
    pg.locator("#mBtns button", has_text="Sostituisci tutto").click(); pg.wait_for_timeout(900)

def guarda_le_fasi(pg):
    pg.evaluate("""() => { window.__fasi = []; const el = document.getElementById('sStato');
      new MutationObserver(() => { const t = el.textContent;
        if (t && window.__fasi[window.__fasi.length - 1] !== t) window.__fasi.push(t);
      }).observe(el, { childList: true, characterData: true, subtree: true }); }""")

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)

    detto = {"pezzi": 0, "ws": None}

    def apri(modo="bene", rimaste=3, ponte=False):
        MODO["come"], MODO["rimaste"], MODO["ricevuto"] = modo, rimaste, None
        ctx = b.new_context(viewport={"width":1280,"height":900},
                            permissions=["microphone"] if ponte else [])
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        if ponte:
            detto["pezzi"], detto["ws"] = 0, None
            def al_ponte(ws):
                detto["ws"] = ws
                def dal_browser(m):
                    d = json.loads(m)
                    if d["t"] == "a": detto["pezzi"] += 1
                    elif d["t"] == "stop":
                        ws.send(json.dumps({"t": "f", "id": "it1", "testo": "e il resto a voce"},
                                           ensure_ascii=False))
                        ws.close()
                ws.on_message(dal_browser)
            pg.route_web_socket("**/api/dettatura*", al_ponte)
        pg.goto(BASE); pg.wait_for_timeout(700)
        pg.click("#obEsempio"); pg.wait_for_timeout(650)   # via l'onboarding: qui si prova il pannello
        carica_esempio(pg)                                 # la bacheca di partenza, caricata come la caricherebbe un utente
        pg.click("#sumBtn"); pg.wait_for_timeout(500)
        return ctx, pg

    def metti_un_file(pg, nome="appunti.txt", corpo="due righe", tipo="text/plain"):
        pg.evaluate("""([nome, corpo, tipo]) => {
          const dt = new DataTransfer();
          dt.items.add(new File([corpo], nome, { type: tipo }));
          const el = document.getElementById('sFile');
          el.files = dt.files; el.dispatchEvent(new Event('change'));
        }""", [nome, corpo, tipo])
        pg.wait_for_timeout(150)

    # ---- il pannello ----
    ctx, pg = apri()
    check(f"il pannello si apre: '{pg.locator('#sTxt').inner_text()}'",
          pg.locator("#sum").is_visible() and pg.locator("#sTxt").inner_text() == "Carica e riassumi")
    check(f"le prove rimaste si vedono come numero: '{pg.locator('#sRim').inner_text()}'",
          pg.locator("#sRim").inner_text() == "Prove rimaste: 3")
    check("«Riassumi» è spento finché non c'è niente", pg.locator("#sVai").is_disabled())
    metti_un_file(pg)
    check("con un file ma senza consenso resta spento", pg.locator("#sVai").is_disabled())
    pg.check("#sOk")
    check("spuntato il consenso si accende", not pg.locator("#sVai").is_disabled())
    riga = pg.locator("#sList .sf").first
    check(f"il file è in elenco con nome e peso: '{riga.inner_text().strip()}'",
          "appunti.txt" in riga.inner_text() and "B" in riga.inner_text())
    pg.locator("#sList .sf .x").first.click(); pg.wait_for_timeout(150)
    check("la × lo toglie e «Riassumi» si rispegne",
          pg.locator("#sList .sf").count() == 0 and pg.locator("#sVai").is_disabled())
    pg.fill("#sTesto", "appunti incollati a mano")
    check("basta anche solo del testo incollato", not pg.locator("#sVai").is_disabled())
    consenso = pg.locator("#sum .sck").inner_text().strip()
    check(f"il consenso nomina tutti e due i fornitori: '{consenso}'",
          "Anthropic" in consenso and "OpenAI" in consenso)
    check(f"la casella del testo invita a scrivere: '{pg.locator('#sTesto').get_attribute('placeholder')}'",
          pg.locator("#sTesto").get_attribute("placeholder") == "Scrivi pure qualcosa")
    tipi = pg.locator("#sZona .sti").all()
    check(f"quattro icone dicono cosa si può caricare: {[t.get_attribute('aria-label') for t in tipi]}",
          [t.get_attribute("aria-label") for t in tipi]
          == ["Documenti e PDF", "Immagini", "Registrazioni", "Testo e trascrizioni"])
    pg.screenshot(path=os.path.join(R, "tests", "shots", "r1_carica.png"))
    acc = pg.locator("#sFile").get_attribute("accept") or ""
    check(f"e il selettore non propone di tutto: '{acc[:40]}…'",
          ".pdf" in acc and "image/*" in acc and "audio/*" in acc)
    # i due limiti del server, detti prima di premere invece che dopo
    pg.fill("#sTesto", "")
    pg.evaluate("""() => {
      const dt = new DataTransfer();
      for (let i = 0; i < 12; i++) dt.items.add(new File(['x'], 'f' + i + '.txt', { type: 'text/plain' }));
      const el = document.getElementById('sFile');
      el.files = dt.files; el.dispatchEvent(new Event('change'));
    }""")
    pg.wait_for_timeout(250)
    check(f"dodici file: ne tiene dieci e lo dice ('{pg.locator('#toast').inner_text()}')",
          pg.locator("#sList .sf").count() == 10
          and pg.locator("#toast").inner_text() == "Al massimo 10 file per volta")
    while pg.locator("#sList .sf .x").count():
        pg.locator("#sList .sf .x").first.click()
    pg.wait_for_timeout(150)
    pg.evaluate("""() => {
      const dt = new DataTransfer();
      dt.items.add(new File([new Uint8Array(21 * 1024 * 1024)], 'enorme.bin', { type: 'text/plain' }));
      const el = document.getElementById('sFile');
      el.files = dt.files; el.dispatchEvent(new Event('change'));
    }""")
    pg.wait_for_timeout(250)
    check(f"e oltre i 20 MB lo spegne, dicendo perché: '{pg.locator('#sPeso').inner_text()}'",
          pg.locator("#sVai").is_disabled()
          and pg.locator("#sPeso").inner_text() == "Oltre 20 MB in tutto: togli qualche file")
    pg.set_viewport_size({"width": 375, "height": 740}); pg.wait_for_timeout(250)
    sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    check(f"telefono: niente scroll orizzontale ({sw} su {cw})", sw <= cw)
    ctx.close()

    # ---- la strada buona ----
    ctx, pg = apri()
    prima, viste_prima = carte(pg), viste(pg)
    metti_un_file(pg); pg.check("#sOk")
    guarda_le_fasi(pg)
    pg.click("#sVai")
    pg.wait_for_selector("#prev:not([hidden])", timeout=15000)
    fasi = pg.evaluate("window.__fasi")
    check(f"le fasi arrivano una dopo l'altra: {fasi}",
          fasi[:4] == ["Preparo i file", "Leggo i file (1 di 2)", "Leggo i file (2 di 2)", "Metto insieme"])
    check(f"anteprima senza «Sostituisci tutto»: {pulsanti(pg)}", pulsanti(pg) == ["Annulla", "Aggiungi a quelli che ho"])
    pg.screenshot(path=os.path.join(R, "tests", "shots", "r2_resoconto.png"))
    som = [r.strip() for r in pg.locator("#pSom div").all_inner_texts()]
    check(f"e in cima c'è il resoconto di quello che ha fatto: {som}",
          som[0] == "Letti un file." and som[1] == "Ne sono usciti 20 stick in 2 gruppi."
          and som[2].startswith("Vanno nella vista «"))
    corpo = MODO["ricevuto"].decode("utf-8", "replace")
    check("manda il file e il contesto dei gruppi che ci sono già",
          "appunti.txt" in corpo and '"nome":"Diritto privato"' in corpo and '"titoli"' in corpo)
    pg.locator("#pBtns button", has_text="Aggiungi").click(); pg.wait_for_timeout(1200)
    check(f"Aggiunge senza cancellare: le viste di prima ci sono ancora ({viste(pg)})",
          all(v in viste(pg) for v in viste_prima) and len(viste(pg)) == len(viste_prima) + 2)
    check(f"e porta sulla vista nuova «{attiva(pg)}», con {carte(pg)} post-it",
          attiva(pg) not in viste_prima and carte(pg) > 0 and carte(pg) != prima)
    accesi = pg.locator("#grid > .card.nato").count()
    # si accendono solo i 20 appena arrivati, non quelli che la vista mostrava già
    check(f"si accendono solo i post-it nuovi ({accesi} su {carte(pg)})", accesi == 20 and accesi < carte(pg))
    pg.wait_for_timeout(2600)
    check("e dopo un attimo si spengono", pg.locator("#grid > .card.nato").count() == 0)
    ctx.close()

    # ---- "Metti in: vista attuale" ----
    ctx, pg = apri()
    quante_prima = len(viste(pg))
    metti_un_file(pg); pg.check("#sOk")
    pg.click("#sQui")
    check("«Vista attuale» si accende e spegne «Nuova vista»",
          pg.locator("#sQui").get_attribute("aria-pressed") == "true"
          and pg.locator("#sNuova").get_attribute("aria-pressed") == "false")
    pg.click("#sVai"); pg.wait_for_selector("#prev:not([hidden])", timeout=15000)
    pg.locator("#pBtns button", has_text="Aggiungi").click(); pg.wait_for_timeout(1200)
    check(f"nessuna vista nuova: {viste(pg)}", len(viste(pg)) == quante_prima)
    check("i gruppi nuovi sono entrati nella vista aperta", carte(pg) > 0)
    ctx.close()

    # ---- quota finita ----
    ctx, pg = apri(rimaste=0)
    check(f"con zero prove: '{pg.locator('#sRim').inner_text()}', «Riassumi» spento",
          pg.locator("#sRim").inner_text() == "Prove rimaste: 0" and pg.locator("#sVai").is_disabled())
    ctx.close()

    ctx, pg = apri(modo="quota")
    metti_un_file(pg); pg.check("#sOk")
    pg.click("#sVai"); pg.wait_for_timeout(900)
    check(f"se il server dice di no: '{pg.locator('#sStato').inner_text()}'",
          pg.locator("#sStato").inner_text() == "Le prove gratuite sono finite")
    ctx.close()

    # ---- errore a metà flusso ----
    ctx, pg = apri(modo="meta")
    metti_un_file(pg); pg.check("#sOk")
    pg.click("#sVai"); pg.wait_for_timeout(1800)
    check(f"errore a metà: '{pg.locator('#sStato').inner_text()}'",
          pg.locator("#sStato").inner_text() == "Non è venuto fuori niente"
          and pg.locator("#sVai").is_visible() and not pg.locator("#prev").is_visible())
    ctx.close()

    # ---- con una registrazione si vede anche la trascrizione ----
    ctx, pg = apri(modo="audio")
    metti_un_file(pg, nome="riunione.mp3", corpo="finto", tipo="audio/mpeg")
    pg.check("#sOk")
    guarda_le_fasi(pg)
    pg.click("#sVai")
    pg.wait_for_selector("#prev:not([hidden])", timeout=15000)
    fasi = pg.evaluate("window.__fasi")
    check(f"la fase della trascrizione si vede: {fasi[:3]}",
          fasi[:2] == ["Preparo i file", "Trascrivo l’audio (1 di 1)"])
    ctx.close()

    # ---- un errore che non è "non c'era niente" ----
    ctx, pg = apri(modo="rotto")
    metti_un_file(pg); pg.check("#sOk")
    pg.click("#sVai"); pg.wait_for_timeout(1800)
    check(f"errore vero: '{pg.locator('#sStato').inner_text()}'",
          pg.locator("#sStato").inner_text() == "Non è riuscito, puoi riprovare")
    ctx.close()

    # ---- Annulla mentre lavora ----
    ctx, pg = apri(modo="lento")
    metti_un_file(pg); pg.check("#sOk")
    pg.click("#sVai"); pg.wait_for_timeout(900)
    check(f"mentre lavora mostra la fase e nasconde «Riassumi»: '{pg.locator('#sStato').inner_text()}'",
          not pg.locator("#sVai").is_visible() and pg.locator("#sStato").is_visible())
    pg.click("#sChiudi"); pg.wait_for_timeout(400)
    check("Annulla riporta al modulo senza chiudere il pannello",
          pg.locator("#sum").is_visible() and pg.locator("#sVai").is_visible() and pg.locator("#sStato").is_hidden())
    ctx.close()

    # ---- la dettatura nella casella del testo ----
    ctx, pg = apri(ponte=True)
    tasti = pg.evaluate("[...document.querySelectorAll('#sum .tctl button')].filter(e => e.offsetParent)"
                        ".map(e => e.className.replace('tb ', ''))")
    check(f"anche qui la casella ha il suo microfono: {tasti}", tasti == ["mic"])
    pg.click("#sum .tctl .mic"); pg.wait_for_timeout(250)
    pg.locator("#mBtns button", has_text="Detta").click(); pg.wait_for_timeout(1200)
    tasti = pg.evaluate("[...document.querySelectorAll('#sum .tctl button')].filter(e => e.offsetParent)"
                        ".map(e => e.className.replace('tb ', ''))")
    check(f"dettando compaiono pausa e invio: {tasti}", tasti == ["pau", "go"])
    check(f"i pezzi di audio partono ({aspetta_pezzi(pg, detto)})", detto["pezzi"] > 0)
    detto["ws"].send(json.dumps({"t": "p", "id": "it1", "testo": "due appunti"}))
    pg.wait_for_timeout(400)
    check(f"il testo compare nella casella: '{pg.input_value('#sTesto')}'",
          "due appunti" in pg.input_value("#sTesto"))
    check("senza consenso l'invio è spento, come «Riassumi»",
          pg.locator("#sum .tb.go").is_disabled() and pg.locator("#sVai").is_disabled())
    pg.check("#sOk"); pg.wait_for_timeout(200)
    check(f"spuntato il consenso si accende: «{pg.locator('#sum .tb.go').get_attribute('aria-label')}»",
          pg.locator("#sum .tb.go").is_enabled()
          and pg.locator("#sum .tb.go").get_attribute("aria-label") == "Riassumi")
    pg.click("#sum .tb.go"); pg.wait_for_timeout(3000)
    check(f"premuto, chiude il microfono e riassume: {pulsanti(pg)}", pg.locator("#prev").is_visible())
    grezzo = (MODO["ricevuto"] or b"").decode("utf-8", "replace")
    check("col testo trascritto, non con l'audio",
          "e il resto a voce" in grezzo and 'name="file"' not in grezzo)
    ctx.close()

    # ---- senza backend il pulsante non c'è ----
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("senza api: " + str(e)))
    pg.goto("file://" + R + "/dist/stick-note.html?lingua=it"); pg.wait_for_timeout(800)
    check("senza data-api la scintilla resta nascosta", pg.locator("#sumBtn").is_hidden())
    ctx.close()
    b.close()
srv.shutdown()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")
