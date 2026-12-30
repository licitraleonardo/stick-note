"""La voce per entrare e uscire sta nel menu, e solo se c'e' chi la serve.

L'app da sola non sa niente di account: entrare e uscire riguardano un
server che qui non c'e'. Se pero' qualcuno la monta dietro un backend,
quel qualcuno mette window.snVoci e l'app gli fa posto nel suo menu,
invece di lasciargli piantare un pulsante sopra gli stick.
"""
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.on("pageerror", lambda e: errors.append(str(e)))

    # --- senza nessuno che la serve, la voce non c'e' ---
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(300)
    pg.locator("#menuBtn").click(); pg.wait_for_timeout(150)
    check("da sola l'app non parla di accesso",
          pg.locator('#menu [data-m="fuori0"]').count() == 0)
    # Il tema adesso e' un'icona accanto alle bandiere, non una voce
    # scritta: cercarne il nome nel testo non direbbe piu' niente.
    check("il menu resta quello di sempre",
          pg.locator("#menu .lingue .tema").count() == 1 and
          pg.locator("#menu .lingue .bnd").count() == 2)
    check("e senza server non ha mucchietti vuoti",
          pg.locator("#menu .mucchio").count() == 0)
    pg.keyboard.press("Escape")

    # --- con qualcuno che la serve, la voce compare e funziona ---
    pg.evaluate("""() => {
      window.__chiamato = 0;
      window.snVoci = [{voce: "Esci", fai: function(){ window.__chiamato++; }}];
    }""")
    pg.locator("#menuBtn").click(); pg.wait_for_timeout(150)
    voce = pg.locator('#menu [data-m="fuori0"]')
    check("la voce compare nel menu", voce.count() == 1)
    check("con le parole di chi la serve", voce.inner_text().strip() == "Esci")
    voce.click(); pg.wait_for_timeout(150)
    check("cliccarla chiama chi l'ha messa", pg.evaluate("window.__chiamato") == 1)
    check("e il menu si chiude", not pg.locator("#menu").evaluate("e => e.classList.contains('show')"))

    # --- il menu si rifa' a ogni apertura: la voce segue lo stato ---
    pg.evaluate("""() => { window.snVoci = [{voce: "Entra", fai: function(){}}]; }""")
    pg.locator("#menuBtn").click(); pg.wait_for_timeout(150)
    check("la voce cambia quando cambia lo stato",
          pg.locator('#menu [data-m="fuori0"]').inner_text().strip() == "Entra")
    pg.keyboard.press("Escape")

    # --- una voce vuota non lascia un pulsante cieco ---
    pg.evaluate("""() => { window.snVoci = [{voce: "", fai: function(){}}]; }""")
    pg.locator("#menuBtn").click(); pg.wait_for_timeout(150)
    check("senza parole niente voce", pg.locator('#menu [data-m="fuori0"]').count() == 0)
    pg.keyboard.press("Escape")

    # --- piu' voci, e quelle che si accendono hanno la spunta ---
    pg.evaluate("""() => {
      window.__fatto = [];
      window.snVoci = [
        {voce: "Esci", fai: function(){ window.__fatto.push("esci"); }},
        {voce: "Sincronizza", ck: true, fai: function(){ window.__fatto.push("sinc"); }},
        {voce: "Cancella il profilo", ck: false, fai: function(){ window.__fatto.push("via"); }}
      ];
    }""")
    pg.locator("#menuBtn").click(); pg.wait_for_timeout(150)
    check("le voci stanno tutte nel menu, in ordine",
          [pg.locator('#menu [data-m="fuori%d"]' % i).inner_text().strip() for i in range(3)]
          == ["Esci", "Sincronizza", "Cancella il profilo"])
    check("quella accesa ha la spunta",
          pg.locator('#menu [data-m="fuori1"] .ck svg').count() == 1)
    check("quella spenta tiene il posto ma non la spunta",
          pg.locator('#menu [data-m="fuori2"] .ck svg').count() == 0
          and pg.locator('#menu [data-m="fuori2"] .ck').count() == 1)
    check("e quella senza interruttore non ha ne' l'uno ne' l'altro",
          pg.locator('#menu [data-m="fuori0"] .ck').count() == 0)
    pg.locator('#menu [data-m="fuori2"]').click(); pg.wait_for_timeout(150)
    check("si clicca quella giusta, non la prima",
          pg.evaluate("() => window.__fatto") == ["via"])

    b.close()

for r in results: print(r)
if errors: print("ERRORI JS:", errors)
fail = sum(1 for r in results if r.startswith("FAIL")) + len(errors)
print(f"test_accesso_menu: {len(results) - sum(1 for r in results if r.startswith('FAIL'))} ok, {fail} fail")
raise SystemExit(1 if fail else 0)
