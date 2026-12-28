"""Fase 1: bozza dell'agente -> anteprima -> salvataggio v7.

Trascina una bozza sulla bacheca, sceglie i post-it nell'anteprima, importa, e
controlla viste, gruppi, aperti e ordine. Poi una bozza rotta apposta.
Il salvataggio che ne esce deve passare tools/valida.py (CONTRATTO-DATI §3.8).
"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
sys.path.insert(0, os.path.join(R, "tools"))
import valida as V
sys.path.insert(0, os.path.join(R, "tests"))
import aiuti as A
import tempfile
TMP = tempfile.gettempdir()
from playwright.sync_api import sync_playwright
results, errors = [], []
def voceMenu(pg, m):
    """I comandi della bacheca stanno nel menu ⋯, non più uno per uno nella barra."""
    pg.click("#menuBtn"); pg.wait_for_timeout(200); pg.click("#menu [data-m=" + m + "]")

def check(n, c): results.append(("OK " if c else "FAIL ") + n)

APP = "file://" + R + "/app/stick-note.html?lingua=it"
ESEMPIO = os.path.join(R, "tests", "fixtures", "bozza-esempio.json")
ROTTA = os.path.join(R, "tests", "fixtures", "bozza-rotta.json")

def carica(pg, path):
    """Il file si trascina sulla bacheca: «Carica da file» non c'è più."""
    A.lascia_file(pg, path); pg.wait_for_timeout(900)
def titoli(pg): return pg.evaluate("[...document.querySelectorAll('#pList .pk')].map(e => e.textContent)")
def rows(pg): return pg.evaluate("[...document.querySelectorAll('#vlist .vrow[data-id]')].map(r => (r.classList.contains('on') ? '*' : '') + r.querySelector('#grpName, .vbtn').textContent)")
def ids(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(e => e.textContent)")
def aperti(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card.open .k')].map(e => e.textContent)")
def miei(pg): return pg.evaluate('JSON.parse(localStorage.getItem("postit-miei") || "[]")')
def cats(pg): return pg.evaluate('JSON.parse(localStorage.getItem("postit-categorie") || "[]")')
def mio(pg, k): return ([m for m in miei(pg) if m["k"] == k] or [None])[0]
def premi(pg, testo):
    """Clicca un pulsante dell'anteprima. Con la bacheca piena, "Sostituisci tutto"
    avverte e chiede un secondo clic: qui lo diamo."""
    pg.locator("#pBtns button", has_text=testo).click(); pg.wait_for_timeout(200)
    conferma = pg.locator("#pBtns button", has_text="Conferma")
    if conferma.count(): conferma.click()
    pg.wait_for_timeout(1200)
def valida_salvataggio(pg):
    """Il salvataggio non si scarica più: lo rileggo da dove sta e lo valido."""
    path = os.path.join(TMP, "salvataggio.json")
    A.salva_su(pg, path)
    return V.valida(path)

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":1280,"height":900}, accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto(APP); pg.wait_for_timeout(500)
    prima = len(ids(pg))

    # ---- la bozza d'esempio ----
    carica(pg, ESEMPIO)
    gruppi = pg.evaluate("[...document.querySelectorAll('#pList .pgrp')].map(e => e.textContent)")
    btns = pg.evaluate("[...document.querySelectorAll('#pBtns button')].map(e => e.textContent)")
    check(f"la bozza apre l'anteprima: {pg.locator('#pTxt').inner_text()}", pg.locator("#prev").is_visible() and pg.locator("#pTxt").inner_text() == "Importare 20 stick?")
    check(f"gruppi nell'anteprima: {gruppi}, post-it {len(titoli(pg))}", gruppi == ["Tirocinio", "Casa"] and len(titoli(pg)) == 20)
    check(f"pulsanti: {btns}", btns == ["Annulla", "Aggiungi a quelli che ho", "Sostituisci tutto"])
    pg.locator("#pList .pit input").first.uncheck(); pg.wait_for_timeout(120)
    check(f"spento un post-it: {pg.locator('#pTxt').inner_text()}", pg.locator("#pTxt").inner_text() == "Importare 19 stick?")
    pg.locator("#pList .pit input").first.check(); pg.wait_for_timeout(120)
    check("riacceso: si torna a 20", pg.locator("#pTxt").inner_text() == "Importare 20 stick?")
    pg.set_viewport_size({"width": 375, "height": 740}); pg.wait_for_timeout(250)
    sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    box = pg.evaluate("(() => { const b = document.querySelector('#prev .pbox').getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; })()")
    check(f"telefono: niente scroll orizzontale ({sw} su {cw}), finestra {box[0]}x{box[1]}", sw <= cw and box[0] <= 375 and box[1] <= 740)
    pg.set_viewport_size({"width": 1280, "height": 900}); pg.wait_for_timeout(200)
    premi(pg, "Annulla")
    check(f"Annulla non importa niente ({len(ids(pg))} post-it come prima)", not pg.locator("#prev").is_visible() and len(ids(pg)) == prima)

    carica(pg, ESEMPIO)
    premi(pg, "Sostituisci tutto")
    check(f"viste della bozza: {rows(pg)}", rows(pg) == ["*Tirocinio", "Casa"])
    check(f"20 post-it importati ({len(ids(pg))})", len(ids(pg)) == 20)
    check(f"ordine della vista: {ids(pg)[:3]}", ids(pg)[:3] == ["Pene sostitutive", "Lavoro di pubblica utilità", "Messa alla prova"])
    check(f"aperti: {aperti(pg)}", sorted(aperti(pg)) == ["Pene sostitutive", "Registro ore"])
    cs = {c["name"]: c["color"] for c in cats(pg)}
    check(f"categorie coi colori della bozza: {cs}", cs.get("Pene sostitutive") == "#FFC4C4" and cs.get("Ricette") == "#FFDDB8" and len(cs) == 7)
    check("post-it senza categoria: Nota", mio(pg, "Domande per il tutor")["cat"] == "mio")
    tipo, err = valida_salvataggio(pg)
    check(f"il salvataggio passa valida.py ({tipo}): {err or 'nessun problema'}", tipo == "v7" and not err)
    ctx.close()

    # ---- la bozza rotta apposta ----
    ctx = b.new_context(viewport={"width":1280,"height":900}, accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("rotta: " + str(e))); pg.on("console", lambda m: m.type == "error" and errors.append("rotta: " + m.text))
    pg.goto(APP); pg.wait_for_timeout(500)
    carica(pg, ROTTA)
    ts = titoli(pg)
    check(f"bozza rotta: {len(ts)} post-it, 'Solo immagine' scartato", len(ts) == 6 and "Solo immagine" not in ts)
    check(f"titolo doppio: {[t for t in ts if t.startswith('Doppio')]}", "Doppio" in ts and "Doppio (2)" in ts)
    premi(pg, "Sostituisci tutto")
    check("categoria inesistente: diventa Nota", mio(pg, "Categoria inventata")["cat"] == "mio")
    ia = mio(pg, "Immagine assente")
    check(f"immagine con indice sbagliato: la sezione sparisce, resta {[s['type'] for s in ia['secs']]}", [s["type"] for s in ia["secs"]] == ["text"])
    check("sezione vuota tolta, il post-it resta per la descrizione", mio(pg, "Sezione vuota")["secs"] == [])
    check(f"il gruppo fuori dalle viste ne prende una sua: {rows(pg)}", rows(pg) == ["*Rotti", "Fuori dalle viste"])
    cs = {c["name"]: c["color"] for c in cats(pg)}
    check(f"colore fuori dalla palette: {cs.get('Colore strano')} dalla palette", cs.get("Colore strano") == "#FFF1A8" and "Nota" not in cs)
    tipo, err = valida_salvataggio(pg)
    check(f"anche qui il salvataggio passa valida.py ({tipo}): {err or 'nessun problema'}", tipo == "v7" and not err)
    ctx.close()
    b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")
