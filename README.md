# Gestionale Aziendale con Pipeline ETL

Applicazione da riga di comando in Python per gestire dipendenti, reparti, prodotti e vendite su un database PostgreSQL, con data cleaning, pipeline ETL, analisi dei dati con grafici e analisi con intelligenza artificiale.

## Funzionalità

- **Gestione di 4 tabelle** (dipartimenti, dipendenti, prodotti, vendite): visualizzazione, ricerca, inserimento con validazione, modifica, statistiche ed esportazione in CSV.
- **Chiavi esterne leggibili**: reparti, prodotti e dipendenti si mostrano e si inseriscono per nome, non per id.
- **Data cleaning**: pulizia di testi, numeri, date, duplicati e valori mancanti, con una funzione per ogni tabella.
- **Pipeline ETL**: importazione dei dipendenti da CSV con caricamento *upsert*, file degli scarti e transazione con rollback in caso di errore.
- **Analisi e grafici**: statistiche con pandas e numpy, VIEW SQL analitiche e 5 grafici PNG generati con matplotlib e seaborn.
- **Analisi con IA**: i dati di una tabella del gestionale, oppure gli eventi di Google Analytics 4 estratti da BigQuery, vengono messi in un DataFrame pandas e inviati a un modello OpenAI, che risponde a una domanda scritta dall'utente.

## Anteprima

| Dipendenti per reparto                                         | Assunzioni per anno                                      |
| -------------------------------------------------------------- | -------------------------------------------------------- |
| ![Dipendenti per reparto](docs/img/dipendenti_per_reparto.png) | ![Assunzioni per anno](docs/img/assunzioni_per_anno.png) |

## Tecnologie

Python 3 · PostgreSQL · pandas · numpy · SQLAlchemy · psycopg2 · matplotlib · seaborn · OpenAI API · Google BigQuery

## Struttura del progetto

```
.
├── main.py                  # menu principale
├── config/
│   ├── credentials.example.csv   # modello di configurazione
│   ├── credentials.csv           # le tue credenziali (non su Git)
│   ├── openai_key.example.csv    # modello della chiave OpenAI
│   ├── openai_key.csv            # la tua chiave OpenAI (non su Git)
│   └── credentials google platform.json  # credenziali Google per GA4 (non su Git)
├── src/
│   ├── config.py            # lettura della configurazione
│   ├── database.py          # connessione al database
│   ├── models.py            # classi: Dipartimento, Dipendente, Prodotto, Vendita
│   ├── etl.py               # pulizia dei dati e pipeline ETL
│   ├── analysis.py          # analisi con pandas e numpy
│   ├── visualization.py     # grafici
│   ├── chat_ai.py           # integrazione con OpenAI e Google Analytics (BigQuery)
│   └── utilita.py           # input validato e stampa tabelle
├── sql/
│   ├── 01_schema.sql        # creazione delle tabelle
│   ├── 02_views.sql         # VIEW analitiche
│   └── 03_riallinea_sequenze.sql
├── dati/input/              # file CSV da importare
├── dati/output/             # CSV puliti e scarti (generati)
├── output/                  # grafici (generati)
└── docs/img/                # immagini del README
```

## Schema del database

```mermaid
erDiagram
    DIPARTIMENTO ||--o{ DIPENDENTE : "ha"
    DIPENDENTE ||--o{ VENDITA : "effettua"
    PRODOTTO ||--o{ VENDITA : "compare in"
```

Le VIEW analitiche sono tre: `vw_fotografia_reparti` (dipendenti, stipendio e anzianità medi per reparto), `vw_trend_assunzioni` (assunzioni per anno), `vw_fasce_stipendio` (fascia bassa, media o alta di ogni dipendente).

## Installazione

**Requisiti:** Python 3.14, PostgreSQL in esecuzione.

1. Scarica il progetto e crea l'ambiente virtuale:

```powershell
   git clone https://github.com/TriplaT/project_work.git
   cd project_work
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
```

2. Crea un database vuoto in PostgreSQL (ad esempio con DBeaver) ed esegui in ordine gli script `sql/01_schema.sql`, `sql/02_views.sql` e `sql/03_riallinea_sequenze.sql`.
3. Copia `config/credentials.example.csv` in `config/credentials.csv` e inserisci i tuoi valori:
   | Colonna                                    | Significato                                         |
   | ------------------------------------------ | --------------------------------------------------- |
   | `DB_CONNECTION_URL`                      | server e porta, es. `postgresql://localhost:5432` |
   | `DB_NAME`, `DB_USER`, `DB_PASSWORD`  | database e credenziali                              |
   | `INPUT_FILE_PATH`, `INPUT_FILE_NAME`   | cartella e nome del CSV da importare                |
   | `OUTPUT_FILE_PATH`, `OUTPUT_FILE_NAME` | cartella e nome del CSV pulito                      |
4. *(Facoltativo, solo per l'analisi con IA)* Copia `config/openai_key.example.csv` in `config/openai_key.csv` e sostituisci il valore con la tua chiave OpenAI. Per i dati di Google Analytics salva in `config/` il file json delle credenziali Google con il nome `credentials google platform.json`.

## Utilizzo

```powershell
python main.py
```

Il menu principale offre:

1. **Dipartimenti, Dipendenti, Prodotti, Vendite**: visualizza, cerca, inserisci, modifica, statistiche, esporta in CSV.
2. **Data cleaning ed ETL**: pulizia di una o di tutte le tabelle, importazione dei dipendenti da file.
3. **Analisi e grafici**: riepilogo degli stipendi e generazione dei grafici in `output/`.
4. **Analisi con IA**: scegli una tabella del gestionale o gli eventi di Google Analytics, scrivi una domanda e ricevi la risposta del modello.

### Importare dipendenti da CSV

Copia il file in `dati/input/` e indicane il nome in `credentials.csv`. Il file deve contenere le colonne:

```
nome, cognome, email, data_assunzione, stipendio, reparto
```

Le righe non valide (email errata, reparto inesistente, data illeggibile, duplicati) non vengono caricate: le trovi in `dati/output/scarti_dipendenti.csv`. Se un dipendente con la stessa email esiste già, viene aggiornato invece di duplicato.

## Scelte progettuali

- **Query parametrizzate** e campi modificabili da elenco fisso, per evitare SQL injection.
- **Classe base `TabellaBase`**: le quattro tabelle condividono ricerca, modifica ed esportazione e ridefiniscono solo ciò che cambia.
- **Transazioni**: un errore durante il caricamento annulla l'intera operazione.
- **Segreti fuori da Git**: chiavi API e credenziali stanno in `config/` e sono escluse da `.gitignore`. All'IA vengono inviate al massimo 50 righe per richiesta, per contenere costi e dimensione del prompt.

## Autore

Francesco Triassi — [https://github.com/TriplaT](https://github.com/TriplaT)
