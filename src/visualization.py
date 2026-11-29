import matplotlib

matplotlib.use("Agg")   # salva i grafici su file senza aprire finestre
import matplotlib.pyplot as plt
import seaborn as sns

from .config import ROOT

ORDINE_FASCE = ["Bassa", "Media", "Alta"]


class Grafici:
    """Genera i grafici in PNG nella cartella output/."""

    def __init__(self, analisi):
        self.analisi = analisi
        self.cartella = ROOT / "output"
        self.cartella.mkdir(parents=True, exist_ok=True)

    def _verifica_dati(self, df):
        if df.empty:
            raise ValueError("Non ci sono dati sufficienti per creare il grafico.")

    def _salva(self, figura, nome_file):
        percorso = self.cartella / nome_file
        figura.tight_layout()
        figura.savefig(percorso, dpi=150)
        plt.close(figura)
        return percorso

    def dipendenti_per_reparto(self):
        df = self.analisi.reparti()
        df = df[df["n_dipendenti"] > 0]
        self._verifica_dati(df)
        figura, asse = plt.subplots(figsize=(7, 7))
        asse.pie(df["n_dipendenti"], labels=df["reparto"], autopct="%1.0f%%", startangle=90)
        asse.set_title("Dipendenti per reparto")
        return self._salva(figura, "dipendenti_per_reparto.png")

    def assunzioni_per_anno(self):
        df = self.analisi.trend_assunzioni()
        self._verifica_dati(df)
        figura, asse = plt.subplots(figsize=(8, 5))
        asse.plot(df["anno"], df["n_assunzioni"], marker="o")
        asse.set_xticks(df["anno"])
        asse.set_title("Assunzioni per anno")
        asse.set_xlabel("Anno")
        asse.set_ylabel("Numero di assunzioni")
        return self._salva(figura, "assunzioni_per_anno.png")

    def stipendio_medio_per_reparto(self):
        df = self.analisi.reparti()
        self._verifica_dati(df)
        figura, asse = plt.subplots(figsize=(8, 5))
        asse.bar(df["reparto"], df["stipendio_medio"].fillna(0))
        asse.set_title("Stipendio medio per reparto")
        asse.set_ylabel("Euro")
        asse.tick_params(axis="x", rotation=45)
        return self._salva(figura, "stipendio_medio_per_reparto.png")

    def boxplot_stipendi(self):
        df = self.analisi.fasce_stipendio()
        self._verifica_dati(df)
        df["stipendio"] = df["stipendio"].astype(float)
        figura, asse = plt.subplots(figsize=(9, 5))
        sns.boxplot(data=df, x="reparto", y="stipendio", ax=asse)
        asse.set_title("Distribuzione degli stipendi per reparto")
        asse.tick_params(axis="x", rotation=45)
        return self._salva(figura, "boxplot_stipendi.png")

    def fasce_di_stipendio(self):
        df = self.analisi.fasce_stipendio()
        self._verifica_dati(df)
        conteggi = df["fascia_stipendio"].value_counts().reindex(ORDINE_FASCE).dropna()
        figura, asse = plt.subplots(figsize=(6, 6))
        asse.pie(conteggi, labels=conteggi.index, autopct="%1.0f%%", startangle=90)
        asse.set_title("Fasce di stipendio")
        return self._salva(figura, "fasce_di_stipendio.png")

    def genera_tutti(self):
        return [
            self.dipendenti_per_reparto(),
            self.assunzioni_per_anno(),
            self.stipendio_medio_per_reparto(),
            self.boxplot_stipendi(),
            self.fasce_di_stipendio(),
        ]