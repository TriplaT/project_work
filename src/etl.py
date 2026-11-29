import numpy as np
import pandas as pd
from sqlalchemy import text

from .config import load_settings
from .utilita import FORMATO_EMAIL

STIPENDIO_MINIMO = 700
CORREZIONI_CATEGORIE = {"Snack&Beverage": "Snack & Beverage", "Accessori_Tech": "Accessori Tech"}
NOMI_DA_SCARTARE = ("articolo misterioso",)
COLONNE_FILE_DIPENDENTI = ["nome", "cognome", "email", "data_assunzione", "stipendio", "reparto"]
COLONNE_DIPENDENTE = ["nome", "cognome", "email", "data_assunzione", "stipendio", "id_dipartimento"]
ID_TABELLE = {
    "dipartimento": "id",
    "prodotto": "id",
    "dipendente": "id",
    "vendita": "id_transazione",
}


# ---------- Funzioni di supporto ----------

def pulisci_testo(serie, maiuscole=False):
    """Toglie spazi in eccesso; i testi vuoti diventano mancanti."""
    serie = serie.astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    serie = serie.replace("", pd.NA)
    return serie.str.title() if maiuscole else serie


def converti_numero(valore):
    """Converte '1.234,50' / '12,5' / 12.5 in numero. Se non riesce: NaN."""
    if pd.isna(valore):
        return np.nan
    testo = str(valore).strip()
    if "," in testo:
        testo = testo.replace(".", "").replace(",", ".")
    return pd.to_numeric(testo, errors="coerce")


def pulisci_data(serie):
    """Converte testi in date (giorno prima del mese). Se non riesce: NaT."""
    return pd.to_datetime(serie.astype("string"), format="mixed", dayfirst=True, errors="coerce")


# ---------- Una funzione di pulizia per tabella ----------

def pulisci_dipartimento(df):
    df = df.drop_duplicates().copy()
    df["nome_reparto"] = pulisci_testo(df["nome_reparto"], maiuscole=True)
    df["sede_legale"] = pulisci_testo(df["sede_legale"], maiuscole=True)
    df["budget"] = df["budget"].apply(converti_numero)

    df = df.dropna(subset=["nome_reparto"])
    df = df.drop_duplicates(subset=["nome_reparto"]).copy()   # il nome è UNIQUE
    df.loc[df["budget"] < 0, "budget"] = np.nan

    df["sede_legale"] = df["sede_legale"].fillna("Non presente")
    df["budget"] = df["budget"].fillna(df["budget"].median()).fillna(0).round(2)
    return df


def pulisci_dipendente(df):
    df = df.drop_duplicates().copy()
    df["nome"] = pulisci_testo(df["nome"], maiuscole=True)
    df["cognome"] = pulisci_testo(df["cognome"], maiuscole=True)
    df["email"] = pulisci_testo(df["email"]).str.lower()
    if "reparto" in df.columns:
        df["reparto"] = pulisci_testo(df["reparto"], maiuscole=True)
    df["data_assunzione"] = pulisci_data(df["data_assunzione"])
    df["stipendio"] = df["stipendio"].apply(converti_numero)

    df = df.dropna(subset=["nome", "cognome", "data_assunzione"])
    df = df[df["email"].str.contains(FORMATO_EMAIL, na=False)]
    df = df.drop_duplicates(subset=["email"]).copy()          # l'email è UNIQUE

    df["stipendio"] = df["stipendio"].fillna(STIPENDIO_MINIMO).clip(lower=STIPENDIO_MINIMO).round(2)
    return df


def pulisci_prodotto(df):
    df = df.drop_duplicates().copy()
    df["nome"] = pulisci_testo(df["nome"])
    df["categoria"] = pulisci_testo(df["categoria"], maiuscole=True).replace(CORREZIONI_CATEGORIE)
    df["prezzo"] = df["prezzo"].apply(converti_numero)
    df.loc[df["prezzo"] <= 0, "prezzo"] = np.nan

    df = df.dropna(subset=["nome", "categoria"])
    df = df[~df["nome"].str.lower().isin(NOMI_DA_SCARTARE)].copy()

    df["prezzo"] = df["prezzo"].fillna(df["prezzo"].median()).fillna(0).round(2)
    return df


def pulisci_vendita(df):
    df = df.drop_duplicates().copy()
    df["data_vendita"] = pulisci_data(df["data_vendita"])
    df["quantita"] = df["quantita"].apply(converti_numero)
    df.loc[df["quantita"] <= 0, "quantita"] = np.nan

    df = df.dropna(subset=["id_prodotto", "id_dipendente", "data_vendita"]).copy()
    df[["id_prodotto", "id_dipendente"]] = df[["id_prodotto", "id_dipendente"]].astype(int)
    df["quantita"] = df["quantita"].fillna(df["quantita"].median()).fillna(1).round().astype(int)
    return df


# ---------- La pipeline ----------

class PipelineETL:
    PULITORI = {
        "dipartimento": pulisci_dipartimento,
        "prodotto": pulisci_prodotto,
        "dipendente": pulisci_dipendente,
        "vendita": pulisci_vendita,
    }

    def __init__(self, engine, dipartimenti):
        self.engine = engine
        self.dipartimenti = dipartimenti
        self.impostazioni = load_settings()

    def _cartella_output(self):
        cartella = self.impostazioni.output_file.parent
        cartella.mkdir(parents=True, exist_ok=True)
        return cartella

    def riallinea_sequenza(self, tabella):
        """Porta il contatore degli id al valore massimo presente + 1."""
        colonna_id = ID_TABELLE[tabella]
        query = (
            f"SELECT setval(pg_get_serial_sequence('{tabella}', '{colonna_id}'), "
            f"COALESCE((SELECT MAX({colonna_id}) FROM {tabella}), 0) + 1, false)"
        )
        with self.engine.begin() as connessione:
            connessione.execute(text(query))

    def carica(self, df, tabella, colonna_conflitto):
        """Inserisce le righe nuove e aggiorna quelle già presenti (upsert)."""
        if df.empty:
            return 0
        self.riallinea_sequenza(tabella)    # prima: gli id nuovi non devono collidere

        colonne = list(df.columns)
        da_aggiornare = [c for c in colonne if c != colonna_conflitto]

        colonne_sql = ", ".join(colonne)
        valori_sql = ", ".join(f":{c}" for c in colonne)
        aggiornamenti_sql = ", ".join(f"{c} = EXCLUDED.{c}" for c in da_aggiornare)
        query = (
            f"INSERT INTO {tabella} ({colonne_sql}) VALUES ({valori_sql}) "
            f"ON CONFLICT ({colonna_conflitto}) DO UPDATE SET {aggiornamenti_sql}"
        )
        righe = df.astype(object).where(pd.notna(df), None).to_dict(orient="records")
        with self.engine.begin() as connessione:    # se una riga fallisce: rollback totale
            connessione.execute(text(query), righe)

        self.riallinea_sequenza(tabella)    # dopo: se ho scritto id espliciti, il contatore li segue
        return len(righe)
        
    def pulisci_tabella_db(self, tabella):
        """Legge una tabella dal database, la pulisce e la riscrive."""
        if tabella not in self.PULITORI:
            raise ValueError(f"Tabella '{tabella}' non supportata. Valide: {', '.join(self.PULITORI)}")
        colonna_id = ID_TABELLE[tabella]
        cartella = self._cartella_output()

        grezzo = pd.read_sql_query(
            text(f"SELECT * FROM {tabella} ORDER BY {colonna_id}"), con=self.engine
        )
        grezzo.to_csv(cartella / f"{tabella}_sporchi.csv", index=False, encoding="utf-8-sig")

        pulito = self.PULITORI[tabella](grezzo)
        self.carica(pulito, tabella, colonna_id)
        pulito.to_csv(cartella / f"{tabella}_puliti.csv", index=False, encoding="utf-8-sig")

        return {
            "tabella": tabella,
            "righe_lette": len(grezzo),
            "righe_caricate": len(pulito),
            "righe_scartate": len(grezzo) - len(pulito),
        }

    def pulisci_tutte(self):
        return [self.pulisci_tabella_db(tabella) for tabella in ID_TABELLE]

    def collega_reparto(self, df):
        """Sostituisce il nome del reparto con il suo id. Reparto sconosciuto: riga scartata."""
        reparti = self.dipartimenti.elenco()
        mappa = dict(zip(reparti["nome_reparto"].str.lower(), reparti["id"]))
        df = df.copy()
        df["id_dipartimento"] = df["reparto"].str.lower().map(mappa)
        df = df.dropna(subset=["id_dipartimento"]).copy()
        df["id_dipartimento"] = df["id_dipartimento"].astype(int)
        return df

    def importa_dipendenti_da_file(self):
        """Extract dal CSV di input, Transform, Load nel database."""
        percorso = self.impostazioni.input_file
        if not percorso.exists():
            raise FileNotFoundError(f"File di input non trovato: {percorso}")

        grezzo = pd.read_csv(percorso, sep=None, engine="python", encoding="utf-8-sig")
        mancanti = [c for c in COLONNE_FILE_DIPENDENTI if c not in grezzo.columns]
        if mancanti:
            raise ValueError(f"Nel file mancano le colonne: {', '.join(mancanti)}")

        pulito = pulisci_dipendente(grezzo)
        pulito = self.collega_reparto(pulito)[COLONNE_DIPENDENTE]
        scarti = grezzo.loc[~grezzo.index.isin(pulito.index)]

        cartella = self._cartella_output()
        scarti.to_csv(cartella / "scarti_dipendenti.csv", index=False, encoding="utf-8-sig")
        pulito.to_csv(self.impostazioni.output_file, index=False, encoding="utf-8-sig")

        caricate = self.carica(pulito, "dipendente", "email")
        return {
            "righe_lette": len(grezzo),
            "righe_caricate": caricate,
            "righe_scartate": len(scarti),
            "file_scarti": str(cartella / "scarti_dipendenti.csv"),
        }