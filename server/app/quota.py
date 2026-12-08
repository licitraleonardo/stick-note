"""Quante prove restano a una persona, e quanto si è speso oggi.

Sta in memoria: è pensata per girare in una sola macchina (il deploy usa
`flyctl deploy --ha=false`). Si azzera a mezzanotte UTC, ma anche a ogni
riavvio: vedi "Il tetto di spesa è in memoria" in server/README.md. Se un
giorno servisse di più, qui va messo un archivio condiviso: il resto del
codice parla solo con questa classe.
"""
import datetime, threading
from . import config

TIPI = {"onboarding": lambda: config.QUOTA_ONBOARDING, "ingest": lambda: config.QUOTA_INGEST,
        "nota": lambda: config.QUOTA_NOTA, "dettatura": lambda: config.QUOTA_DETTATURA}

def _oggi():
    return datetime.datetime.now(datetime.timezone.utc).date()

class Quota:
    def __init__(self):
        self._lock = threading.Lock()
        self._giorno = _oggi()
        self._usate = {}      # (cliente, tipo) -> quante
        self._spesa = 0.0

    def _giro_di_mezzanotte(self):
        if self._giorno != _oggi():
            self._giorno, self._usate, self._spesa = _oggi(), {}, 0.0

    def totale(self, tipo):
        return TIPI.get(tipo, lambda: 0)()

    def rimaste(self, cliente, tipo):
        with self._lock:
            self._giro_di_mezzanotte()
            return max(0, self.totale(tipo) - self._usate.get((cliente, tipo), 0))

    def spesa_finita(self):
        with self._lock:
            self._giro_di_mezzanotte()
            return self._spesa >= config.DAILY_BUDGET_EUR

    def spesa_oggi(self):
        with self._lock:
            self._giro_di_mezzanotte()
            return round(self._spesa, 4)

    def prendi(self, cliente, tipo):
        """Segna una prova come usata. Torna False se non ne restava nessuna."""
        with self._lock:
            self._giro_di_mezzanotte()
            usate = self._usate.get((cliente, tipo), 0)
            if usate >= self.totale(tipo): return False
            self._usate[(cliente, tipo)] = usate + 1
            return True

    def rendi(self, cliente, tipo):
        """Ridà la prova: la chiamata è fallita per colpa nostra, non si paga."""
        with self._lock:
            k = (cliente, tipo)
            if self._usate.get(k): self._usate[k] -= 1

    def segna_spesa(self, euro):
        with self._lock:
            self._giro_di_mezzanotte()
            self._spesa += max(0.0, float(euro or 0))
