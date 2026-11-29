import numpy as np
import pandas as pd
from sqlalchemy import text


class Analisi:
    """Letture dalle VIEW e calcoli con pandas e numpy."""

    def __init__(self, engine):
        self.engine = engine

    def _leggi(self, query):
        return pd.read_sql_query(text(query), con=self.engine)

    def reparti(self):
        return self._leggi("SELECT * FROM vw_fotografia_reparti ORDER BY reparto")

    def trend_assunzioni(self):
        return self._leggi("SELECT * FROM vw_trend_assunzioni ORDER BY anno")

    def fasce_stipendio(self):
        return self._leggi("SELECT * FROM vw_fasce_stipendio ORDER BY stipendio DESC")

    def riepilogo_stipendi(self):
        """Statistiche sugli stipendi: media, mediana, deviazione, minimo, massimo."""
        df = self._leggi(
            "SELECT nome, cognome, stipendio FROM dipendente WHERE stipendio IS NOT NULL"
        )
        if df.empty:
            return {}
        stipendi = df["stipendio"].astype(float)
        valori = stipendi.to_numpy()
        piu_pagato = df.loc[stipendi.idxmax()]
        meno_pagato = df.loc[stipendi.idxmin()]
        return {
            "numero_dipendenti": len(valori),
            "stipendio_medio": round(float(np.mean(valori)), 2),
            "stipendio_mediano": round(float(np.median(valori)), 2),
            "deviazione_standard": round(float(np.std(valori)), 2),
            "stipendio_minimo": float(np.min(valori)),
            "stipendio_massimo": float(np.max(valori)),
            "piu_pagato": f"{piu_pagato['nome']} {piu_pagato['cognome']}",
            "meno_pagato": f"{meno_pagato['nome']} {meno_pagato['cognome']}",
        }