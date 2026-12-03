import os
import csv
import pandas as pd
from openai import OpenAI, OpenAIError

try:
    from google.cloud import bigquery
    from google.api_core.exceptions import GoogleAPIError
    from google.auth.exceptions import DefaultCredentialsError
except ImportError:
    bigquery = None

CARTELLA_PROGETTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARTELLA_CONFIG = os.path.join(CARTELLA_PROGETTO, "config")
PERCORSO_CREDENZIALI_GOOGLE = os.path.join(CARTELLA_CONFIG, "credentials google platform.json")


class ErroreIA(Exception):
    """Errore nelle chiamate a OpenAI o a Google, con messaggio leggibile."""


class ChatOpenAI:
    """Invia dati (DataFrame) a OpenAI e restituisce l'analisi in testo."""

    def __init__(self, percorso_csv=None, nome_chiave="OPENAI_API_KEY"):
        if percorso_csv is None:
            percorso_csv = os.path.join(CARTELLA_CONFIG, "openai_key.csv")
        api_key = self._leggi_chiave_da_csv(percorso_csv, nome_chiave)
        self.client = OpenAI(api_key=api_key)

    @staticmethod
    def _leggi_chiave_da_csv(percorso, nome_chiave):
        with open(percorso, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for riga in reader:
                if riga["nome"] == nome_chiave:
                    return riga["valore"].strip()
        raise ValueError(f"chiave '{nome_chiave}' non trovata in {percorso}")

    def analizza_con_chat(self, dati, domanda="Riassumi i dati principali.", max_righe=50):
        df = dati if isinstance(dati, pd.DataFrame) else pd.DataFrame(dati)
        if df.empty:
            return "Nessun dato da analizzare."

        tabella_testuale = df.head(max_righe).to_markdown(index=False)
        prompt_utente = f"""
        Ecco i dati:
        {tabella_testuale}

        {domanda}
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "Sei un analista dati conciso e professionale. Rispondi in italiano.",
                    },
                    {"role": "user", "content": prompt_utente},
                ],
                temperature=0.5,
            )
        except OpenAIError as errore:
            raise ErroreIA(f"errore OpenAI: {errore}") from errore
        return response.choices[0].message.content


class EstrattoreGA4:
    """Estrae dati di Google Analytics 4 da BigQuery e li restituisce in un DataFrame."""

    def __init__(self, tabella="bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*"):
        if bigquery is None:
            raise ErroreIA(
                "pacchetto mancante: installa google-cloud-bigquery e db-dtypes"
            )
        if os.path.exists(PERCORSO_CREDENZIALI_GOOGLE):
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = PERCORSO_CREDENZIALI_GOOGLE

        self.tabella = tabella
        try:
            self.client = bigquery.Client()
        except DefaultCredentialsError as errore:
            raise ErroreIA("credenziali Google non trovate: controlla il file json") from errore

    def estrai_eventi(self, data_inizio="20201101", data_fine="20201130"):
        query = f"""
            SELECT
                event_name,
                COUNT(*) AS tot_eventi,
                COUNT(DISTINCT user_pseudo_id) AS utenti_unici
            FROM `{self.tabella}`
            WHERE _TABLE_SUFFIX BETWEEN '{data_inizio}' AND '{data_fine}'
            GROUP BY event_name
            ORDER BY tot_eventi DESC
            LIMIT 20
        """
        try:
            return self.client.query(query).to_dataframe()
        except GoogleAPIError as errore:
            raise ErroreIA(f"errore Google BigQuery: {errore}") from errore