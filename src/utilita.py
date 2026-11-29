import re
from datetime import datetime

FORMATI_DATA = ("%Y-%m-%d", "%d/%m/%Y")
FORMATO_EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def converti_data(testo):
    """Trasforma un testo in data. Accetta AAAA-MM-GG e GG/MM/AAAA."""
    testo = str(testo).strip()
    for formato in FORMATI_DATA:
        try:
            return datetime.strptime(testo, formato).date()
        except ValueError:
            continue
    raise ValueError(f"Data '{testo}' non valida. Usa AAAA-MM-GG oppure GG/MM/AAAA.")


def chiedi_testo(messaggio):
    """Chiede un testo e lo richiede finché non è vuoto."""
    while True:
        testo = input(messaggio).strip()
        if testo:
            return testo
        print("Il campo non può essere vuoto.")


def chiedi_numero(messaggio, tipo=float, minimo=None):
    """Chiede un numero (int o float) e lo richiede finché non è valido."""
    while True:
        try:
            numero = tipo(input(messaggio).strip().replace(",", "."))
        except ValueError:
            print("Inserisci un numero valido.")
            continue
        if minimo is not None and numero < minimo:
            print(f"Il valore deve essere almeno {minimo}.")
            continue
        return numero


def chiedi_data(messaggio):
    """Chiede una data e la richiede finché non è valida."""
    while True:
        try:
            return converti_data(input(messaggio))
        except ValueError as errore:
            print(errore)


def chiedi_email(messaggio):
    """Chiede un'email e la richiede finché il formato non è valido."""
    while True:
        email = input(messaggio).strip().lower()
        if re.match(FORMATO_EMAIL, email):
            return email
        print("Email non valida. Esempio: mario.rossi@azienda.it")


def chiedi_conferma(messaggio):
    """Restituisce True se l'utente risponde s / si / sì."""
    return input(messaggio).strip().lower() in ("s", "si", "sì")


def chiedi_riferimento(messaggio, funzione_ricerca):
    """Chiede un nome e lo richiede finché esiste nel database."""
    while True:
        valore = chiedi_testo(messaggio)
        try:
            funzione_ricerca(valore)
            return valore
        except ValueError as errore:
            print(errore)


def stampa_tabella(df):
    """Stampa un DataFrame come tabella, oppure un avviso se è vuoto."""
    if df.empty:
        print("Nessun risultato.")
    else:
        print(df.to_string(index=False))