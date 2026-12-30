"""Il pannello dei consumi, e le prove che non si mostrano piu'.

Il freno non e' piu' "ti restano tre giri" ma un tetto di spesa. Qui si
prova che la riga delle prove sparisce quando non c'e' limite, e che il
pannello dice quanto si e' speso oggi, quanto ci hai messo tu, e com'e'
andata nei giorni prima.
"""
import json, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright

results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)

GIORNI = [
    {"giorno": "2026-12-25", "spesa": 0.40, "tua": 0.10},
    {"giorno": "2026-12-26", "spesa": 0.00, "tua": 0.00},
    {"giorno": "2026-12-27", "spesa": 2.00, "tua": 1.60},
    {"giorno": "2026-12-28", "spesa": 1.00, "tua": 0.25},
    {"giorno": "2026-12-29", "spesa": 0.50, "tua": 0.20},
]
MODO = {"rimaste": -1, "consumi": True, "giorni": GIORNI}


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
            self.wfile.write(json.dumps(
                {"tipo": "ingest", "rimaste": MODO["rimaste"], "totale": MODO["rimaste"]}).encode())
            return
        if self.path.startswith("/api/consumi"):
            if not MODO["consumi"]:
                self._testa(500, "application/json"); self.wfile.write(b'{"errore":"no"}'); return
            self._testa(200, "application/json")
            self.wfile.write(json.dumps(
                {"giorni": MODO["giorni"], "tetto": 10.0, "oggi": 0.5,
                 "finita": False, "libera": True}).encode())
            return
        if self.path.startswith("/api/deposito"):
            self._testa(200, "application/json")
            self.wfile.write(b'{"collegato":false,"file":[]}'); return
        with open(os.path.join(R, "dist", "stick-note.html"), encoding="utf-8") as f:
            pagina = f.read().replace('<html lang="it"',
                                      '<html data-api="http://127.0.0.1:%d" lang="it"' % self.server.server_address[1], 1)
        self._testa(200, "text/html; charset=utf-8")
        self.wfile.write(pagina.encode("utf-8"))


srv = ThreadingHTTPServer(("127.0.0.1", 0), Finto)
PORTA = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/?lingua=it" % PORTA

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.on("pageerror", lambda e: errors.append(str(e)))

    def entra():
        pg.goto(BASE); pg.wait_for_timeout(700)
        if pg.locator("#obEsempio").is_visible():
            pg.click("#obEsempio"); pg.wait_for_timeout(650)

    def apri_menu():
        pg.click("#menuBtn"); pg.wait_for_timeout(250)

    entra()

    # ---- senza limite, la riga delle prove tace ----
    pg.click("#sumBtn"); pg.wait_for_timeout(450)
    check("senza limite non dice quante prove restano", pg.locator("#sRim").inner_text().strip() == "")
    # Il pulsante e' spento perche' non c'e' ancora niente da riassumere, non
    # perche' le prove sono finite: con del testo dentro deve accendersi.
    pg.fill("#sTesto", "due righe da riassumere")
    pg.locator("#sOk").check()
    pg.wait_for_timeout(200)
    check("e si puo' lavorare lo stesso", not pg.locator("#sVai").is_disabled())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)

    # ---- col limite acceso, torna a dirlo ----
    MODO["rimaste"] = 2
    pg.click("#sumBtn"); pg.wait_for_timeout(450)
    check("col limite acceso lo dice ancora", "2" in pg.locator("#sRim").inner_text())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    MODO["rimaste"] = -1

    # ---- la voce nel menu ----
    apri_menu()
    voce = pg.locator('#menu [data-m="consumi"]')
    check("il menu ha la voce dei consumi", voce.count() == 1)
    check("e si chiama come deve", "Consumi" in voce.inner_text())

    # ---- il pannello ----
    voce.click(); pg.wait_for_timeout(500)
    check("il pannello si apre", pg.locator("#cons").is_visible())
    oggi = pg.locator("#coOggi").inner_text()
    # In percentuale, non in euro: 0,50 su un tetto di 10 e' il 5%, la tua
    # parte 0,20 e' il 2%. I soldi non si vedono piu' da nessuna parte.
    check("dice quanto si e' consumato oggi", "5%" in oggi)
    check("lo dice rispetto al limite", "limite" in oggi)
    check("dice la tua parte", "2%" in oggi and "la tua parte" in oggi)
    check("e non mette in faccia gli euro", "\u20ac" not in oggi)
    check("dice quando si azzera", "mezzanotte" in oggi)

    colonne = pg.locator("#coGiorni .cog")
    check("c'e' una colonna per giorno", colonne.count() == len(GIORNI))
    alte = pg.evaluate("""() => Array.from(document.querySelectorAll('#coGiorni .cog'))
                            .map(e => parseFloat(e.style.height))""")
    check("il giorno piu' caro e' il piu' alto", alte[2] == max(alte))
    check("il giorno a zero resta visibile", alte[1] > 0)
    tue = pg.evaluate("""() => Array.from(document.querySelectorAll('#coGiorni .cog b'))
                           .map(e => parseFloat(e.style.height))""")
    check("la tua parte non supera mai il totale",
          all(t <= a + 0.01 for t, a in zip(tue, alte)))
    check("dove hai speso quasi tutto, la tua parte riempie",
          tue[2] > alte[2] * 0.7)

    # ---- si chiude ----
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    check("Escape chiude il pannello", not pg.locator("#cons").is_visible())

    # ---- niente dati, niente grafico ----
    MODO["giorni"] = [{"giorno": "2026-12-29", "spesa": 0.0, "tua": 0.0}]
    apri_menu(); pg.locator('#menu [data-m="consumi"]').click(); pg.wait_for_timeout(400)
    check("senza spesa lo dice invece di disegnare il vuoto",
          pg.locator("#coGiorni .covuoto").count() == 1)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)

    # ---- un giorno solo non deve diventare un lastrone ----
    MODO["giorni"] = [{"giorno": "2026-12-29", "spesa": 0.08, "tua": 0.08}]
    apri_menu(); pg.locator('#menu [data-m="consumi"]').click(); pg.wait_for_timeout(400)
    larga = pg.evaluate("""() => document.querySelector('#coGiorni .cog').getBoundingClientRect().width""")
    check("con un giorno solo la colonna resta una colonna", 0 < larga <= 30)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    MODO["giorni"] = GIORNI

    # ---- il server non risponde ----
    MODO["consumi"] = False
    apri_menu(); pg.locator('#menu [data-m="consumi"]').click(); pg.wait_for_timeout(500)
    check("se il server tace lo dice", pg.locator("#coStato").is_visible())
    check("e non lascia un pannello vuoto e muto",
          "Non riesco" in pg.locator("#coStato").inner_text())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    MODO["consumi"] = True

    # ---- in inglese ----
    pg.goto("http://127.0.0.1:%d/?lingua=en" % PORTA); pg.wait_for_timeout(700)
    apri_menu()
    check("in inglese la voce si traduce",
          "Usage" in pg.locator('#menu [data-m="consumi"]').inner_text())
    pg.locator('#menu [data-m="consumi"]').click(); pg.wait_for_timeout(450)
    check("e anche il pannello", "your share" in pg.locator("#coOggi").inner_text())

    b.close()

srv.shutdown()
# Le righe "OK ..." vanno stampate tutte: run_all.py conta quelle. Stampando
# solo i fallimenti la suite diceva "0 ok, 0 fail" e sembrava tutto a posto.
for r in results: print(r)
if errors: print("ERRORI JS:", errors)
fail = sum(1 for r in results if r.startswith("FAIL")) + len(errors)
print("test_consumi: %d ok, %d fail" % (len(results) - sum(1 for r in results if r.startswith("FAIL")), fail))
raise SystemExit(1 if fail else 0)
