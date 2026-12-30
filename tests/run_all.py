"""Ricostruisce dist/ e lancia tutti i test Playwright.

Uso:
  pip install playwright && playwright install chromium
  python tests/run_all.py            # ricostruisce dist/ e lancia i test
  python tests/run_all.py --no-build # solo i test
Con un Chrome già installato:  CHROME=/percorso/chrome python tests/run_all.py
"""
import functools, http.server, os, subprocess, sys, threading

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = ["test_demo", "test_views", "test_grp", "test_layout", "test_sec", "test_frecce", "test_icone", "test_migrazione", "test_annulla", "test_promemoria", "test_fonte", "test_comandi", "test_senso", "test_lingua", "test_accesso_menu", "test_bozza", "test_onboarding", "test_riassumi", "test_box", "test_consumi", "test_chiave", "test_nota", "test_vista_agente", "test_tools"]

# i test stampano frecce e lettere accentate: senza questo, su Windows lo stdout
# di default (cp1252) fa fallire la stampa invece del test
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def pytest_server():
    """I test del backend (server/tests). Saltati se le sue dipendenze non ci sono."""
    import importlib.util
    manca = [m for m in ("pytest", "fastapi", "langgraph", "anthropic") if importlib.util.find_spec(m) is None]
    if manca:
        print("server: saltato, manca " + ", ".join(manca) + " (pip install -r server/requirements-dev.txt)")
        return 0
    out = subprocess.run([sys.executable, "-m", "pytest", os.path.join(R, "server", "tests"), "-q"],
                         capture_output=True, text=True, encoding="utf-8", timeout=600, env=ENV, cwd=R)
    righe = [l for l in (out.stdout or "").strip().splitlines() if l.strip()]
    print("server:", righe[-1] if righe else "nessun esito")
    if out.returncode:
        for l in righe[-25:]:
            print("   ", l)
    return 1 if out.returncode else 0


def main():
    if "--no-build" not in sys.argv:
        print("Ricostruisco dist/ ...")
        subprocess.run([sys.executable, os.path.join(R, "demo", "make_demo.py")], check=True, env=ENV)
    os.makedirs(os.path.join(R, "tests", "shots"), exist_ok=True)
    # test_sec apre l'app dentro un iframe sandbox servito da qui
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), functools.partial(Quiet, directory=os.path.join(R, "tests", "srv")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = 0
    for t in TESTS:
        out = subprocess.run([sys.executable, os.path.join(R, "tests", t + ".py")], capture_output=True, text=True, encoding="utf-8", timeout=600, env=ENV)
        lines = out.stdout.splitlines()
        ok = sum(1 for l in lines if l.startswith("OK "))
        fails = [l for l in lines if l.startswith("FAIL ")]
        errs = [l for l in lines if l.startswith("ERRORI:") and "nessuno" not in l]
        crashed = out.returncode != 0
        print(f"{t}: {ok} ok, {len(fails)} fail" + (" | si è fermato" if crashed else ""))
        for l in fails + errs:
            print("   ", l)
        if crashed:
            print("   ", (out.stderr.strip().splitlines() or [""])[-1])
        bad += len(fails) + len(errs) + (1 if crashed else 0)
    srv.shutdown()
    bad += pytest_server()
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
