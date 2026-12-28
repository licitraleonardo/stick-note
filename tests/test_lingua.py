# -*- coding: utf-8 -*-
"""Due lingue, e l'inglese e' quella di partenza.

Chi arriva senza aver mai scelto niente legge in inglese: la gara e'
internazionale e chi apre la bacheca per la prima volta non e' italiano.
L'italiano si prende dalle bandierine nel menu e poi resta.

Gli altri test aprono la pagina con "?lingua=it" scritto nell'indirizzo:
dicono a voce alta in che lingua stanno leggendo invece di sperare in un
valore di partenza. Se leggessero una lingua e la pagina pubblicata ne
parlasse un'altra, i test non proverebbero la pagina pubblicata.
"""
import io, os, re

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright

results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)

APP = "file://" + R + "/app/stick-note.html"


# ---------- le due liste, lette dal file ----------
sorgente = io.open(os.path.join(R, "app", "stick-note.html"), encoding="utf-8").read()

def voci(nome):
    m = re.search(r"var " + nome + r" = \{\n(.*?)\n\};", sorgente, re.S)
    return set(re.findall(r"^  ([A-Za-z_][A-Za-z0-9_]*)\s*:", m.group(1), re.M)) if m else set()

ita, eng = voci("ITA"), voci("ENG")
check("le due lingue hanno le stesse voci ({} e {})".format(len(ita), len(eng)),
      bool(ita) and ita == eng)
if ita - eng: check("manca in inglese: " + ", ".join(sorted(ita - eng)), False)
if eng - ita: check("manca in italiano: " + ", ".join(sorted(eng - ita)), False)

# nessuna voce inglese lasciata in italiano per distrazione. Si guardano i
# valori, non le chiavi: la chiave "gruppoEliminato" e' italiana per sempre
m = re.search(r"var ENG = \{\n(.*?)\n\};", sorgente, re.S)
valori = " | ".join(re.findall(r':\s*"((?:[^"\\]|\\.)*)"', m.group(1) if m else ""))
spie = [p for p in ("Elimina", "Annulla", "Chiudi", "Nuovo ", "Sposta ", "Togli ",
                    "questa", "della ", "Metti ")
        if p in valori]
check("niente parole italiane rimaste in inglese" + (" (" + ", ".join(spie) + ")" if spie else ""),
      not spie)


with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)

    # ---------- chi arriva senza aver scelto ----------
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(APP); pg.wait_for_timeout(500)
    check("di partenza e' in inglese (cerca: «{}»)".format(pg.locator("#q").get_attribute("placeholder")),
          pg.locator("#q").get_attribute("placeholder") == "Search")
    check("la pagina si dichiara inglese (lang=«{}»)".format(pg.get_attribute("html", "lang")),
          pg.get_attribute("html", "lang") == "en")
    check("anche le etichette nascoste sono in inglese",
          pg.locator("#menuBtn").get_attribute("aria-label") == "Menu"
          and "Lock the view" in pg.locator("#lockBtn").get_attribute("aria-label"))

    # nessuna scritta vuota: una voce tradotta a meta' sparirebbe in silenzio
    vuote = pg.evaluate(
        "[...document.querySelectorAll('[data-t]')].filter(e => !e.textContent.trim()).map(e => e.getAttribute('data-t'))")
    check("nessuna scritta rimasta vuota" + (" (" + ", ".join(vuote[:4]) + ")" if vuote else ""), not vuote)

    # ---------- le bandierine ----------
    pg.click("#menuBtn"); pg.wait_for_timeout(250)
    check("nel menu ci sono due bandierine", pg.locator(".lingue .bnd").count() == 2)
    check("quella accesa e' l'inglese",
          pg.locator(".lingue .bnd.ora").get_attribute("data-lingua") == "en")
    check("sono disegnate, non emoji (le emoji bandiera su Windows sono due lettere)",
          pg.locator(".lingue .bnd svg").count() == 2)

    pg.locator('.lingue [data-lingua="it"]').click(); pg.wait_for_timeout(700)
    check("cliccando il tricolore si passa all'italiano (cerca: «{}»)".format(pg.locator("#q").get_attribute("placeholder")),
          pg.locator("#q").get_attribute("placeholder") == "Cerca")
    check("e passando all'italiano si dichiara italiana",
          pg.get_attribute("html", "lang") == "it")
    check("la scelta e' scritta dove restano le altre",
          pg.evaluate("localStorage.getItem('postit-lingua')") == "it")

    # ---------- e resta ----------
    pg.goto(APP); pg.wait_for_timeout(500)
    check("ricaricando senza dire niente resta l'italiano",
          pg.locator("#q").get_attribute("placeholder") == "Cerca")
    pg.click("#menuBtn"); pg.wait_for_timeout(250)
    check("e la bandierina accesa e' il tricolore",
          pg.locator(".lingue .bnd.ora").get_attribute("data-lingua") == "it")
    pg.locator('.lingue [data-lingua="en"]').click(); pg.wait_for_timeout(700)
    check("e si torna indietro", pg.locator("#q").get_attribute("placeholder") == "Search")
    ctx.close()

    # ---------- l'indirizzo decide, ed e' quello che fanno gli altri test ----------
    ctx2 = b.new_context(viewport={"width": 1280, "height": 900})
    pg2 = ctx2.new_page(); pg2.on("pageerror", lambda e: errors.append(str(e)))
    pg2.goto(APP + "?lingua=it"); pg2.wait_for_timeout(500)
    check("«?lingua=it» nell'indirizzo apre in italiano",
          pg2.locator("#q").get_attribute("placeholder") == "Cerca")
    pg2.goto(APP); pg2.wait_for_timeout(400)
    check("e quella scelta resta anche togliendolo",
          pg2.locator("#q").get_attribute("placeholder") == "Cerca")
    pg2.goto(APP + "?lingua=en"); pg2.wait_for_timeout(400)
    check("«?lingua=en» la riporta in inglese",
          pg2.locator("#q").get_attribute("placeholder") == "Search")
    pg2.goto(APP + "?lingua=klingon"); pg2.wait_for_timeout(400)
    check("una lingua che non c'e' non rompe niente",
          pg2.locator("#q").get_attribute("placeholder") == "Search")
    ctx2.close()

    # ---------- la pagina pubblicata ----------
    dist = os.path.join(R, "dist", "stick-note.html")
    if os.path.exists(dist):
        ctx3 = b.new_context(viewport={"width": 1280, "height": 900})
        pg3 = ctx3.new_page(); pg3.on("pageerror", lambda e: errors.append(str(e)))
        pg3.goto("file://" + R + "/dist/stick-note.html"); pg3.wait_for_timeout(700)
        check("anche la pagina pubblicata parte in inglese",
              pg3.locator("#q").get_attribute("placeholder") == "Search")
        ctx3.close()

    b.close()

print("\n".join(results)); print("ERRORI:", errors or "nessuno")
