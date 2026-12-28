import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def nuovo(pg, k, t=""):
    pg.click("#addBtn"); pg.wait_for_timeout(200)
    pg.fill("#fk", k); pg.fill("#ft", t or ("testo di " + k))
    pg.click("#fSave"); pg.wait_for_timeout(300)
def metti_src(pg, k, src):
    """La provenienza la scrive l'agente: qui la mettiamo a mano nei dati."""
    pg.evaluate("""([k, src]) => {
        var a = JSON.parse(localStorage.getItem('postit-miei'));
        a.filter(m => m.k === k).forEach(m => { m.src = src; });
        localStorage.setItem('postit-miei', JSON.stringify(a));
    }""", [k, src])
    pg.wait_for_timeout(600); pg.reload(); pg.wait_for_timeout(700)

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width": 1280, "height": 900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(600)

    nuovo(pg, "Verbale", "quello che si e' detto")
    check("senza provenienza non c'e' nessuna riga", card(pg, "Verbale").locator(".srcs").count() == 0)

    metti_src(pg, "Verbale", [{"n": "riunione.pdf", "u": "/api/fonte/111"}])
    c = card(pg, "Verbale")
    if "open" in (c.get_attribute("class") or ""):     # appena fatto, lo stick e' aperto
        c.locator("[data-a=close]").click(); pg.wait_for_timeout(350)
        c = card(pg, "Verbale")
    check("da chiuso la provenienza non si vede",
          "open" not in (c.get_attribute("class") or "") and not c.locator(".srcs").is_visible())
    c.click(); pg.wait_for_timeout(350)
    c = card(pg, "Verbale")
    check("aprendo lo stick compare", c.locator(".srcs").is_visible())
    a = c.locator(".srcs a")
    check("e' un link", a.count() == 1)
    check(f"punta al file ({a.get_attribute('href')})", a.get_attribute("href") == "/api/fonte/111")
    check("col nome del file scritto", a.inner_text().strip() == "riunione.pdf")
    check("si apre in un'altra scheda", a.get_attribute("target") == "_blank")
    check("senza portarsi dietro la bacheca", "noopener" in (a.get_attribute("rel") or ""))

    # due file per uno stick
    metti_src(pg, "Verbale", [{"n": "riunione.pdf", "u": "/api/fonte/111"},
                              {"n": "appunti.md", "u": "https://esempio.invalid/a.md"}])
    card(pg, "Verbale").click(); pg.wait_for_timeout(350)
    check("due file, due link", card(pg, "Verbale").locator(".srcs a").count() == 2)

    # un nome senza indirizzo resta scritto, ma non e' cliccabile
    metti_src(pg, "Verbale", [{"n": "foglio di carta.txt"}])
    card(pg, "Verbale").click(); pg.wait_for_timeout(350)
    c = card(pg, "Verbale")
    check("senza indirizzo resta solo il nome", c.locator(".srcs span").count() == 1 and c.locator(".srcs a").count() == 0)
    check("ma il nome si legge", "foglio di carta.txt" in c.locator(".srcs").inner_text())

    # un indirizzo che non e' un indirizzo non diventa mai un link
    for brutto in ["javascript:alert(1)", "JaVaScRiPt:alert(1)", "data:text/html,<b>x",
                   "//altrosito.invalid/x", "vbscript:msgbox(1)", " javascript:alert(1)"]:
        metti_src(pg, "Verbale", [{"n": "trappola.pdf", "u": brutto}])
        card(pg, "Verbale").click(); pg.wait_for_timeout(300)
        c = card(pg, "Verbale")
        check(f"«{brutto[:28]}» non diventa un link", c.locator(".srcs a").count() == 0 and c.locator(".srcs span").count() == 1)

    # il nome e' testo, non HTML
    metti_src(pg, "Verbale", [{"n": "<img src=x onerror=alert(1)>.pdf", "u": "/api/fonte/9"}])
    card(pg, "Verbale").click(); pg.wait_for_timeout(300)
    c = card(pg, "Verbale")
    check("un nome con dentro dell'HTML resta scritto cosi'",
          c.locator(".srcs img").count() == 0 and "onerror" in c.locator(".srcs").inner_text())

    # il resto dello stick non si tocca
    check("il titolo e' ancora li'", card(pg, "Verbale").locator(".k").inner_text().strip() == "Verbale")
    check("e la descrizione pure", "quello che si e' detto" in card(pg, "Verbale").locator(".t").inner_text())
    ctx.close(); b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")
