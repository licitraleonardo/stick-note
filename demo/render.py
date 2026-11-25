import base64, sys, json, os
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import svgs
from playwright.sync_api import sync_playwright
out = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
    pg = b.new_page(device_scale_factor=2)
    for name in ["git", "wip", "piramide", "termini"]:
        pg.set_content('<html><body style="margin:0;background:transparent">' + getattr(svgs, name)() + '</body></html>')
        png = pg.locator("svg").screenshot(type="png", omit_background=True)
        open(os.path.join(D, name + ".png"), "wb").write(png)
        out[name] = "data:image/png;base64," + base64.b64encode(png).decode()
        print(name, len(png))
    b.close()
json.dump(out, open(os.path.join(D, "imgs.json"), "w", encoding="utf-8"))
