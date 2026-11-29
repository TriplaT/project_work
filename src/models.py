from datetime import datetime
import pandas as pd
from sqlalchemy import text

from .config import load_settings
from .utilita import converti_data


class TabellaBase:
    """Operazioni comuni a tutte le tabelle."""

    NOME_TABELLA = ""
    COLONNA_ID = "id"
    COLONNA_NOME = ""          # colonna usata per trovare una riga dal nome
    QUERY_ELENCO = ""          # SELECT con JOIN: mostra i nomi al posto degli id
    ORDINA_PER = "id"
    CONDIZIONE_RICERCA = ""    # condizione WHERE della ricerca (usa :t)
    QUERY_STATISTICHE = ""
    CAMPI_MODIFICABILI = ()
    CONVERSIONI = {}           # campo -> funzione che converte il valore digitato

    def __init__(self, engine):
        self.engine = engine

    def _leggi(self, query, parametri=None):
        """Esegue una SELECT e restituisce un DataFrame."""
        return pd.read_sql_query(text(query), con=self.engine, params=parametri)

    def _esegui(self, query, parametri):
        """Esegue INSERT/UPDATE in una transazione. Restituisce le righe toccate."""
        with self.engine.begin() as connessione:
            risultato = connessione.execute(text(query), parametri)
            return risultato.rowcount

    def elenco(self):
        return self._leggi(f"{self.QUERY_ELENCO} ORDER BY {self.ORDINA_PER}")

    def cerca(self, testo):
        query = f"{self.QUERY_ELENCO} WHERE {self.CONDIZIONE_RICERCA} ORDER BY {self.ORDINA_PER}"
        return self._leggi(query, {"t": f"%{testo.strip()}%"})

    def statistiche(self):
        return self._leggi(self.QUERY_STATISTICHE)

    def id_da_nome(self, nome):
        """Trova l'id di una riga a partire dal suo nome."""
        query = (
            f"SELECT {self.COLONNA_ID} FROM {self.NOME_TABELLA} "
            f"WHERE LOWER({self.COLONNA_NOME}) = LOWER(:n)"
        )
        trovati = self._leggi(query, {"n": nome.strip()})
        if trovati.empty:
            raise ValueError(f"'{nome}' non trovato nella tabella {self.NOME_TABELLA}.")
        if len(trovati) > 1:
            raise ValueError(f"'{nome}' compare più volte in {self.NOME_TABELLA}.")
        return int(trovati.iloc[0, 0])

    def _prepara(self, campo, valore):
        """Le classi figlie la ridefiniscono per tradurre nomi in id."""
        return campo, valore

    def modifica_campo(self, id_riga, campo, valore):
        if campo not in self.CAMPI_MODIFICABILI:
            validi = ", ".join(self.CAMPI_MODIFICABILI)
            raise ValueError(f"Campo '{campo}' non modificabile. Campi validi: {validi}")
        if campo in self.CONVERSIONI:
            valore = self.CONVERSIONI[campo](valore)
        colonna, valore = self._prepara(campo, valore)

        query = f"UPDATE {self.NOME_TABELLA} SET {colonna} = :valore WHERE {self.COLONNA_ID} = :id"
        righe = self._esegui(query, {"valore": valore, "id": id_riga})
        if righe == 0:
            raise ValueError(f"Nessuna riga con id {id_riga} in {self.NOME_TABELLA}.")

    def esporta_csv(self):
        """Salva l'elenco (con i nomi, non gli id) nella cartella di output."""
        cartella = load_settings().output_file.parent
        cartella.mkdir(parents=True, exist_ok=True)
        percorso = cartella / f"{self.NOME_TABELLA}.csv"
        self.elenco().to_csv(percorso, index=False, encoding="utf-8-sig")
        return percorso


class Dipartimento(TabellaBase):
    NOME_TABELLA = "dipartimento"
    COLONNA_NOME = "nome_reparto"
    QUERY_ELENCO = "SELECT id, nome_reparto, sede_legale, budget FROM dipartimento"
    CONDIZIONE_RICERCA = "nome_reparto ILIKE :t OR sede_legale ILIKE :t"
    QUERY_STATISTICHE = "SELECT * FROM vw_fotografia_reparti ORDER BY reparto"
    CAMPI_MODIFICABILI = ("nome_reparto", "sede_legale", "budget")
    CONVERSIONI = {"budget": float}

    def inserisci(self, nome_reparto, sede_legale, budget):
        query = (
            "INSERT INTO dipartimento (nome_reparto, sede_legale, budget) "
            "VALUES (:nome, :sede, :budget)"
        )
        self._esegui(query, {"nome": nome_reparto, "sede": sede_legale, "budget": budget})


class Dipendente(TabellaBase):
    NOME_TABELLA = "dipendente"
    COLONNA_NOME = "email"     # il nome non è unico, l'email sì
    QUERY_ELENCO = """
        SELECT e.id, e.nome, e.cognome, e.email, e.data_assunzione,
               e.stipendio, d.nome_reparto AS reparto
        FROM dipendente e
        LEFT JOIN dipartimento d ON d.id = e.id_dipartimento
    """
    ORDINA_PER = "e.id"
    CONDIZIONE_RICERCA = "e.cognome ILIKE :t OR e.nome ILIKE :t OR d.nome_reparto ILIKE :t"
    QUERY_STATISTICHE = """
        SELECT fascia_stipendio, COUNT(*) AS n_dipendenti,
               ROUND(AVG(stipendio), 2) AS stipendio_medio
        FROM vw_fasce_stipendio
        GROUP BY fascia_stipendio
        ORDER BY stipendio_medio
    """
    CAMPI_MODIFICABILI = ("nome", "cognome", "email", "data_assunzione", "stipendio", "reparto")
    CONVERSIONI = {"stipendio": float, "data_assunzione": converti_data}

    def __init__(self, engine, dipartimenti):
        super().__init__(engine)
        self.dipartimenti = dipartimenti

    def _prepara(self, campo, valore):
        if campo == "reparto":
            return "id_dipartimento", self.dipartimenti.id_da_nome(valore)
        return campo, valore

    def id_da_email(self, email):
        return self.id_da_nome(email)

    def email_esiste(self, email):
        query = "SELECT COUNT(*) AS n FROM dipendente WHERE LOWER(email) = LOWER(:e)"
        conteggio = self._leggi(query, {"e": email.strip()})
        return int(conteggio.iloc[0, 0]) > 0

    def inserisci(self, nome, cognome, email, data_assunzione, stipendio, nome_reparto):
        id_dipartimento = self.dipartimenti.id_da_nome(nome_reparto)
        query = (
            "INSERT INTO dipendente "
            "(nome, cognome, email, data_assunzione, stipendio, id_dipartimento) "
            "VALUES (:nome, :cognome, :email, :data, :stipendio, :id_dip)"
        )
        self._esegui(query, {
            "nome": nome, "cognome": cognome, "email": email.strip().lower(),
            "data": data_assunzione, "stipendio": stipendio, "id_dip": id_dipartimento,
        })


class Prodotto(TabellaBase):
    NOME_TABELLA = "prodotto"
    COLONNA_NOME = "nome"
    QUERY_ELENCO = "SELECT id, nome, prezzo, categoria FROM prodotto"
    CONDIZIONE_RICERCA = "nome ILIKE :t OR categoria ILIKE :t"
    QUERY_STATISTICHE = """
        SELECT categoria, COUNT(*) AS n_prodotti,
               ROUND(AVG(prezzo), 2) AS prezzo_medio,
               MIN(prezzo) AS prezzo_minimo, MAX(prezzo) AS prezzo_massimo
        FROM prodotto
        GROUP BY categoria
        ORDER BY categoria
    """
    CAMPI_MODIFICABILI = ("nome", "prezzo", "categoria")
    CONVERSIONI = {"prezzo": float}

    def inserisci(self, nome, prezzo, categoria):
        query = "INSERT INTO prodotto (nome, prezzo, categoria) VALUES (:nome, :prezzo, :categoria)"
        self._esegui(query, {"nome": nome, "prezzo": prezzo, "categoria": categoria})


class Vendita(TabellaBase):
    NOME_TABELLA = "vendita"
    COLONNA_ID = "id_transazione"
    QUERY_ELENCO = """
        SELECT v.id_transazione, p.nome AS prodotto,
               e.nome || ' ' || e.cognome AS dipendente,
               v.data_vendita, v.quantita, p.prezzo,
               ROUND(p.prezzo * v.quantita, 2) AS totale
        FROM vendita v
        LEFT JOIN prodotto p ON p.id = v.id_prodotto
        LEFT JOIN dipendente e ON e.id = v.id_dipendente
    """
    ORDINA_PER = "v.id_transazione"
    CONDIZIONE_RICERCA = "p.nome ILIKE :t OR e.cognome ILIKE :t"
    QUERY_STATISTICHE = """
        SELECT p.nome AS prodotto, SUM(v.quantita) AS pezzi_venduti,
               ROUND(SUM(v.quantita * p.prezzo), 2) AS incasso
        FROM vendita v
        JOIN prodotto p ON p.id = v.id_prodotto
        GROUP BY p.nome
        ORDER BY incasso DESC
    """
    CAMPI_MODIFICABILI = ("prodotto", "dipendente", "data_vendita", "quantita")
    CONVERSIONI = {"quantita": int, "data_vendita": converti_data}

    def __init__(self, engine, prodotti, dipendenti):
        super().__init__(engine)
        self.prodotti = prodotti
        self.dipendenti = dipendenti

    def _prepara(self, campo, valore):
        if campo == "prodotto":
            return "id_prodotto", self.prodotti.id_da_nome(valore)
        if campo == "dipendente":   # il dipendente si indica con la sua email
            return "id_dipendente", self.dipendenti.id_da_email(valore)
        return campo, valore

    def inserisci(self, nome_prodotto, email_dipendente, quantita, data_vendita=None):
        id_prodotto = self.prodotti.id_da_nome(nome_prodotto)
        id_dipendente = self.dipendenti.id_da_email(email_dipendente)
        if data_vendita is None:
            data_vendita = datetime.now()
        query = (
            "INSERT INTO vendita (id_prodotto, id_dipendente, data_vendita, quantita) "
            "VALUES (:id_prod, :id_dip, :data, :quantita)"
        )
        self._esegui(query, {
            "id_prod": id_prodotto, "id_dip": id_dipendente,
            "data": data_vendita, "quantita": quantita,
        })