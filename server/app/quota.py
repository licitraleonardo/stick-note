"""Quanto si e' speso, e - quando c'e' un limite - quante prove restano.

Due cose in una classe sola perche' il resto del codice le chiede insieme:
prima di lavorare domanda "posso?", dopo dice "e' costato tanto".

**Le prove sono spente di default** (`QUOTA_LIBERA`). Sono nate quando questo
backend era una demo pubblica senza accesso: senza un limite per persona,
chiunque avesse l'indirizzo poteva bruciare la giornata di chi paga. Con
l'accesso e il consumo in chiaro quel ruolo lo fa il tetto di spesa, che e'
uno solo e si vede. Riaccenderle vuol dire mettere QUOTA_LIBERA=0.

Lo stato puo' stare su disco: `Quota(archivio=...)` vuole un oggetto con
`leggi()` e `scrivi(stato)`, e cosi' il consumo sopravvive a un riavvio e
diventa uno storico da mostrare. Senza archivio resta in memoria, che e'
quello che fanno i test e chiunque monti questo backend da solo.
"""
import datetime, threading
from . import config

TIPI = {"onboarding": lambda: config.QUOTA_ONBOARDING, "ingest": lambda: config.QUOTA_INGEST,
        "nota": lambda: config.QUOTA_NOTA, "dettatura": lambda: config.QUOTA_DETTATURA}

SENZA_LIMITE = -1          # quello che "rimaste" risponde quando non si conta
GIORNI_DA_TENERE = 90


def _oggi():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


class Quota:
    def __init__(self, archivio=None):
        self._lock = threading.Lock()
        self._archivio = archivio
        self._giorno = _oggi()
        self._usate = {}      # (cliente, tipo) -> quante, solo per oggi
        self._spesa = 0.0     # quanto e' costata la giornata, in euro
        self._chi = {}        # cliente -> quanto ha speso oggi
        self._storia = {}     # giorno -> {"spesa": euro, "chi": {cliente: euro}}
        if archivio:
            try:
                d = archivio.leggi() or {}
                self._storia = d.get("giorni") or {}
                oggi = self._storia.get(self._giorno) or {}
                self._spesa = float(oggi.get("spesa") or 0)
                self._chi = dict(oggi.get("chi") or {})
            except Exception:
                pass          # un archivio illeggibile non deve impedire di lavorare

    # ---- il giorno ----

    def _giro_di_mezzanotte(self):
        if self._giorno != _oggi():
            self._giorno, self._usate, self._spesa, self._chi = _oggi(), {}, 0.0, {}

    def _salva(self):
        """Da chiamare col lock in mano."""
        if not self._archivio:
            return
        self._storia[self._giorno] = {"spesa": round(self._spesa, 6), "chi": dict(self._chi)}
        for g in sorted(self._storia)[:-GIORNI_DA_TENERE]:
            self._storia.pop(g, None)
        try:
            self._archivio.scrivi({"giorni": self._storia})
        except Exception:
            pass              # meglio perdere il conto che la richiesta di chi sta lavorando

    # ---- le prove, quando ci sono ----

    def totale(self, tipo):
        if config.QUOTA_LIBERA:
            return SENZA_LIMITE
        return TIPI.get(tipo, lambda: 0)()

    def rimaste(self, cliente, tipo):
        if config.QUOTA_LIBERA:
            return SENZA_LIMITE
        with self._lock:
            self._giro_di_mezzanotte()
            return max(0, self.totale(tipo) - self._usate.get((cliente, tipo), 0))

    def prendi(self, cliente, tipo):
        """Segna una prova come usata. Torna False se non ne restava nessuna."""
        if config.QUOTA_LIBERA:
            return True
        with self._lock:
            self._giro_di_mezzanotte()
            usate = self._usate.get((cliente, tipo), 0)
            if usate >= self.totale(tipo): return False
            self._usate[(cliente, tipo)] = usate + 1
            return True

    def rendi(self, cliente, tipo):
        """Ridà la prova: la chiamata è fallita per colpa nostra, non si paga."""
        if config.QUOTA_LIBERA:
            return
        with self._lock:
            k = (cliente, tipo)
            if self._usate.get(k): self._usate[k] -= 1

    # ---- la spesa ----

    def spesa_finita(self):
        with self._lock:
            self._giro_di_mezzanotte()
            return self._spesa >= config.DAILY_BUDGET_EUR

    def spesa_oggi(self):
        with self._lock:
            self._giro_di_mezzanotte()
            return round(self._spesa, 4)

    def segna_spesa(self, euro, cliente=""):
        with self._lock:
            self._giro_di_mezzanotte()
            quanto = max(0.0, float(euro or 0))
            self._spesa += quanto
            if cliente:
                self._chi[cliente] = round(self._chi.get(cliente, 0.0) + quanto, 6)
            self._salva()

    def andamento(self, cliente="", giorni=30):
        """Gli ultimi giorni: [{giorno, spesa, tua}], dal piu' vecchio.

        "spesa" e' il totale di tutti, "tua" e' la parte di chi chiede. Chi
        guarda vede quanto consuma lui dentro quanto consuma il servizio: senza
        il totale non si capisce perche' il tetto si avvicina.
        """
        with self._lock:
            self._giro_di_mezzanotte()
            viva = dict(self._storia)
            viva[self._giorno] = {"spesa": round(self._spesa, 6), "chi": dict(self._chi)}
            fuori = []
            for g in sorted(viva)[-max(1, int(giorni)):]:
                d = viva[g] or {}
                fuori.append({"giorno": g, "spesa": round(float(d.get("spesa") or 0), 4),
                              "tua": round(float((d.get("chi") or {}).get(cliente, 0)), 4)})
            return fuori
