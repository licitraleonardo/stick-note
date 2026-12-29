"""Scegliere i file nella cartella invece di subirli tutti.

In una cartella di lavoro ci sono file che vuoi in bacheca e file che non
ci vuoi. Qui si prova che si possono spuntare, che quelli gia' letti si
vedono ma non si spuntano da soli, e soprattutto che al server vanno gli
identificativi e non i byte: un PDF da venti mega non deve fare il giro
dal computer di chi sceglie.
"""
import json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright

results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)

BOZZA = json.load(open(os.path.join(R, "tests", "fixtures", "bozza-esempio.json"), encoding="utf-8"))
FILE_IN_CARTELLA = [
    {"id": "111", "nome": "contratto.pdf", "byte": 58100, "letto": False, "quando": ""},
    {"id": "222", "nome": "nota-vocale.wav", "byte": 1530960, "letto": False, "quando": ""},
    {"id": "333", "nome": "vecchio.md", "byte": 1187, "letto": True, "quando": "2026-12-28T13:47:57"},
]
MODO = {"collegato": True, "ricevuto": None}


class Finto(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _testa(self, codice, tipo):
        self.send_response(codice)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

    def do_GET(self):
        if self.path.startswith("/api/deposito"):
            self._testa(200, "application/json")
            self.wfile.write(json.dumps(
                {"collegato": MODO["collegato"], "cartella": "Stick Note",
                 "file": FILE_IN_CARTELLA if MODO["collegato"] else []}).encode())
            return
        if self.path.startswith("/api/quota"):
            self._testa(200, "application/json")
            self.wfile.write(json.dumps({"tipo": "ingest", "rimaste": 3, "totale": 3}).encode())
            return
        with open(os.path.join(R, "dist", "stick-note.html"), encoding="utf-8") as f:
            pagina = f.read().replace('<html lang="it"',
                                      '<html data-api="http://127.0.0.1:%d" lang="it"' % self.server.server_address[1], 1)
        self._testa(200, "text/html; charset=utf-8")
        self.wfile.write(pagina.encode("utf-8"))

    def _evento(self, nome, roba):
        self.wfile.write(("event: %s\ndata: %s\n\n" % (nome, json.dumps(roba))).encode())
        self.wfile.flush()

    def do_POST(self):
        MODO["ricevuto"] = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self._testa(200, "text/event-stream")
        for nome in ("prepara", "estrai", "raggruppa", "componi", "valida"):
            self._evento("fase", {"nome": nome})
            time.sleep(0.05)
        self._evento("bozza", {"bozza": BOZZA, "rimaste": 2})


srv = ThreadingHTTPServer(("127.0.0.1", 0), Finto)
PORTA = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/?lingua=it" % PORTA

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.on("pageerror", lambda e: errors.append(str(e)))

    def entra():
        """Con la bacheca vuota parte l'onboarding e copre tutto: via quello."""
        pg.goto(BASE); pg.wait_for_timeout(700)
        if pg.locator("#obEsempio").is_visible():
            pg.click("#obEsempio"); pg.wait_for_timeout(650)

    def apri_riassumi():
        pg.click("#sumBtn"); pg.wait_for_timeout(500)

    # ---- senza cartella collegata, il chip non c'e' ----
    MODO["collegato"] = False
    entra()
    apri_riassumi()
    check("senza deposito niente chip", not pg.locator("#sBox").is_visible())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)

    # ---- c'e' una cartella: il chip compare ----
    MODO["collegato"] = True
    entra()
    apri_riassumi()
    check("col deposito collegato compare «Da Box»", pg.locator("#sBox").is_visible())

    # ---- l'elenco, con i gia' letti segnati ----
    pg.click("#sBox"); pg.wait_for_timeout(400)
    righe = pg.locator("#bList .bf")
    check("elenca i file della cartella", righe.count() == 3)
    check("i nomi sono quelli veri", "contratto.pdf" in righe.nth(0).inner_text())
    check("quello gia' letto lo dice", "già letto" in righe.nth(2).inner_text())
    check("e nessuno parte spuntato",
          pg.locator("#bList input:checked").count() == 0)
    check("senza spunte non si puo' aggiungere", pg.locator("#bVai").is_disabled())

    # ---- si spunta e si aggiunge ----
    righe.nth(0).locator("input").check()
    righe.nth(1).locator("input").check()
    check("con due spunte il pulsante si accende", not pg.locator("#bVai").is_disabled())
    pg.click("#bVai"); pg.wait_for_timeout(300)
    check("il pannello della scelta si chiude", not pg.locator("#boxm").is_visible())
    check("i due file sono nella lista", pg.locator("#sList .sf").count() == 2)
    check("e si vede che vengono dalla cartella",
          "Box" in pg.locator("#sList .sf").first.inner_text())

    # ---- uno si puo' togliere come gli altri ----
    pg.locator("#sList .sf").first.locator(".x").click(); pg.wait_for_timeout(200)
    check("si tolgono con la stessa x", pg.locator("#sList .sf").count() == 1)

    # ---- al server vanno gli id, non i byte ----
    pg.check("#sOk"); pg.wait_for_timeout(100)
    pg.click("#sVai"); pg.wait_for_timeout(1500)
    corpo = (MODO["ricevuto"] or b"").decode("utf-8", "replace")
    check("manda l'identificativo del file scelto", 'name="deposito"' in corpo and "222" in corpo)
    check("e non manda nessun file caricato", 'name="file"' not in corpo)
    check("la bozza torna e il pannello va avanti",
          pg.locator("#ob").is_visible() or not pg.locator("#sum").is_visible())

    b.close()

srv.shutdown()
for r in results: print(r)
if errors: print("ERRORI JS:", errors)
fail = sum(1 for r in results if r.startswith("FAIL")) + len(errors)
print("test_box: %d ok, %d fail" % (len(results) - sum(1 for r in results if r.startswith("FAIL")), fail))
raise SystemExit(1 if fail else 0)
