from sqlalchemy.exc import SQLAlchemyError

from src.analysis import Analisi
from src.chat_ai import ChatOpenAI, EstrattoreGA4, ErroreIA
from src.database import get_engine
from src.etl import ID_TABELLE, PipelineETL
from src.models import Dipartimento, Dipendente, Prodotto, Vendita
from src.utilita import (
    chiedi_conferma, chiedi_data, chiedi_email, chiedi_numero,
    chiedi_riferimento, chiedi_testo, stampa_tabella,
)
from src.visualization import Grafici


class Gestionale:
    def __init__(self):
        engine = get_engine()
        self.dipartimenti = Dipartimento(engine)
        self.dipendenti = Dipendente(engine, self.dipartimenti)
        self.prodotti = Prodotto(engine)
        self.vendite = Vendita(engine, self.prodotti, self.dipendenti)
        self.etl = PipelineETL(engine, self.dipartimenti)
        self.analisi = Analisi(engine)
        self.grafici = Grafici(self.analisi)
        self.chat_ai = None  # viene creata solo alla prima richiesta all'IA

    # ---------- gestione errori ----------

    def esegui(self, azione, *argomenti):
        """Lancia un'azione del menu e trasforma gli errori in messaggi leggibili."""
        try:
            azione(*argomenti)
        except ValueError as errore:
            print(f"\nDato non valido: {errore}")
        except FileNotFoundError as errore:
            print(f"\nFile non trovato: {errore}")
        except SQLAlchemyError as errore:
            print(f"\nErrore del database: {getattr(errore, 'orig', errore)}")
        except ErroreIA as errore:
            print(f"\nErrore IA: {errore}")
        except ImportError as errore:
            print(f"\nPacchetto mancante: {errore}")

    # ---------- azioni comuni a tutte le tabelle ----------

    def mostra_elenco(self, repository):
        print(f"\n--- ELENCO {repository.NOME_TABELLA.upper()} ---")
        stampa_tabella(repository.elenco())

    def cerca(self, repository):
        print(f"\n--- CERCA IN {repository.NOME_TABELLA.upper()} ---")
        testo = chiedi_testo("Testo da cercare: ")
        stampa_tabella(repository.cerca(testo))

    def modifica(self, repository):
        print(f"\n--- MODIFICA {repository.NOME_TABELLA.upper()} ---")
        stampa_tabella(repository.elenco())
        id_riga = chiedi_numero(f"ID della riga da modificare ({repository.COLONNA_ID}): ", int, 1)
        print("Campi modificabili:", ", ".join(repository.CAMPI_MODIFICABILI))
        campo = chiedi_testo("Campo da modificare: ").lower()
        valore = chiedi_testo("Nuovo valore: ")
        repository.modifica_campo(id_riga, campo, valore)
        print("Modifica salvata.")

    def statistiche(self, repository):
        print(f"\n--- STATISTICHE {repository.NOME_TABELLA.upper()} ---")
        stampa_tabella(repository.statistiche())

    def esporta(self, repository):
        percorso = repository.esporta_csv()
        print(f"File creato: {percorso}")

    # ---------- inserimenti ----------

    def inserisci_dipartimento(self):
        print("\n--- NUOVO DIPARTIMENTO ---")
        nome = chiedi_testo("Nome reparto: ")
        sede = chiedi_testo("Sede legale: ")
        budget = chiedi_numero("Budget: ", float, 0)
        self.dipartimenti.inserisci(nome, sede, budget)
        print(f"Dipartimento {nome} aggiunto.")

    def inserisci_dipendente(self):
        print("\n--- NUOVO DIPENDENTE ---")
        nome = chiedi_testo("Nome: ").title()
        cognome = chiedi_testo("Cognome: ").title()
        while True:
            email = chiedi_email("Email: ")
            if not self.dipendenti.email_esiste(email):
                break
            print("Questa email è già registrata, scrivine un'altra.")
        data = chiedi_data("Data di assunzione (AAAA-MM-GG): ")
        stipendio = chiedi_numero("Stipendio lordo: ", float, 0)
        reparto = chiedi_riferimento("Reparto: ", self.dipartimenti.id_da_nome)
        self.dipendenti.inserisci(nome, cognome, email, data, stipendio, reparto)
        print(f"Dipendente {nome} {cognome} aggiunto.")

    def inserisci_prodotto(self):
        print("\n--- NUOVO PRODOTTO ---")
        nome = chiedi_testo("Nome prodotto: ")
        prezzo = chiedi_numero("Prezzo: ", float, 0)
        categoria = chiedi_testo("Categoria: ").title()
        self.prodotti.inserisci(nome, prezzo, categoria)
        print(f"Prodotto {nome} aggiunto.")

    def inserisci_vendita(self):
        print("\n--- NUOVA VENDITA ---")
        prodotto = chiedi_riferimento("Nome del prodotto: ", self.prodotti.id_da_nome)
        email = chiedi_riferimento("Email del dipendente: ", self.dipendenti.id_da_email)
        quantita = chiedi_numero("Quantità: ", int, 1)
        self.vendite.inserisci(prodotto, email, quantita)
        print("Vendita registrata.")

    # ---------- menu ----------

    def menu_tabella(self, titolo, repository, inserisci):
        while True:
            print(f"\n=== {titolo} ===")
            print("1. Visualizza elenco")
            print("2. Cerca")
            print("3. Inserisci")
            print("4. Modifica")
            print("5. Statistiche")
            print("6. Esporta su file CSV")
            print("0. Torna indietro")

            scelta = input("Seleziona un'opzione (0-6): ").strip()

            if scelta == "1":
                self.esegui(self.mostra_elenco, repository)
            elif scelta == "2":
                self.esegui(self.cerca, repository)
            elif scelta == "3":
                self.esegui(inserisci)
            elif scelta == "4":
                self.esegui(self.modifica, repository)
            elif scelta == "5":
                self.esegui(self.statistiche, repository)
            elif scelta == "6":
                self.esegui(self.esporta, repository)
            elif scelta == "0":
                break
            else:
                print("Scelta non valida. Inserisci un numero compreso tra 0 e 6.")

    def stampa_report(self, report):
        print("\n--- REPORT ---")
        for chiave, valore in report.items():
            print(f"{chiave}: {valore}")

    def pulisci_una_tabella(self):
        print("\nTabelle disponibili:", ", ".join(ID_TABELLE))
        tabella = chiedi_testo("Quale tabella vuoi pulire? ").lower()
        if chiedi_conferma("La pulizia aggiorna i dati nel database (nella tabella vendita le righe incomplete vengono ELIMINATE). Continuare? (s/n): "):
            self.stampa_report(self.etl.pulisci_tabella_db(tabella))

    def pulisci_tutte_le_tabelle(self):
        if chiedi_conferma("Verranno pulite tutte le tabelle (nelle vendite le righe incomplete vengono ELIMINATE). Continuare? (s/n): "):
            for report in self.etl.pulisci_tutte():
                self.stampa_report(report)

    def importa_da_file(self):
        if chiedi_conferma("I dipendenti del file verranno inseriti o aggiornati. Continuare? (s/n): "):
            self.stampa_report(self.etl.importa_dipendenti_da_file())

    def menu_etl(self):
        while True:
            print("\n=== DATA CLEANING ED ETL ===")
            print("1. Pulisci una tabella del database")
            print("2. Pulisci tutte le tabelle")
            print("3. Importa i dipendenti dal file CSV di input")
            print("0. Torna indietro")

            scelta = input("Seleziona un'opzione (0-3): ").strip()

            if scelta == "1":
                self.esegui(self.pulisci_una_tabella)
            elif scelta == "2":
                self.esegui(self.pulisci_tutte_le_tabelle)
            elif scelta == "3":
                self.esegui(self.importa_da_file)
            elif scelta == "0":
                break
            else:
                print("Scelta non valida. Inserisci un numero compreso tra 0 e 3.")

    def mostra_riepilogo_stipendi(self):
        riepilogo = self.analisi.riepilogo_stipendi()
        if not riepilogo:
            print("Nessuno stipendio presente nel database.")
        else:
            self.stampa_report(riepilogo)

    def genera_grafici(self):
        for percorso in self.grafici.genera_tutti():
            print(f"Grafico creato: {percorso}")

    def menu_analisi(self):
        while True:
            print("\n=== ANALISI E GRAFICI ===")
            print("1. Riepilogo stipendi")
            print("2. Fotografia dei reparti")
            print("3. Assunzioni per anno")
            print("4. Genera tutti i grafici")
            print("0. Torna indietro")

            scelta = input("Seleziona un'opzione (0-4): ").strip()

            if scelta == "1":
                self.esegui(self.mostra_riepilogo_stipendi)
            elif scelta == "2":
                self.esegui(lambda: stampa_tabella(self.analisi.reparti()))
            elif scelta == "3":
                self.esegui(lambda: stampa_tabella(self.analisi.trend_assunzioni()))
            elif scelta == "4":
                self.esegui(self.genera_grafici)
            elif scelta == "0":
                break
            else:
                print("Scelta non valida. Inserisci un numero compreso tra 0 e 4.")

    # ---------- analisi con IA ----------

    def ottieni_chat_ai(self):
        """Crea la connessione a OpenAI solo alla prima richiesta."""
        if self.chat_ai is None:
            self.chat_ai = ChatOpenAI()
        return self.chat_ai

    def analizza_tabella_con_ia(self):
        chat = self.ottieni_chat_ai()
        tabelle = {
            "dipartimento": self.dipartimenti,
            "dipendente": self.dipendenti,
            "prodotto": self.prodotti,
            "vendita": self.vendite,
        }
        print("\nTabelle disponibili:", ", ".join(tabelle))
        nome = chiedi_testo("Quale tabella vuoi analizzare? ").lower()
        if nome not in tabelle:
            raise ValueError(f"la tabella '{nome}' non esiste")
        domanda = chiedi_testo("Cosa vuoi chiedere all'IA? ")

        dati = tabelle[nome].elenco()
        print("\n--- RISPOSTA DELL'IA ---")
        print(chat.analizza_con_chat(dati, domanda))

    def analizza_ga4_con_ia(self):
        chat = self.ottieni_chat_ai()
        print("\nEstrazione dei dati da Google Analytics (GA4)...")
        dati = EstrattoreGA4().estrai_eventi()
        stampa_tabella(dati)
        domanda = chiedi_testo("Cosa vuoi chiedere all'IA su questi dati? ")

        print("\n--- RISPOSTA DELL'IA ---")
        print(chat.analizza_con_chat(dati, domanda))

    def menu_chat_ai(self):
        while True:
            print("\n=== ANALISI CON IA ===")
            print("1. Analizza una tabella del gestionale")
            print("2. Analizza gli eventi di Google Analytics (GA4)")
            print("0. Torna indietro")

            scelta = input("Seleziona un'opzione (0-2): ").strip()

            if scelta == "1":
                self.esegui(self.analizza_tabella_con_ia)
            elif scelta == "2":
                self.esegui(self.analizza_ga4_con_ia)
            elif scelta == "0":
                break
            else:
                print("Scelta non valida. Inserisci un numero compreso tra 0 e 2.")

    def avvia(self):
        while True:
            print("\n=== GESTIONALE AZIENDALE ===")
            print("1. Dipartimenti")
            print("2. Dipendenti")
            print("3. Prodotti")
            print("4. Vendite")
            print("5. Data cleaning ed ETL")
            print("6. Analisi e grafici")
            print("7. Analisi con IA")
            print("0. Esci")

            scelta = input("Seleziona un'opzione (0-7): ").strip()

            if scelta == "1":
                self.menu_tabella("DIPARTIMENTI", self.dipartimenti, self.inserisci_dipartimento)
            elif scelta == "2":
                self.menu_tabella("DIPENDENTI", self.dipendenti, self.inserisci_dipendente)
            elif scelta == "3":
                self.menu_tabella("PRODOTTI", self.prodotti, self.inserisci_prodotto)
            elif scelta == "4":
                self.menu_tabella("VENDITE", self.vendite, self.inserisci_vendita)
            elif scelta == "5":
                self.menu_etl()
            elif scelta == "6":
                self.menu_analisi()
            elif scelta == "7":
                self.menu_chat_ai()
            elif scelta == "0":
                print("Chiusura del gestionale. Arrivederci!")
                break
            else:
                print("Scelta non valida. Inserisci un numero compreso tra 0 e 7.")


if __name__ == "__main__":
    try:
        Gestionale().avvia()
    except FileNotFoundError as errore:
        print(f"Impossibile avviare il gestionale: {errore}")